"""Tests for the cohort exclusions and the outcome coding."""
# numpy and pandas build the toy tables; pytest checks the errors.
import numpy as np
import pandas as pd
import pytest

# The function under test and the domain flag names.
from abca4_discordance.cohort import FLAG_COLUMNS, build_cohort


def _flags(positions):
    """Return a flag table with every domain indicator set to 0."""
    # One row per position.
    frame = pd.DataFrame({"Position": positions})
    for name in FLAG_COLUMNS:
        frame[name] = 0
    return frame


def _table():
    """Return a toy variant table covering every exclusion rule."""
    rows = [
        # Variant, significance, source, position.
        ("A1B", "Pathogenic", "ClinVar", 1),
        ("A2B", "Benign", "gnomAD", 2),
        ("A3B", "Pathogenic", "COSMIC", 3),
        ("A4B", "VUS", "ClinVar", 4),
        ("A5B", "Pathogenic", "LOVD", 5),
        ("A6B", "Benign", "Cornelis et al., 2022", 6),
        ("A7B", "Pathogenic", "ClinVar", 7),
        ("A8B", "Benign", "ClinVar", 8),
    ]
    frame = pd.DataFrame(
        rows, columns=["Variant", "Significance", "Source", "Position"]
    )
    # One numeric descriptor.
    frame["d1"] = np.arange(len(frame), dtype=float)
    return frame


def _scores(variants, am, esm):
    """Return AlphaMissense and ESM1b score series by variant."""
    # Two series indexed by variant name.
    return (
        pd.Series(am, index=variants),
        pd.Series(esm, index=variants),
    )


def test_exclusions_remove_cosmic_vus_and_gnomad_and_code_direction():
    """Exclusions are applied in order and the direction is coded."""
    # The toy table and its variant names.
    table = _table()
    v = list(table["Variant"])
    # am: pathogenic for A1B, A5B (only), A2B, A3B, A4B;
    # esm: A1B, A6B, A7B.
    am, esm = _scores(
        v,
        [0.9, 0.9, 0.9, 0.9, 0.9, 0.1, 0.1, 0.1],
        [-9.0, -9.0, -9.0, -9.0, -1.0, -9.0, -9.0, -1.0],
    )
    cohort = build_cohort(table, am, esm, _flags(range(1, 9)), ["d1"])
    # Counts after each exclusion step.
    assert cohort.flow["supplied"] == 8
    assert cohort.flow["after_cosmic"] == 7
    assert cohort.flow["after_vus"] == 6
    assert cohort.flow["labelled_after_exclusions"] == 5
    # The discordant variants and their direction.
    frame = cohort.frame
    assert set(frame["Variant"]) == {"A5B", "A6B", "A7B"}
    assert frame.set_index("Variant").loc["A5B", "direction"] == 1  # AM only
    assert frame.set_index("Variant").loc["A6B", "direction"] == 0  # ESM only
    assert frame.set_index("Variant").loc["A7B", "direction"] == 0
    # No excluded group remains, and the flags are the last features.
    assert not frame["Source"].isin(["COSMIC", "gnomAD"]).any()
    assert not (frame["Significance"] == "VUS").any()
    assert list(cohort.features.columns[-7:]) == list(FLAG_COLUMNS)


def test_agreeing_variants_are_not_in_the_cohort():
    """Variants called alike by both tools are left out."""
    # The toy table and its variant names.
    table = _table()
    v = list(table["Variant"])
    # Everyone agrees.
    am, esm = _scores(v, [0.9] * 8, [-9.0] * 8)
    cohort = build_cohort(table, am, esm, _flags(range(1, 9)), ["d1"])
    assert cohort.flow["discordant"] == 0


def test_exact_cutoff_value_is_refused():
    """A score exactly on the AlphaMissense cutoff is refused."""
    # The toy table and its variant names.
    table = _table()
    v = list(table["Variant"])
    # Every AlphaMissense score sits exactly on the cutoff.
    am, esm = _scores(v, [0.564] * 8, [-9.0] * 8)
    with pytest.raises(AssertionError):
        build_cohort(table, am, esm, _flags(range(1, 9)), ["d1"])


def test_missing_score_is_refused():
    """A variant without a score is refused."""
    # The toy table and its variant names.
    table = _table()
    v = list(table["Variant"])
    # Complete scores, then one is removed below.
    am, esm = _scores(v, [0.9] * 8, [-9.0] * 8)
    # Remove one AlphaMissense score.
    am = am.drop("A1B")
    with pytest.raises(AssertionError):
        build_cohort(table, am, esm, _flags(range(1, 9)), ["d1"])
