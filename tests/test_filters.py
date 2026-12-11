"""Tests for the label-free filters."""
# numpy and pandas build the test matrices.
import numpy as np
import pandas as pd

# statsmodels' VIF is an independent check of ours.
from statsmodels.stats.outliers_influence import variance_inflation_factor

# The filters under test.
from abca4_discordance.filters import (
    CorrelationFilter,
    VifFilter,
    variance_inflation_factors,
)


def _hub_matrix(n=4000, seed=0):
    """A violating pair (A, B) and a hub column C tied to D-F."""
    # A is the base column and B is A plus a little noise.
    rng = np.random.default_rng(seed)
    a = rng.normal(size=n)
    b = a + 0.3 * rng.normal(size=n)
    # C is a hub: D, E and F are each correlated with it.
    z = rng.normal(size=n)
    cols = {"A": a, "B": b, "C": z}
    for name in "DEF":
        cols[name] = 0.7 * z + 0.7 * rng.normal(size=n)
    return pd.DataFrame(cols)


def test_only_a_member_of_a_violating_pair_is_removed():
    """The hub column is kept: it belongs to no violating pair."""
    # The hub column C has the largest mean |r| but belongs to no pair
    # at or above 0.90, so a rule that removed it would be wrong.
    frame = _hub_matrix()
    kept = CorrelationFilter(0.90).fit(frame).get_feature_names_out()
    # C survives, exactly one column is removed, and it is A or B.
    assert "C" in kept
    assert len(kept) == frame.shape[1] - 1
    assert not {"A", "B"} <= set(kept)


def test_result_does_not_depend_on_column_order():
    """Shuffling the columns gives the same kept set."""
    # The kept set for the original column order.
    frame = _hub_matrix()
    base = set(CorrelationFilter(0.90).fit(frame).get_feature_names_out())
    for seed in range(5):
        # A random column order.
        order = np.random.default_rng(seed).permutation(frame.columns)
        shuffled = CorrelationFilter(0.90).fit(frame[order])
        assert set(shuffled.get_feature_names_out()) == base


def test_threshold_is_inclusive():
    """A pair exactly at the threshold is reduced; just above is not."""
    # Two columns with correlation near 0.9.
    rng = np.random.default_rng(1)
    x = rng.normal(size=500)
    y = 0.9 * x + np.sqrt(1 - 0.81) * rng.normal(size=500)
    r = abs(np.corrcoef(x, y)[0, 1])
    frame = pd.DataFrame({"x": x, "y": y})
    # At the observed r one column goes; a hair above, both stay.
    assert CorrelationFilter(r).fit(frame).support_.sum() == 1
    assert CorrelationFilter(r + 1e-6).fit(frame).support_.sum() == 2


def test_ties_resolve_to_a_fixed_choice():
    """Identical columns are resolved by name, deterministically."""
    # Columns b and a are identical; c is independent.
    rng = np.random.default_rng(2)
    base = rng.normal(size=300)
    frame = pd.DataFrame({"b": base, "a": base, "c": rng.normal(size=300)})
    kept = list(CorrelationFilter(0.90).fit(frame).get_feature_names_out())
    # Equal means: the later casefolded name of the pair is removed.
    assert kept == ["a", "c"]


def test_filters_ignore_the_outcome():
    """The kept columns do not depend on y."""
    # A matrix with a violating pair and a hub column.
    frame = _hub_matrix()
    # Correlation filter with two very different outcomes.
    first = CorrelationFilter().fit(frame, np.zeros(len(frame)))
    second = CorrelationFilter().fit(frame, np.arange(len(frame)))
    assert (first.support_ == second.support_).all()
    # The same for the VIF filter.
    first = VifFilter().fit(frame, np.zeros(len(frame)))
    second = VifFilter().fit(frame, np.arange(len(frame)))
    assert (first.support_ == second.support_).all()


def test_vif_matches_statsmodels():
    """Our VIFs equal statsmodels' on standardised data."""
    # Four independent columns plus one that mixes the first two.
    rng = np.random.default_rng(3)
    base = rng.normal(size=(400, 4))
    mixed = np.column_stack(
        [base, base[:, 0] + base[:, 1] + 0.5 * rng.normal(size=400)]
    )
    ours = variance_inflation_factors(mixed)
    # statsmodels needs an explicit constant for a centred VIF;
    # standardised data with a constant column reproduces the
    # correlation-matrix VIF.
    z = (mixed - mixed.mean(axis=0)) / mixed.std(axis=0)
    design = np.column_stack([np.ones(len(z)), z])
    theirs = [
        variance_inflation_factor(design, j + 1) for j in range(z.shape[1])
    ]
    assert np.allclose(ours, theirs, rtol=1e-8)


def test_exact_collinearity_is_infinite_and_removed():
    """A column that is an exact sum of others gets an infinite VIF."""
    # Column d is the sum of a, b and c.
    rng = np.random.default_rng(4)
    base = rng.normal(size=(200, 3))
    frame = pd.DataFrame(
        {
            "a": base[:, 0],
            "b": base[:, 1],
            "c": base[:, 2],
            "d": base[:, 0] + base[:, 1] + base[:, 2],
        }
    )
    # An infinite VIF appears, and one column is removed.
    assert np.isinf(variance_inflation_factors(frame.to_numpy())).any()
    kept = VifFilter(10.0).fit(frame).get_feature_names_out()
    assert len(kept) == 3


def test_vif_filter_leaves_independent_columns_alone():
    """Independent columns are all kept."""
    # Six independent columns.
    rng = np.random.default_rng(5)
    frame = pd.DataFrame(rng.normal(size=(300, 6)), columns=list("abcdef"))
    assert VifFilter(10.0).fit(frame).support_.all()


def test_asymmetric_correlation_matrix_does_not_break_the_search(monkeypatch):
    """A matrix that is symmetric only up to rounding still works."""
    # np.corrcoef is symmetric only up to rounding. Force a matrix whose
    # largest entry sits only in the lower triangle: reading the upper
    # triangle alone would find no pair and fail.
    def asymmetric(X, rowvar=False):
        """Return a slightly asymmetric correlation matrix."""
        # Only the lower triangle holds the largest entry.
        corr = np.eye(3)
        corr[1, 0] = 0.95
        corr[0, 1] = 0.95 - 1e-9
        return corr

    # Replace numpy's correlation function for this test.
    monkeypatch.setattr(np, "corrcoef", asymmetric)
    rng = np.random.default_rng(0)
    frame = pd.DataFrame(rng.normal(size=(20, 3)), columns=["a", "b", "c"])
    # One of the correlated pair is removed and c stays.
    kept = CorrelationFilter(0.90).fit(frame).get_feature_names_out()
    assert len(kept) == 2 and "c" in kept
