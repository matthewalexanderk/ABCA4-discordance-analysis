"""Descriptive tables of the discordant variants.

Counts only: no p-values, tests or intervals (docs/analysis_spec.md
section 8). Every table has a column for each direction, and a count of
zero is a valid entry. Position counts are not additive across rows or
across the two direction columns.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# numpy and pandas hold the counts and the tables.
import numpy as np
import pandas as pd

# The seven domain indicator names.
from abca4_discordance.cohort import FLAG_COLUMNS

# Domains for which the distance to the boundary is tabulated.
BOUNDARY_DOMAINS = ("ECD1", "ECD2", "NBD1", "NBD2")
# Distance bins: (lowest, highest, label).
BINS = [(0, 0, "0"), (1, 10, "1-10"), (11, 50, "11-50"), (51, 10**9, ">50")]
# Cells below this count are flagged as too few to describe.
SMALL = 5


def _row(frame: pd.DataFrame) -> dict:
    """Return the counts and shares of one group of variants."""
    # True for AlphaMissense-only variants.
    am = frame["direction"] == 1
    return {
        "variants": len(frame),
        "am_only": int(am.sum()),
        "esm_only": int((~am).sum()),
        "share_am_only": float(am.mean()) if len(frame) else float("nan"),
        "share_esm_only": float((~am).mean()) if len(frame) else float("nan"),
        "positions": int(frame["Position"].nunique()),
        "positions_am_only": int(frame.loc[am, "Position"].nunique()),
        "positions_esm_only": int(frame.loc[~am, "Position"].nunique()),
    }


def flag_small(table: pd.DataFrame) -> pd.DataFrame:
    """Add a column marking rows where either direction has few."""
    # Work on a copy so the input table is unchanged.
    out = table.copy()
    # Flag rows where either direction has fewer than SMALL variants.
    out["too_few_to_describe"] = (out["am_only"] < SMALL) | (
        out["esm_only"] < SMALL
    )
    return out


def counts_by_direction(frame: pd.DataFrame) -> pd.DataFrame:
    """Item 1: variants and positions by direction."""
    # A single row for the whole cohort.
    return pd.DataFrame({"all": _row(frame)}).T


def domain_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Item 2: totals and shares by domain indicator, plus the rest."""
    # Start with the whole cohort.
    rows = {"all variants": _row(frame)}
    # One row for each domain indicator.
    for name in FLAG_COLUMNS:
        rows[name] = _row(frame[frame[name] == 1])
    # Variants that sit in none of the indicators.
    none = (frame[list(FLAG_COLUMNS)] == 0).all(axis=1)
    rows["in no indicator"] = _row(frame[none])
    return flag_small(pd.DataFrame(rows).T)


def domain_ranges(flags: pd.DataFrame) -> dict:
    """Return the inclusive (start, end) positions of each domain."""
    # First and last flagged residue of each domain.
    return {
        name: (
            int(flags.loc[flags[name] == 1, "Position"].min()),
            int(flags.loc[flags[name] == 1, "Position"].max()),
        )
        for name in BOUNDARY_DOMAINS
    }


def boundary_table(frame: pd.DataFrame, flags: pd.DataFrame) -> pd.DataFrame:
    """Item 3: distance to the nearest domain boundary, in bins.

    Distance is the smaller of (position - start) and (end - position),
    so the first and last residues are at 0. A variant inside two
    domains appears under each; variants in none of the four have their
    own row.
    """
    # Start and end residue of each domain.
    ranges = domain_ranges(flags)
    rows = {}
    # Marks variants inside at least one of the four domains.
    inside_any = np.zeros(len(frame), dtype=bool)
    for name, (start, end) in ranges.items():
        # Variants inside this domain.
        inside = (
            (frame["Position"] >= start) & (frame["Position"] <= end)
        ).to_numpy()
        inside_any |= inside
        # Distance to the nearer boundary.
        dist = np.minimum(frame["Position"] - start, end - frame["Position"])
        for lo, hi, label in BINS:
            # Variants of this domain within the distance bin.
            mask = inside & (dist >= lo).to_numpy() & (dist <= hi).to_numpy()
            rows[(name, label)] = _row(frame[mask])
    # Variants outside all four domains.
    rows[("outside the four", "-")] = _row(frame[~inside_any])
    # Index levels: domain and distance bin.
    table = pd.DataFrame(rows).T
    table.index.names = ["domain", "distance_bin"]
    return flag_small(table)


def both_directions(frame: pd.DataFrame) -> pd.DataFrame:
    """Item 4: positions carrying variants of both directions."""
    # Lowest and highest direction at each position.
    per = frame.groupby("Position")["direction"].agg(["min", "max"])
    # Positions that hold both ESM1b-only (0) and AM-only (1) variants.
    both = per[(per["min"] == 0) & (per["max"] == 1)].index
    rows = []
    for position in both:
        # The variants at this position.
        sub = frame[frame["Position"] == position]
        rows.append(
            {
                "Position": position,
                "am_only_variants": ", ".join(
                    sub.loc[sub["direction"] == 1, "Variant"]
                ),
                "esm_only_variants": ", ".join(
                    sub.loc[sub["direction"] == 0, "Variant"]
                ),
            }
        )
    return pd.DataFrame(rows)


def label_mix(frame: pd.DataFrame) -> pd.DataFrame:
    """Item 7: label counts and shares by direction."""
    # Counts of each label within each direction.
    counts = pd.crosstab(
        frame["direction"].map({1: "AM-only", 0: "ESM1b-only"}),
        frame["Significance"],
    )
    # A row for the whole cohort.
    counts.loc["cohort"] = counts.sum()
    # Share of each label within each row.
    shares = counts.div(counts.sum(axis=1), axis=0).add_suffix(" share")
    return pd.concat([counts, shares], axis=1)


def source_counts(frame: pd.DataFrame) -> pd.DataFrame:
    """Item 8: source counts by direction."""
    # Counts of each source within each direction.
    counts = pd.crosstab(
        frame["Source"],
        frame["direction"].map({1: "AM-only", 0: "ESM1b-only"}),
    )
    # Total over both directions.
    counts["all"] = counts.sum(axis=1)
    return counts
