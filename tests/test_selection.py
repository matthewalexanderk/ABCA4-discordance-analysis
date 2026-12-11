"""Tests for the one-standard-error selector."""
# numpy builds score matrices; pytest checks the errors.
import numpy as np
import pytest

# scikit-learn objects for the end-to-end test.
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold

# The selector under test.
from abca4_discordance.selection import one_se_index


def _results(split_scores, c_values):
    """Build a minimal cv_results_ dictionary."""
    # One column per split, one row per candidate.
    scores = np.asarray(split_scores, dtype=float)
    out = {
        f"split{i}_test_score": scores[:, i] for i in range(scores.shape[1])
    }
    # The penalty value of every candidate.
    out["param_clf__C"] = np.asarray(c_values, dtype=float)
    return out


def test_picks_smallest_c_within_one_standard_error():
    """The weakest model inside one SE of the best is chosen."""
    # Best is C=1 with scores 0.80, 0.78, 0.82 (mean 0.80, sample SD
    # 0.02, SE 0.02 / sqrt(3) = 0.01155). C=0.1 has mean 0.795, inside
    # one SE. C=0.01 has mean 0.70, outside.
    results = _results(
        [
            [0.70, 0.70, 0.70],
            [0.795, 0.775, 0.815],
            [0.80, 0.78, 0.82],
            [0.75, 0.75, 0.75],
        ],
        [0.01, 0.1, 1.0, 10.0],
    )
    assert one_se_index(results) == 1


def test_sample_sd_is_used_not_population_sd():
    """The standard error uses the sample SD (ddof 1)."""
    # The best candidate (C=1) has scores 0.7 and 0.9: mean 0.8, sample
    # SD 0.1414, so SE = 0.1414 / sqrt(2) = 0.1. A population SD (0.1)
    # would give SE 0.0707. The challenger (C=0.01, mean 0.71) lies
    # inside the sample-SD band (threshold 0.70) and outside the
    # population band (threshold 0.729), so only the sample SD selects
    # it.
    results = _results([[0.71, 0.71], [0.7, 0.9]], [0.01, 1.0])
    assert one_se_index(results) == 0


def test_nan_candidate_is_worst():
    """A candidate with a NaN split score is never chosen."""
    # The first candidate has only NaN scores.
    results = _results(
        [[np.nan, np.nan, np.nan], [0.6, 0.6, 0.6], [0.7, 0.7, 0.7]],
        [0.001, 0.1, 1.0],
    )
    assert one_se_index(results) == 2


def test_all_equal_scores_pick_smallest_c():
    """With identical scores the smallest C wins."""
    # Three candidates with identical scores.
    results = _results([[0.5, 0.5, 0.5]] * 3, [1.0, 0.1, 10.0])
    # The smallest penalty, 0.1, is the second candidate (index 1).
    assert one_se_index(results) == 1


def test_all_nan_raises():
    """If every candidate has a NaN score the rule cannot run."""
    # Both candidates have NaN scores.
    results = _results([[np.nan, np.nan]] * 2, [0.1, 1.0])
    # The selector must refuse.
    with pytest.raises(ValueError):
        one_se_index(results)


def test_works_as_a_gridsearch_refit_callable():
    """The selector can be passed as ``refit`` to GridSearchCV."""
    # A small synthetic classification problem.
    rng = np.random.default_rng(0)
    X = rng.normal(size=(120, 5))
    y = (X[:, 0] + rng.normal(size=120) > 0).astype(int)
    from sklearn.pipeline import Pipeline

    # A one-step pipeline whose penalty is searched.
    pipe = Pipeline([("clf", LogisticRegression(max_iter=1000))])
    search = GridSearchCV(
        pipe,
        {"clf__C": [0.01, 0.1, 1.0, 10.0]},
        scoring="roc_auc",
        cv=StratifiedKFold(4, shuffle=True, random_state=0),
        refit=one_se_index,
    )
    search.fit(X, y)
    # The search chose a valid candidate.
    assert isinstance(search.best_index_, (int, np.integer))
    assert search.best_params_["clf__C"] in (0.01, 0.1, 1.0, 10.0)
