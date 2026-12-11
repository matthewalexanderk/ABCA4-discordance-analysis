"""Concordant and discordant models with leave-one-family-out ablation.

Feature set: 140 features in five families (descriptors in the variant
table, 7 domain indicators and MTR3D-AF2 at 14 angstrom). Neither tool's
score is a feature. Both models use the same pipeline: elastic net
(l1_ratio 0.5, saga, balanced class weights), C chosen by the
one-standard-error rule on inner folds, five outer folds grouped by
residue position, seed 42. concordant   variants on which the tools
agree (both call pathogenic or neither does); outcome 1 = both call
pathogenic discordant   variants called pathogenic by exactly one tool;
outcome 1 = AlphaMissense only Both are fitted on the labelled cohort
after the exclusions (COSMIC, uncertain significance, gnomAD-labelled).
Ablation: leave one family out and refit the whole pipeline on the same
folds. The five families are in data/derived/feature_families_P78363.csv
and each feature belongs to exactly one family. Writes
results/v2_<model>_*.csv and v2_<model>_without_<family>_folds.csv.
Usage: python3 -I scripts/run_concordance_models.py [concordant
discordant]
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# sys gives the command line and the import path.
import sys

# time reports how long each fit takes.
import time

# Path handles file locations independently of the operating system.
from pathlib import Path

# pandas reads the feature-family table.
import pandas as pd

# Repository root, one level above scripts/.
ROOT = Path(__file__).resolve().parents[1]

# Make the package importable without installing it.
sys.path.insert(0, str(ROOT / "src"))

# Cohort construction and the shared pipeline steps (imports follow the
# path edit above, hence the noqa markers).
from abca4_discordance import cohort as C  # noqa: E402
from abca4_discordance import pipeline  # noqa: E402

# Table assigning every feature to one of the five families.
GROUPS_FILE = ROOT / "data" / "derived" / "feature_families_P78363.csv"


def families(columns) -> dict[str, list[str]]:
    """Return ``{family: [features]}``; check it covers ``columns``."""
    # Read the feature-to-family table.
    g = pd.read_csv(GROUPS_FILE)
    # Each feature appears once and the table matches the feature set.
    assert g.feature.is_unique and set(g.feature) == set(columns), (
        "group table and feature set differ"
    )
    # Group the features by family name.
    return {fam: list(sub.feature) for fam, sub in g.groupby("proposed_group")}


def main() -> None:
    """Fit the requested models and every leave-one-family-out arm."""
    # Models to run: the command-line choices or both.
    which = sys.argv[1:] or ["concordant", "discordant"]
    # The 905 labelled variants and their 139 features.
    t, X0 = pipeline.build_all_variants()
    # Collect (features, outcome, positions) for each model.
    jobs = {}
    if "concordant" in which:
        # Keep variants on which the two tools agree.
        keep = (t.am_call == t.esm_call).to_numpy()
        tt = t[keep]
        # The concordant cohort has 668 variants, 499 called by both.
        assert len(tt) == 668 and int(tt.am_call.sum()) == 499, (
            len(tt), int(tt.am_call.sum()))
        # Outcome 1 = both call pathogenic.
        jobs["concordant"] = (
            pipeline.add_mtr3d(tt.Position, X0[keep]),
            tt.am_call.to_numpy(),
            tt.Position.to_numpy(),
        )
    if "discordant" in which:
        # Build the discordant cohort from the supplied inputs.
        table, am, esm, flags, desc = C.read_inputs(ROOT)
        co = C.build_cohort(table, am, esm, flags, desc)
        # It has 237 variants, 40 of them AlphaMissense-only.
        assert len(co.frame) == 237 and int(co.frame["direction"].sum()) == 40
        # Outcome 1 = AlphaMissense only.
        jobs["discordant"] = (
            pipeline.add_mtr3d(co.frame["Position"], co.features),
            co.frame["direction"].to_numpy(),
            co.frame["Position"].to_numpy(),
        )
    for name, (X, y, pos) in jobs.items():
        # Every model uses exactly the 140 features.
        assert X.shape[1] == 140, X.shape
        # No feature may carry either tool's score or class.
        bad = [
            c for c in X.columns
            if any(k in c.lower()
                   for k in ("alphamissense", "am_score", "am_class", "esm"))
        ]
        assert not bad, bad
        # Assign the columns to families.
        fam = families(X.columns)
        # Report the cohort and the family sizes.
        print(name, "n", len(y), "positives", int(y.sum()), "features",
              X.shape[1], {k: len(v) for k, v in fam.items()}, flush=True)
        # Fit the full model and write all result tables.
        t0 = time.time()
        pipeline.fit(f"v2_{name}", X, y, pos, True)
        print(f"  full fit {time.time() - t0:.0f} s", flush=True)
        # Refit with each family removed, on the same folds.
        for f, cols in fam.items():
            t0 = time.time()
            tag = f.split()[0].lower().replace("-", "")
            pipeline.fit(f"v2_{name}_without_{tag}", X.drop(columns=cols),
                         y, pos, False)
            print(f"  without {f}: {time.time() - t0:.0f} s", flush=True)


# Run only when executed as a script.
if __name__ == "__main__":
    # Fit the models.
    main()
