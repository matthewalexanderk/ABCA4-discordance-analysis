"""Metric wrappers that return NaN when a set holds a single class.

scikit-learn's defaults differ: ``roc_auc_score`` returns NaN (with a
warning), ``average_precision_score`` returns 1.0 when every label is
positive and 0.0 when every label is negative, and ``matthews_corrcoef``
returns 0.0. A NaN is clearer in a mean and is counted in the report.
The trivial-classifier MCC of 0 in the baseline (docs/analysis_spec.md
section 8) is a separate convention for an undefined denominator, not a
single-class case.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# numpy finds the classes present.
import numpy as np

# scikit-learn computes the metrics when both classes are present.
from sklearn.metrics import (
    average_precision_score,
    matthews_corrcoef,
    roc_auc_score,
)


def has_both_classes(y_true) -> bool:
    """Return True if ``y_true`` contains both labels."""
    # Exactly two distinct labels means both classes are present.
    return len(np.unique(np.asarray(y_true))) == 2


def safe_roc_auc(y_true, scores) -> float:
    """ROC-AUC, or NaN if only one class is present."""
    # The AUC is undefined without both classes.
    if not has_both_classes(y_true):
        return float("nan")
    return float(roc_auc_score(y_true, scores))


def safe_average_precision(y_true, scores) -> float:
    """Average precision, or NaN if only one class is present."""
    # Average precision is undefined without both classes.
    if not has_both_classes(y_true):
        return float("nan")
    return float(average_precision_score(y_true, scores))


def safe_mcc(y_true, y_pred) -> float:
    """Matthews correlation, or NaN if ``y_true`` has one class."""
    # The correlation is undefined without both classes.
    if not has_both_classes(y_true):
        return float("nan")
    return float(matthews_corrcoef(y_true, y_pred))
