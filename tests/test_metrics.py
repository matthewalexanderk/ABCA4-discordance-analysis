"""Tests for the single-class metric wrappers."""
# numpy builds the test labels and scores.
import numpy as np

# pytest parametrises tests and compares floating-point values.
import pytest

# scikit-learn's own metrics are the reference.
from sklearn.metrics import (
    average_precision_score,
    matthews_corrcoef,
    roc_auc_score,
)

# The wrappers under test.
from abca4_discordance.metrics import (
    safe_average_precision,
    safe_mcc,
    safe_roc_auc,
)


@pytest.mark.parametrize("label", [0, 1])
def test_single_class_returns_nan(label):
    """With one class present every wrapper returns NaN."""
    # Twenty rows that all carry the same label.
    y = np.full(20, label)
    scores = np.linspace(0, 1, 20)
    # AUC, average precision and MCC are all undefined.
    assert np.isnan(safe_roc_auc(y, scores))
    assert np.isnan(safe_average_precision(y, scores))
    assert np.isnan(safe_mcc(y, (scores > 0.5).astype(int)))


def test_two_classes_match_scikit_learn():
    """With both classes present the wrappers equal scikit-learn."""
    # A random score for 30 negatives and 10 positives.
    rng = np.random.default_rng(0)
    y = np.array([0] * 30 + [1] * 10)
    scores = rng.random(40)
    pred = (scores > 0.5).astype(int)
    # Each wrapper gives scikit-learn's value.
    assert safe_roc_auc(y, scores) == pytest.approx(roc_auc_score(y, scores))
    assert safe_average_precision(y, scores) == pytest.approx(
        average_precision_score(y, scores)
    )
    assert safe_mcc(y, pred) == pytest.approx(matthews_corrcoef(y, pred))


def test_scikit_learn_defaults_differ_from_the_wrapper():
    """Document why the wrappers exist (scikit-learn 1.9.1)."""
    # All-positive and all-negative labels.
    scores = np.linspace(0, 1, 20)
    ones, zeros = np.ones(20, int), np.zeros(20, int)
    # scikit-learn returns numbers where the wrappers return NaN.
    assert average_precision_score(ones, scores) == pytest.approx(1.0)
    assert average_precision_score(zeros, scores) == pytest.approx(0.0)
    assert matthews_corrcoef(ones, ones) == pytest.approx(0.0)
