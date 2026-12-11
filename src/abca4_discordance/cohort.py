"""Cohort construction: exclusions, calls and the direction outcome.

Implements docs/analysis_spec.md section 3. The three exclusions are
applied by exact string match, in the stated order, and asserted
afterwards, so no COSMIC, uncertain-significance or gnomAD-labelled
variant can remain.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# csv reads the header of the variant table.
import csv

# dataclass defines the cohort container.
from dataclasses import dataclass

# Path handles file locations independently of the operating system.
from pathlib import Path

# numpy computes minima; pandas holds the tables.
import numpy as np
import pandas as pd

# AlphaMissense pathogenic at or above this score
# (docs/analysis_spec.md section 2).
AM_CUTOFF = 0.564
# ESM1b pathogenic at or below this score.
ESM_CUTOFF = -7.5
# Columns 6 to 137 of the variant table (by header index) are the
# descriptors.
DESCRIPTOR_SLICE = slice(5, 137)
# Columns that carry labels, never features.
LABEL_COLUMNS = ("Variant", "Significance", "Source", "Annotation")
# The seven domain indicators.
FLAG_COLUMNS = ("ECD1", "ECD2", "TMD", "NBD1", "NBD2", "RD1", "RD2")
# Label sources and significance classes excluded from every analysis.
EXCLUDED_SOURCES = ("COSMIC", "gnomAD")
EXCLUDED_SIGNIFICANCE = ("VUS",)


@dataclass
class Cohort:
    """The cohort, its feature matrix and the exclusion flow."""

    # One row per discordant variant, with scores.
    frame: pd.DataFrame
    # Descriptors plus domain flags, same rows.
    features: pd.DataFrame
    # All labelled variants after the exclusions.
    labelled: pd.DataFrame
    # Number of variants after each exclusion step.
    flow: dict


def read_inputs(root: Path):
    """Return the table, scores, flags and descriptors."""
    # Path of the variant table.
    table_path = (
        root / "inputs" / "ABCA4_mutations_annotated_with_features.csv"
    )
    # Descriptor names are read from the header by position.
    header = next(csv.reader(table_path.open()))
    descriptors = header[DESCRIPTOR_SLICE]
    # No label column may be mistaken for a descriptor.
    assert not set(LABEL_COLUMNS) & set(descriptors)
    # The variant table itself.
    table = pd.read_csv(table_path)
    # AlphaMissense scores indexed by variant name.
    am = pd.read_csv(
        root / "data" / "derived" / "alphamissense_P78363.tsv", sep="\t"
    ).set_index("protein_variant")["am_pathogenicity"]
    # Recomputed ESM1b scores indexed by variant name.
    esm = pd.read_csv(
        root / "data" / "derived" / "esm1b_recomputed_P78363.csv"
    ).set_index("variant")["score"]
    # Domain flags per residue; the first column is the position.
    flags = pd.read_csv(root / "data" / "derived" / "domain_flags_P78363.csv")
    flags = flags.rename(columns={flags.columns[0]: "Position"})
    return table, am, esm, flags, descriptors


def build_cohort(
    table,
    am,
    esm,
    flags,
    descriptors,
    am_cutoff=AM_CUTOFF,
    esm_cutoff=ESM_CUTOFF,
) -> Cohort:
    """Apply the exclusions, make the calls and code the direction.

    Direction is 1 when only AlphaMissense calls pathogenic and 0 when
    only ESM1b does. Variants called by both or by neither are not in
    the cohort.
    """
    # Count the variants after each exclusion step.
    flow = {"supplied": len(table)}
    # Exclusion 1: COSMIC variants.
    t = table[table["Source"] != "COSMIC"]
    flow["after_cosmic"] = len(t)
    # Exclusion 2: variants of uncertain significance.
    t = t[~t["Significance"].isin(EXCLUDED_SIGNIFICANCE)]
    flow["after_vus"] = len(t)
    # Exclusion 3: gnomAD-labelled variants.
    t = t[t["Source"] != "gnomAD"]
    flow["labelled_after_exclusions"] = len(t)
    # None of the excluded groups may remain.
    assert not t["Source"].isin(EXCLUDED_SOURCES).any()
    assert not t["Significance"].isin(EXCLUDED_SIGNIFICANCE).any()

    # Work on a copy, then attach both tools' scores.
    t = t.copy()
    t["am_score"] = t["Variant"].map(am)
    t["esm_score"] = t["Variant"].map(esm)
    assert not t[["am_score", "esm_score"]].isna().any().any(), (
        "missing score"
    )
    # docs/analysis_spec.md section 2: no variant displays exactly
    # 0.564, so ">=" and ">" give the same calls.
    assert not (t["am_score"] == am_cutoff).any()
    # Pathogenic calls of the two tools.
    t["am_call"] = t["am_score"] >= am_cutoff
    t["esm_call"] = t["esm_score"] <= esm_cutoff
    # Attach the domain flags by residue position.
    t = t.merge(flags[["Position", *FLAG_COLUMNS]], on="Position", how="left")
    assert not t[list(FLAG_COLUMNS)].isna().any().any()

    # All labelled variants, and those the tools call differently.
    labelled = t.reset_index(drop=True)
    discordant = labelled[labelled["am_call"] ^ labelled["esm_call"]].copy()
    # Outcome: 1 = AlphaMissense only, 0 = ESM1b only.
    discordant["direction"] = discordant["am_call"].astype(int)
    discordant = discordant.reset_index(drop=True)
    # No excluded variant can have entered the cohort
    # (docs/analysis_spec.md section 11).
    assert not discordant["Source"].isin(EXCLUDED_SOURCES).any()
    assert not discordant["Significance"].isin(EXCLUDED_SIGNIFICANCE).any()
    # Counts for the flow table.
    flow["discordant"] = len(discordant)
    flow["am_only"] = int((discordant["direction"] == 1).sum())
    flow["esm_only"] = int((discordant["direction"] == 0).sum())
    flow["am_only_positions"] = int(
        discordant.loc[discordant["direction"] == 1, "Position"].nunique()
    )
    flow["positions"] = int(discordant["Position"].nunique())

    # Features: descriptors plus domain flags, as floating point.
    features = discordant[list(descriptors) + list(FLAG_COLUMNS)].astype(float)
    return Cohort(discordant, features, labelled, flow)


def feasibility(cohort: Cohort, n_folds_positive_counts=None) -> dict:
    """Evaluate the feasibility floors on the outcome counts."""
    # The discordant variants and the smaller direction.
    d = cohort.frame
    smaller = d["direction"].value_counts().idxmin()
    # Variants and positions in the smaller direction.
    n_small = int((d["direction"] == smaller).sum())
    positions_small = int(
        d.loc[d["direction"] == smaller, "Position"].nunique()
    )
    # Counts and whether they reach the floors (30 variants, 20
    # positions).
    result = {
        "smaller_direction": "AlphaMissense-only"
        if smaller == 1
        else "ESM1b-only",
        "n_smaller": n_small,
        "positions_smaller": positions_small,
        "floor_variants": n_small >= 30,
        "floor_positions": positions_small >= 20,
    }
    # Optional floor of four positives in every outer test fold.
    if n_folds_positive_counts is not None:
        result["min_per_outer_test_fold"] = int(
            np.min(n_folds_positive_counts)
        )
        result["floor_per_fold"] = bool(np.min(n_folds_positive_counts) >= 4)
    return result
