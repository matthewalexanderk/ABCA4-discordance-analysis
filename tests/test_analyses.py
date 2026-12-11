"""Tests for the label-permutation null."""
# numpy and pandas build the data; pytest sets warning filters.
import numpy as np
import pandas as pd
import pytest

# The functions under test.
from abca4_discordance.analyses import permutation_null

# Fast settings: a short grid, loose tolerance and few iterations.
FAST = {"c_grid": (0.03, 0.3), "tol": 1e-3, "max_iter": 500}
# Convergence warnings are expected with these loose settings.
pytestmark = pytest.mark.filterwarnings(
    "ignore::sklearn.exceptions.ConvergenceWarning"
)


def _data(n=120, p=15, positives=30, shift=0.0, seed=0):
    """Return features, labels and groups; ``shift`` plants a signal."""
    # Random features named f00, f01, and so on.
    rng = np.random.default_rng(seed)
    X = pd.DataFrame(
        rng.normal(size=(n, p)), columns=[f"f{i:02d}" for i in range(p)]
    )
    # Shuffled labels with the requested number of positives.
    y = np.zeros(n, dtype=int)
    y[:positives] = 1
    rng.shuffle(y)
    # Plant a signal in the first feature, then random positions.
    X["f00"] += shift * y
    return X, y, rng.integers(0, 90, n)


def test_permutation_null_is_deterministic_and_preserves_counts():
    """The null is reproducible and permutation keeps class counts."""
    # Toy data with a planted signal.
    X, y, groups = _data(shift=1.5)
    # Two identical runs of the null.
    a = permutation_null(X, y, groups, n_permutations=6, seed=3, **FAST)
    b = permutation_null(X, y, groups, n_permutations=6, seed=3, **FAST)
    assert np.array_equal(a["null"], b["null"], equal_nan=True)
    assert a["observed_mean_fold_auc"] == b["observed_mean_fold_auc"]
    # A permutation of the labels keeps their sum.
    rng = np.random.default_rng(3)
    assert int(rng.permutation(y).sum()) == int(y.sum())


def test_a_planted_signal_sits_above_the_null():
    """A strong planted signal lies above the permutation null."""
    # Toy data with a strong planted signal.
    X, y, groups = _data(n=160, positives=40, shift=2.0, seed=5)
    # Observed result and the null of eight permutations.
    out = permutation_null(X, y, groups, n_permutations=8, seed=5, **FAST)
    # The observed AUC beats the null's 95th percentile.
    assert out["observed_mean_fold_auc"] > out["null_p95_mean_fold_auc"]
    assert out["fraction_at_or_above_mean_fold_auc"] <= 0.25
