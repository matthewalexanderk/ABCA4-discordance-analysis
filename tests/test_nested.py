"""Leakage, determinism, caching and null tests for the nested runner.

Every test uses synthetic data only. Loose solver settings keep the runs
short; the final tolerance is set by the separate timing run.
"""
# numpy and pandas build the data; pytest sets warning filters.
import numpy as np
import pandas as pd
import pytest

# joblib.Memory is the transformer cache.
from joblib import Memory

# scikit-learn objects for the caching test.
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold

# The filter subclassed below, and the functions under test.
from abca4_discordance.filters import VifFilter
from abca4_discordance.nested import build_pipeline, run_nested

# Loose solver settings do not converge fully, which is expected here.
pytestmark = pytest.mark.filterwarnings(
    "ignore::sklearn.exceptions.ConvergenceWarning"
)

# Fast settings: a short grid, loose tolerance and few iterations.
FAST = {"c_grid": (0.03, 0.3, 3.0), "tol": 1e-3, "max_iter": 1000}


def make_data(n=160, p=25, positives=32, positions=120, shift=0.0, seed=0):
    """Synthetic table; ``shift`` moves f00 for the positives."""
    # Random features named f00, f01, and so on.
    rng = np.random.default_rng(seed)
    X = pd.DataFrame(
        rng.normal(size=(n, p)), columns=[f"f{i:02d}" for i in range(p)]
    )
    # Shuffled labels with the requested number of positives.
    y = np.zeros(n, dtype=int)
    y[:positives] = 1
    rng.shuffle(y)
    # Plant a signal, then assign random positions.
    X["f00"] += shift * y
    groups = rng.integers(0, positions, n)
    return X, y, groups


def test_no_position_is_shared_between_outer_train_and_test():
    """Outer folds are grouped: no position on both sides."""
    # One nested run on synthetic data.
    X, y, groups = make_data()
    out = run_nested(X, y, groups, **FAST)
    # No position in both the training and the test rows of a fold.
    for train, test in zip(out["train_indices"], out["test_indices"]):
        assert not set(groups[train]) & set(groups[test])


def test_every_variant_is_scored_exactly_once():
    """Each row is in exactly one test fold and gets a score."""
    # One nested run on synthetic data.
    X, y, groups = make_data()
    out = run_nested(X, y, groups, **FAST)
    # All test indices together are every row exactly once.
    tests = np.concatenate(out["test_indices"])
    assert sorted(tests.tolist()) == list(range(len(y)))
    assert not np.isnan(out["oof_scores"]).any()


def test_fitted_steps_see_only_training_rows():
    """Changing test rows leaves the fitted pipeline unchanged."""
    # Replace the rows of the first outer test fold by extreme values.
    # If any fitted step (imputer, filters, scaler, penalty choice,
    # coefficients) saw those rows, the fitted state of that fold would
    # change.
    X, y, groups = make_data(shift=1.0)
    first = run_nested(X, y, groups, **FAST)
    test0 = first["test_indices"][0]
    X_altered = X.copy()
    X_altered.iloc[test0, :] = X.iloc[test0, :].to_numpy() * 100 + 50
    second = run_nested(X_altered, y, groups, **FAST)

    # The best pipeline of fold 0 in both runs.
    a = first["estimators"][0].estimator_.best_estimator_
    b = second["estimators"][0].estimator_.best_estimator_
    # Same penalty, same kept columns, same coefficients and scaling.
    assert a.named_steps["clf"].C == b.named_steps["clf"].C
    assert list(a[:4].get_feature_names_out()) == list(
        b[:4].get_feature_names_out()
    )
    assert np.allclose(a.named_steps["clf"].coef_, b.named_steps["clf"].coef_)
    assert np.allclose(
        a.named_steps["scale"].mean_, b.named_steps["scale"].mean_
    )


def test_same_seed_gives_identical_results():
    """Two runs with the same seed give identical tables and scores."""
    # Two identical runs on the same synthetic data.
    X, y, groups = make_data(shift=1.0)
    first = run_nested(X, y, groups, **FAST)
    second = run_nested(X, y, groups, **FAST)
    pd.testing.assert_frame_equal(first["folds"], second["folds"])
    assert np.array_equal(first["oof_scores"], second["oof_scores"])


class CountingVif(VifFilter):
    """A VIF filter that counts how often it is actually fitted."""

    # Number of fits across all instances.
    calls = 0

    def fit(self, X, y=None):
        """Count the call, then fit as usual."""
        # Increment the shared counter.
        type(self).calls += 1
        return super().fit(X, y)


def _search(memory):
    """Return a grid search whose VIF step counts its fits."""
    # The standard pipeline with the counting VIF filter.
    pipe = build_pipeline(tol=1e-3, max_iter=500, memory=memory)
    pipe.set_params(vif=CountingVif())
    return GridSearchCV(
        pipe,
        {"clf__C": [0.1, 1.0, 10.0]},
        scoring="roc_auc",
        cv=StratifiedGroupKFold(3, shuffle=True, random_state=0),
    )


def test_filters_are_fitted_once_per_training_fold_with_the_cache(tmp_path):
    """With the cache the filters are fitted once per training fold."""
    # Synthetic data for the two searches.
    X, y, groups = make_data()
    # Without a cache: every C value refits the filter.
    CountingVif.calls = 0
    _search(None).fit(X, y, groups=groups)
    without_cache = CountingVif.calls  # 3 folds x 3 values of C + refit
    # With a cache: one fit per fold plus the refit.
    CountingVif.calls = 0
    _search(Memory(tmp_path, verbose=0)).fit(X, y, groups=groups)
    with_cache = CountingVif.calls  # 3 folds + refit
    assert without_cache == 10
    assert with_cache == 4


def test_null_labels_give_auc_near_one_half():
    """Labels unrelated to the features give an AUC near 0.5."""
    # Labels are independent of the features, so the nested estimate
    # should centre on 0.5 (a leak would push it above). Fixed seeds
    # keep this deterministic; the band is wide because folds hold few
    # positives.
    means = []
    for seed in range(6):
        X, y, groups = make_data(shift=0.0, seed=100 + seed)
        out = run_nested(X, y, groups, **FAST)
        means.append(out["folds"]["auc"].mean())
    assert 0.42 <= float(np.mean(means)) <= 0.58


def test_a_planted_signal_is_recovered():
    """A planted signal gives an AUC clearly above 0.5."""
    # Synthetic data with a clear signal in f00.
    X, y, groups = make_data(n=200, positives=40, shift=1.5, seed=7)
    out = run_nested(X, y, groups, **FAST)
    # The mean fold AUC is well above chance.
    assert out["folds"]["auc"].mean() > 0.75


def test_not_evaluable_folds_are_recorded_not_raised():
    """A fold that cannot be split is recorded, not an error."""
    # Only three positives: some folds cannot be evaluated.
    X, y, groups = make_data(n=60, positives=3, positions=50, seed=3)
    out = run_nested(X, y, groups, **FAST)
    folds = out["folds"]
    flagged = folds[folds["not_evaluable"]]
    # Flagged folds have a reason and no chosen C.
    assert not flagged.empty
    assert (flagged["reason"] != "").all()
    assert flagged["chosen_C"].isna().all()
    # Their rows get NaN scores.
    for _, row in flagged.iterrows():
        test = out["test_indices"][int(row["fold"])]
        assert np.isnan(out["oof_scores"][test]).all()


def test_an_empty_model_scores_one_half_and_is_flagged():
    """A model with all coefficients zero is flagged and scores 0.5."""
    # Synthetic data with a weak signal.
    X, y, groups = make_data(shift=0.5)
    # A tiny C shrinks every coefficient to zero.
    out = run_nested(X, y, groups, c_grid=(1e-8,), tol=1e-3, max_iter=1000)
    folds = out["folds"]
    assert folds["empty_model"].all()
    # AUC is 0.5 and AP equals the prevalence of each test fold.
    assert np.allclose(folds["auc"], 0.5)
    prevalence = folds["n_test_positive"] / folds["n_test"]
    assert np.allclose(folds["ap"], prevalence)


def test_the_filters_reduce_a_duplicated_column_set():
    """A duplicated column is removed by the correlation filter."""
    # Synthetic data, then add an exact copy of one column.
    X, y, groups = make_data(shift=1.0)
    X["dup"] = X["f01"]  # exact duplicate: the pairwise filter must drop it
    out = run_nested(X, y, groups, **FAST)
    folds = out["folds"]
    assert (folds["n_after_corr"] < folds["n_after_constant"]).all()


def test_pipeline_has_no_penalty_argument_deprecation():
    """The elastic net is selected through l1_ratio alone."""
    # scikit-learn 1.8 deprecated ``penalty``; l1_ratio alone selects
    # the elastic net with the saga solver (docs/analysis_spec.md
    # section 6).
    pipe = build_pipeline()
    clf = pipe.named_steps["clf"]
    assert clf.l1_ratio == 0.5 and clf.solver == "saga"
    assert clf.penalty == "deprecated"


@pytest.mark.parametrize("name", ["impute", "constant", "corr", "vif"])
def test_pipeline_step_order(name):
    """Each filter precedes scaling, which precedes the classifier."""
    # Names of the pipeline steps, in order.
    steps = [s for s, _ in build_pipeline().steps]
    # The filter comes first, then the scaler, then the classifier.
    assert steps.index(name) < steps.index("scale") < steps.index("clf")


def _with_position(n=80, p=60, positives=24, seed=3):
    """Few rows and many descriptors, as in the ECD1 subset."""
    # Synthetic descriptors and labels.
    X, y, _ = make_data(n=n, p=p, positives=positives, seed=seed)
    # Random residue positions, also added as a column.
    rng = np.random.default_rng(seed)
    positions = rng.integers(50, 400, n)
    X["Position"] = positions.astype(float)
    return X, y, positions


def test_default_pipeline_steps_and_fold_columns_are_unchanged():
    """Without a position block the pipeline is as before."""
    # The position block is optional: the default path must keep its
    # steps and per-fold columns so earlier output tables stay
    # byte-identical.
    names = [name for name, _ in build_pipeline().steps]
    assert names == ["impute", "constant", "corr", "vif", "scale", "clf"]
    X, y, groups = make_data()
    folds = run_nested(X, y, groups, **FAST)["folds"]
    assert "n_position_columns" not in folds.columns
    assert "position_knots" not in folds.columns


def test_spline_columns_bypass_the_filters_and_use_training_knots():
    """The spline columns skip the filters; knots come from training."""
    # Few rows and many descriptors, plus a position column.
    X, y, positions = _with_position()
    # Nested run with the position block switched on.
    out = run_nested(
        X, y, positions, position_column="Position", **FAST
    )
    # Per-fold table.
    folds = out["folds"]
    # Six spline columns in every fold.
    assert (folds["n_position_columns"] == 6).all()
    for fold, train in enumerate(out["train_indices"]):
        # Five knots per fold.
        knots = [float(k) for k in folds.loc[fold, "position_knots"].split()]
        assert len(knots) == 5
        # The outer test rows never set a knot: the boundary knots equal
        # the training range exactly.
        assert min(knots) == min(positions[train])
        assert max(knots) == max(positions[train])
        # The fitted pipeline keeps six position columns.
        names = out["estimators"][fold].estimator_.best_estimator_[
            :-1
        ].get_feature_names_out()
        assert sum(n.startswith("position__") for n in names) == 6


def test_position_only_run_has_no_descriptor_branch():
    """With position alone there is no descriptor branch."""
    # Position column only, no descriptors.
    X, y, positions = _with_position()
    out = run_nested(
        X[["Position"]], y, positions, position_column="Position", **FAST
    )
    # Per-fold table.
    folds = out["folds"]
    # Six spline columns, no descriptors after VIF, all rows scored.
    assert (folds["n_position_columns"] == 6).all()
    assert (folds["n_after_vif"] == 0).all()
    assert not np.isnan(out["oof_scores"]).any()
