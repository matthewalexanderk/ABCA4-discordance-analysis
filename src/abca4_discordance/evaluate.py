"""Out-of-fold evaluation helpers.

See docs/analysis_spec.md, sections 7 and 8.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# numpy and pandas hold scores and tables.
import numpy as np
import pandas as pd

# scikit-learn supplies the threshold metrics.
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, f1_score

# Single-class-safe versions of AUC, AP and MCC.
from abca4_discordance.metrics import (
    safe_average_precision,
    safe_mcc,
    safe_roc_auc,
)


def threshold_metrics(y, scores, threshold=0.5) -> dict:
    """Sensitivity, specificity, balanced accuracy, F1 and MCC.

    The positive class is the one coded 1. The threshold is not tuned
    and, with balanced class weights, the scores are not calibrated
    probabilities.
    """
    # Outcome as an array, and the predicted class at the threshold.
    y = np.asarray(y)
    pred = (np.asarray(scores) >= threshold).astype(int)
    # With a single class the metrics are undefined.
    if len(np.unique(y)) < 2:
        return dict.fromkeys(
            ["sensitivity", "specificity", "balanced_accuracy", "f1", "mcc"],
            float("nan"),
        )
    # Confusion matrix: true negatives, false positives, false negatives
    # and true positives.
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "sensitivity": tp / (tp + fn),
        "specificity": tn / (tn + fp),
        "balanced_accuracy": float(balanced_accuracy_score(y, pred)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "mcc": safe_mcc(y, pred),
    }


def pooled_metrics(y, scores) -> dict:
    """Pooled AUC and AP of the merged scores, with prevalence."""
    # Outcome as an array.
    y = np.asarray(y)
    return {
        "pooled_auc": safe_roc_auc(y, scores),
        "pooled_ap": safe_average_precision(y, scores),
        "prevalence": float(y.mean()),
    }


def cluster_bootstrap(y, scores, groups, n=1000, seed=42) -> dict:
    """Resample positions with replacement; return percentile ranges.

    Predictions are held fixed, so the range is conditional on the
    fitted fold models and leaves out training and selection
    variability. It is a description, not a confidence interval.
    """
    # Plain arrays and a seeded generator.
    y, scores, groups = map(np.asarray, (y, scores, groups))
    rng = np.random.default_rng(seed)
    # Rows belonging to each position (the resampling units).
    members = {g: np.flatnonzero(groups == g) for g in np.unique(groups)}
    keys = np.array(list(members))
    # AUC and AP of each resample.
    aucs, aps = [], []
    for _ in range(n):
        # Draw positions with replacement and gather their rows.
        pick = rng.choice(keys, size=len(keys), replace=True)
        idx = np.concatenate([members[g] for g in pick])
        aucs.append(safe_roc_auc(y[idx], scores[idx]))
        aps.append(safe_average_precision(y[idx], scores[idx]))
    # Percentile ranges, ignoring resamples with a single class.
    out = {}
    for name, values in (("auc", aucs), ("ap", aps)):
        arr = np.array(values)
        finite = arr[~np.isnan(arr)]
        out[name] = {
            "p2.5": float(np.percentile(finite, 2.5)),
            "median": float(np.percentile(finite, 50)),
            "p97.5": float(np.percentile(finite, 97.5)),
            "n_nan": int(np.isnan(arr).sum()),
        }
    return out


def selection_table(out, feature_names) -> pd.DataFrame:
    """Return the selection frequency and mean coefficient per column.

    A column counts as selected in a fold if its coefficient is
    non-zero in that fold's fitted model (columns removed by the filters
    count as not selected).
    """
    # One row of coefficients per evaluable fold.
    rows = []
    for fold, guard in enumerate(out["estimators"]):
        # Folds without a fitted model contribute nothing.
        if guard.not_evaluable_:
            continue
        # Coefficients of the fold's classifier, by column name.
        best = guard.estimator_.best_estimator_
        names = best[:-1].get_feature_names_out()
        coef = pd.Series(best.named_steps["clf"].coef_.ravel(), index=names)
        # Columns the filters removed count as zero.
        rows.append(coef.reindex(feature_names).fillna(0.0).rename(fold))
    # One row per fold, one column per feature.
    coefs = pd.DataFrame(rows)
    # Number of folds selecting each column, and its mean coefficient.
    table = pd.DataFrame(
        {"folds_selected": (coefs != 0).sum(), "mean_coef": coefs.mean()}
    )
    # Order by selection count, then by coefficient size.
    order = table.assign(size=table["mean_coef"].abs()).sort_values(
        ["folds_selected", "size"], ascending=False
    )
    return order.drop(columns="size")


def shap_by_fold(out, X, feature_names) -> pd.DataFrame:
    """Mean absolute SHAP value per column, one column per outer fold.

    Each fold's model explains its own held-out rows, with that fold's
    training rows as the background; values are in log-odds of the
    positive class and are zero for inputs the model does not use. It
    describes the fitted model and is neither causal nor independent
    confirmation.
    """
    # Imported here so that the other helpers do not require shap.
    import shap

    # One column of mean absolute SHAP values per fold.
    columns = {}
    for fold, (guard, train, test) in enumerate(
        zip(out["estimators"], out["train_indices"], out["test_indices"])
    ):
        # Folds without a fitted model contribute nothing.
        if guard.not_evaluable_:
            continue
        # Preprocessing steps and the fitted classifier of this fold.
        best = guard.estimator_.best_estimator_
        prep, clf = best[:-1], best.named_steps["clf"]
        # Background and held-out rows after the same preprocessing.
        background = prep.transform(X.iloc[train]).to_numpy()
        held_out = prep.transform(X.iloc[test])
        # Exact linear SHAP values of the held-out rows.
        explainer = shap.LinearExplainer(
            (clf.coef_.ravel(), float(clf.intercept_[0])), background
        )
        values = np.abs(explainer.shap_values(held_out.to_numpy())).mean(0)
        # Align to all features; unused inputs count as zero.
        columns[fold] = (
            pd.Series(values, index=held_out.columns)
            .reindex(feature_names)
            .fillna(0.0)
        )
    return pd.DataFrame(columns)
