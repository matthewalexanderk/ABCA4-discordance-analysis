"""Nested, position-grouped evaluation of the elastic-net procedure.

Everything fitted from data (imputation, filters, scaling, the penalty
strength) sits inside one scikit-learn ``Pipeline`` that is refitted on
each training set, so no step sees a test row (docs/analysis_spec.md
section 6). The outer loop is scikit-learn's ``cross_validate`` over a
``GridSearchCV`` that chooses ``C`` by the one-standard-error rule on
inner folds.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# numpy holds arrays and NaN; pandas holds the fold table.
import numpy as np
import pandas as pd

# scikit-learn components of the pipeline and the two-level search.
from sklearn import config_context
from sklearn.base import BaseEstimator, MetaEstimatorMixin, clone
from sklearn.compose import ColumnTransformer
from sklearn.feature_selection import VarianceThreshold
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedGroupKFold,
    cross_validate,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import SplineTransformer, StandardScaler
from sklearn.utils.metadata_routing import (
    MetadataRouter,
    MethodMapping,
    process_routing,
)

# Components of this package: filters, metrics, selection, splitting.
from abca4_discordance.filters import CorrelationFilter, VifFilter
from abca4_discordance.metrics import safe_average_precision, safe_roc_auc
from abca4_discordance.selection import one_se_index
from abca4_discordance.splitting import AdaptiveGroupKFold, NotEvaluableError

# Candidate penalty strengths C of the logistic regression.
C_GRID = (0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0)


def _classifier(tol, max_iter, seed):
    """Return the elastic-net classifier of the specification."""
    # Elastic net (L1 and L2 equally weighted) with class weights.
    return LogisticRegression(
        l1_ratio=0.5,
        solver="saga",
        class_weight="balanced",
        max_iter=max_iter,
        tol=tol,
        random_state=seed,
    )


def _label_free_filters():
    """Return the label-free steps applied to the descriptors."""
    # Impute, then drop constant, correlated and collinear columns.
    return [
        ("impute", SimpleImputer(strategy="median")),
        ("constant", VarianceThreshold(0.0)),
        ("corr", CorrelationFilter(0.90)),
        ("vif", VifFilter(10.0)),
    ]


def build_pipeline(
    tol=1e-6,
    max_iter=10000,
    memory=None,
    seed=42,
    position_column=None,
    descriptor_columns=None,
):
    """Return the unfitted pipeline of the specification.

    ``memory`` caches each transformer fit, so the filters are fitted
    once per training fold and reused across the grid of ``C`` values
    instead of being refitted for every candidate. The saga solver
    shuffles rows with its own random state, so ``seed`` is set on the
    classifier; without it repeated fits differ and so can the chosen
    ``C``.

    With ``position_column`` (the position-confound check,
    docs/analysis_spec.md section 8) a spline basis of residue position
    is added beside the descriptors. The basis bypasses the label-free
    filters, which on a few dozen training rows and over a hundred
    descriptors would otherwise remove the position columns by an
    arbitrary tie rule. ``descriptor_columns`` may be empty (position
    only). Without ``position_column`` the pipeline is the original one,
    unchanged.
    """
    if position_column is None:
        # Descriptors only: filters, scaling, then the classifier.
        steps = _label_free_filters() + [
            ("scale", StandardScaler()),
            ("clf", _classifier(tol, max_iter, seed)),
        ]
    else:
        # Separate branches for the descriptors and the position.
        branches = []
        if descriptor_columns:
            branches.append(
                (
                    "descriptors",
                    Pipeline(_label_free_filters()),
                    list(descriptor_columns),
                )
            )
        # Quantile knots are fitted on training positions only, and a
        # test position outside the training range takes the boundary
        # row.
        spline = SplineTransformer(
            degree=3,
            n_knots=5,
            knots="quantile",
            extrapolation="constant",
            include_bias=False,
        )
        branches.append(("position", spline, [position_column]))
        # Branches, then scaling and the classifier.
        steps = [
            ("features", ColumnTransformer(branches)),
            ("scale", StandardScaler()),
            ("clf", _classifier(tol, max_iter, seed)),
        ]
    # The pipeline, with optional caching of the fitted transformers.
    pipeline = Pipeline(steps, memory=memory)
    # DataFrame output keeps column names for the filters' tie-breaks.
    return pipeline.set_output(transform="pandas")


class NotEvaluableGuard(MetaEstimatorMixin, BaseEstimator):
    """Record an outer fold as not evaluable instead of failing.

    The inner splitter raises ``NotEvaluableError`` when no split gives
    both classes in every validation fold. This wrapper catches only
    that error, stores the reason, and returns NaN scores.
    ``error_score`` is not used, because it would also hide genuine
    bugs.
    """

    def __init__(self, estimator):
        """Store the search to guard."""
        # The grid search that is wrapped.
        self.estimator = estimator

    def fit(self, X, y, **params):
        """Fit the search, or record that the fold is not evaluable."""
        # Split the routed metadata (the position groups).
        routed = process_routing(self, "fit", **params)
        # Assume the fold is evaluable until the search says otherwise.
        self.not_evaluable_ = False
        self.reason_ = ""
        try:
            # Fit a fresh copy of the search on the training rows.
            self.estimator_ = clone(self.estimator).fit(
                X, y, **routed.estimator.fit
            )
        except NotEvaluableError as error:
            # Record the fold as not evaluable, with the reason.
            self.not_evaluable_ = True
            self.reason_ = str(error)
        return self

    def positive_scores(self, X):
        """Return positive-class probabilities, NaN if not evaluable."""
        # No fitted model, no scores.
        if self.not_evaluable_:
            return np.full(len(X), np.nan)
        # Probability of the positive class.
        return self.estimator_.predict_proba(X)[:, 1]

    def get_metadata_routing(self):
        """Route ``fit`` metadata (position groups) to the search."""
        # Router that forwards the groups to the wrapped search.
        router = MetadataRouter(owner=type(self).__name__)
        return router.add(
            estimator=self.estimator,
            method_mapping=MethodMapping().add(caller="fit", callee="fit"),
        )


def _filter_counts(row, best):
    """Add the column counts after each label-free filter to ``row``.

    Steps are looked up by name. With a position block the filters sit
    inside the ``descriptors`` branch, and the knots and the number of
    spline columns are reported as well.
    """
    if "features" not in best.named_steps:
        # Descriptors only: read the counts from the pipeline prefixes.
        row["n_after_constant"] = len(best[:2].get_feature_names_out())
        row["n_after_corr"] = len(best[:3].get_feature_names_out())
        row["n_after_vif"] = len(best[:4].get_feature_names_out())
        return
    # With a position block, read the fitted branches.
    fitted = best.named_steps["features"].named_transformers_
    spline = fitted["position"]
    if "descriptors" in fitted:
        # Counts after each filter inside the descriptor branch.
        inner = fitted["descriptors"]
        for key, stop in (("constant", 2), ("corr", 3), ("vif", 4)):
            row[f"n_after_{key}"] = len(inner[:stop].get_feature_names_out())
    else:
        # Position only: no descriptor columns at all.
        row["n_after_constant"] = row["n_after_corr"] = 0
        row["n_after_vif"] = 0
    # Number of spline columns.
    row["n_position_columns"] = len(spline.get_feature_names_out())
    # The B-spline pads the knot vector by ``degree`` on each side; the
    # base knots, fitted from training positions, are the ones in
    # between.
    knots = spline.bsplines_[0].t[spline.degree:-spline.degree]
    row["position_knots"] = " ".join(f"{knot:g}" for knot in knots)


def _fold_summary(guard, X, y, test, fold):
    """Collect the counts and scores of one outer fold."""
    # Counts and placeholders, filled in below when a model was fitted.
    row = {
        "fold": fold,
        "n_test": len(test),
        "n_test_positive": int(np.sum(y[test])),
        "not_evaluable": bool(guard.not_evaluable_),
        "reason": guard.reason_,
        "chosen_C": np.nan,
        "n_after_constant": np.nan,
        "n_after_corr": np.nan,
        "n_after_vif": np.nan,
        "n_nonzero": np.nan,
        "empty_model": False,
        "inner_folds": np.nan,
    }
    # Scores of the held-out rows (NaN if no model was fitted).
    scores = guard.positive_scores(X.iloc[test])
    if not guard.not_evaluable_:
        # The refitted best pipeline and its coefficients.
        best = guard.estimator_.best_estimator_
        coef = best.named_steps["clf"].coef_
        row["chosen_C"] = guard.estimator_.best_params_["clf__C"]
        _filter_counts(row, best)
        row["n_nonzero"] = int(np.count_nonzero(coef))
        row["empty_model"] = row["n_nonzero"] == 0
        row["inner_folds"] = guard.estimator_.n_splits_
    # An empty model scores every row identically, so ROC-AUC is 0.5 and
    # average precision equals the prevalence.
    if guard.not_evaluable_:
        # No model was fitted, so there are no scores to evaluate.
        row["auc"] = row["ap"] = float("nan")
    else:
        # Metrics that return NaN when the fold holds a single class.
        row["auc"] = safe_roc_auc(y[test], scores)
        row["ap"] = safe_average_precision(y[test], scores)
    return row, scores


def run_nested(
    X,
    y,
    groups,
    c_grid=C_GRID,
    seed=42,
    tol=1e-6,
    max_iter=10000,
    memory=None,
    n_jobs=None,
    position_column=None,
):
    """Evaluate the procedure by grouped nested cross-validation.

    Returns a per-fold table and the out-of-fold scores, in the order of
    ``X``. Outer folds are ``StratifiedGroupKFold(5, shuffle=True)``
    grouped by position; inner folds come from ``AdaptiveGroupKFold``.
    When ``position_column`` names a column of ``X``, that column is
    turned into a spline basis that bypasses the filters (see
    ``build_pipeline``), and every other column is treated as a
    descriptor.
    """
    # Plain arrays and a clean index, so positions line up.
    X = pd.DataFrame(X).reset_index(drop=True)
    y = np.asarray(y)
    groups = np.asarray(groups)
    # Every column except the position column is a descriptor.
    descriptors = [c for c in X.columns if c != position_column]
    # Inner search over C with the one-standard-error rule.
    search = GridSearchCV(
        build_pipeline(
            tol=tol,
            max_iter=max_iter,
            memory=memory,
            seed=seed,
            position_column=position_column,
            descriptor_columns=descriptors,
        ),
        {"clf__C": list(c_grid)},
        scoring="roc_auc",
        cv=AdaptiveGroupKFold(random_state=seed),
        refit=one_se_index,
    )
    # Outer folds grouped by residue position.
    outer = StratifiedGroupKFold(5, shuffle=True, random_state=seed)
    # Metadata routing sends the groups to the inner search.
    with config_context(enable_metadata_routing=True):
        result = cross_validate(
            NotEvaluableGuard(search),
            X,
            y,
            cv=outer,
            # The metrics are computed below with the single-class-safe
            # wrappers, so the built-in scorer is a placeholder.
            scoring=lambda estimator, X_, y_: np.nan,
            params={"groups": groups},
            return_estimator=True,
            return_indices=True,
            error_score="raise",
            n_jobs=n_jobs,
        )
    # Summarise each outer fold and collect the out-of-fold scores.
    rows, oof = [], np.full(len(y), np.nan)
    for fold, (guard, test) in enumerate(
        zip(result["estimator"], result["indices"]["test"])
    ):
        row, scores = _fold_summary(guard, X, y, test, fold)
        rows.append(row)
        oof[test] = scores
    # One row per outer fold.
    table = pd.DataFrame(rows)
    return {
        "folds": table,
        "oof_scores": oof,
        "estimators": result["estimator"],
        "train_indices": result["indices"]["train"],
        "test_indices": result["indices"]["test"],
    }
