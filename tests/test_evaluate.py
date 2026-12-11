"""Tests for the evaluation helpers."""
# numpy builds the test data; pytest compares floating-point values.
import numpy as np
import pytest

# scikit-learn's metrics are the reference for F1 and MCC.
from sklearn.metrics import f1_score, matthews_corrcoef

# The helpers under test.
from abca4_discordance.evaluate import (
    cluster_bootstrap,
    pooled_metrics,
    threshold_metrics,
)


def test_threshold_metrics_match_hand_counts():
    """Metrics equal values worked out by hand from the counts."""
    # Three positives and five negatives, with one error of each kind.
    y = np.array([1, 1, 1, 0, 0, 0, 0, 0])
    scores = np.array([0.9, 0.7, 0.4, 0.6, 0.2, 0.1, 0.3, 0.2])
    m = threshold_metrics(y, scores)
    # Counts: tp=2, fn=1, fp=1, tn=4.
    assert m["sensitivity"] == pytest.approx(2 / 3)
    assert m["specificity"] == pytest.approx(4 / 5)
    assert m["balanced_accuracy"] == pytest.approx((2 / 3 + 4 / 5) / 2)
    # F1 and MCC agree with scikit-learn at the 0.5 threshold.
    pred = (scores >= 0.5).astype(int)
    assert m["f1"] == pytest.approx(f1_score(y, pred))
    assert m["mcc"] == pytest.approx(matthews_corrcoef(y, pred))


def test_single_class_gives_nan_everywhere():
    """A single class makes every metric NaN."""
    # Threshold metrics on an all-positive set.
    m = threshold_metrics(np.ones(5), np.linspace(0, 1, 5))
    assert all(np.isnan(v) for v in m.values())
    # Pooled AUC and AP on the same set.
    p = pooled_metrics(np.ones(5), np.linspace(0, 1, 5))
    assert np.isnan(p["pooled_auc"]) and np.isnan(p["pooled_ap"])


def test_bootstrap_is_deterministic_and_clustered():
    """The same seed gives the same ranges, which are ordered."""
    # Sixty rows in twenty clusters of three.
    rng = np.random.default_rng(0)
    y = np.array([0, 1] * 30)
    scores = y * 0.6 + rng.random(60) * 0.8
    groups = np.repeat(np.arange(20), 3)
    # Two runs with the same seed.
    first = cluster_bootstrap(y, scores, groups, n=200, seed=1)
    second = cluster_bootstrap(y, scores, groups, n=200, seed=1)
    assert first == second
    # The percentiles are in order.
    assert (
        first["auc"]["p2.5"] <= first["auc"]["median"] <= first["auc"]["p97.5"]
    )
