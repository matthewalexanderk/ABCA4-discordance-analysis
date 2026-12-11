"""Tests for the descriptive tables."""
# pandas builds the toy tables.
import pandas as pd

# The domain flag names and the functions under test.
from abca4_discordance.cohort import FLAG_COLUMNS
from abca4_discordance.describe import (
    both_directions,
    boundary_table,
    domain_ranges,
    domain_table,
    label_mix,
)


def _flags():
    """Return domain flags for a toy protein of 200 residues."""
    # All flags off, then set the toy domain ranges.
    frame = pd.DataFrame({"Position": range(1, 201)})
    for name in FLAG_COLUMNS:
        frame[name] = 0
    frame.loc[frame["Position"].between(10, 60), "ECD1"] = 1
    frame.loc[frame["Position"].between(70, 90), "ECD2"] = 1
    frame.loc[frame["Position"].between(100, 150), "NBD1"] = 1
    frame.loc[frame["Position"].between(170, 190), "NBD2"] = 1
    # RD1 overlaps NBD1 on purpose.
    frame.loc[frame["Position"].between(140, 160), "RD1"] = 1
    return frame


def _cohort(rows):
    """Return a toy cohort table with the domain flags attached."""
    # Rows given as (variant, position, direction, significance).
    frame = pd.DataFrame(
        rows, columns=["Variant", "Position", "direction", "Significance"]
    )
    flags = _flags()
    return frame.merge(flags, on="Position", how="left")


def test_domain_ranges_are_inclusive_min_and_max_of_flagged_positions():
    """A domain's range is the first and last flagged residue."""
    # Ranges read from the toy flags.
    ranges = domain_ranges(_flags())
    # They equal the ranges the flags were built from.
    assert ranges["ECD1"] == (10, 60) and ranges["NBD1"] == (100, 150)


def test_boundary_bins_edges_and_outside_row():
    """Distance bins include their edges and an outside row exists."""
    # Variants at known distances from the ECD1 boundaries.
    cohort = _cohort(
        [
            ("a", 10, 1, "Pathogenic"),  # first residue: distance 0
            ("b", 60, 0, "Pathogenic"),  # last residue: distance 0
            ("c", 11, 1, "Pathogenic"),  # distance 1
            ("d", 21, 0, "Pathogenic"),  # distance 11
            ("e", 35, 1, "Pathogenic"),  # distance 25 -> 11-50
            ("f", 195, 0, "Benign"),  # outside the four domains
        ]
    )
    table = boundary_table(cohort, _flags())
    # Counts per distance bin and for the outside row.
    assert table.loc[("ECD1", "0"), "variants"] == 2
    assert table.loc[("ECD1", "1-10"), "variants"] == 1
    assert table.loc[("ECD1", "11-50"), "variants"] == 2
    assert table.loc[("outside the four", "-"), "variants"] == 1
    # Rows sum to the cohort here (no variant is in two domains).
    inside = table.drop(("outside the four", "-"))["variants"].sum()
    assert inside + 1 == len(cohort)


def test_overlapping_domains_are_tabulated_separately():
    """A variant in two domains is counted under each."""
    # Position 145 lies in both NBD1 and RD1.
    cohort = _cohort(
        [("a", 145, 1, "Pathogenic"), ("b", 145, 0, "Pathogenic")]
    )
    table = domain_table(cohort)
    assert table.loc["NBD1", "variants"] == 2
    assert table.loc["RD1", "variants"] == 2
    assert table.loc["all variants", "variants"] == 2


def test_both_directions_and_label_mix():
    """Positions with both directions and the label mix are right."""
    # Position 20 has one variant of each direction.
    cohort = _cohort(
        [
            ("a", 20, 1, "Pathogenic"),
            ("b", 20, 0, "Benign"),
            ("c", 30, 1, "Pathogenic"),
        ]
    )
    pairs = both_directions(cohort)
    assert list(pairs["Position"]) == [20]
    # Label counts by direction.
    mix = label_mix(cohort)
    assert mix.loc["AM-only", "Pathogenic"] == 2
    assert mix.loc["cohort", "Benign"] == 1
