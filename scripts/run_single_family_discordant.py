"""Single-family runs for the discordant model: keep one family only.

Same cohort, outcome, pipeline and outer folds as
scripts/run_concordance_models.py (237 variants, 1 = AlphaMissense only;
elastic net, filters and C chosen inside each training fold, five
position-grouped folds, seed 42). A family alone is partly a different
model, because the correlation and VIF filters act on a different set of
features, so the numbers show what a family can do on its own and are
not feature importances. Compare with the full model and with the
smooth-position-only comparator (all_position_runs.csv). Writes
results/v2_discordant_only_<family>_{folds,summary,selection,shap,
shap_per_variant}.csv.
Usage: python3 -I
scripts/run_single_family_discordant.py [domain conservation
structurebased]
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# sys gives the command line and the import path.
import sys

# time reports how long each run takes.
import time

# Path handles file locations independently of the operating system.
from pathlib import Path

# Repository root, one level above scripts/.
ROOT = Path(__file__).resolve().parents[1]

# Make the package and the sibling scripts importable.
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

# Package and script modules (imported after the path edit, hence noqa).
from run_concordance_models import families  # noqa: E402

from abca4_discordance import cohort as C  # noqa: E402
from abca4_discordance import pipeline as P  # noqa: E402

# Command-line key to family name in the feature-family table.
FAMILY = {
    "domain": "Domain",
    "conservation": "Conservation",
    "structurebased": "Structure-based",
}


def main() -> None:
    """Fit the discordant model on each requested family alone."""
    # Build the discordant cohort from the supplied inputs.
    table, am, esm, flags, desc = C.read_inputs(ROOT)
    co = C.build_cohort(table, am, esm, flags, desc)
    # It has 237 variants, 40 of them AlphaMissense-only.
    assert len(co.frame) == 237 and int(co.frame["direction"].sum()) == 40
    # The 140 features, the outcome and the residue positions.
    X = P.add_mtr3d(co.frame["Position"], co.features)
    y = co.frame["direction"].to_numpy()
    pos = co.frame["Position"].to_numpy()
    # Feature names of each family.
    fam = families(X.columns)
    # Families to run: the command-line choices or all three.
    for key in (sys.argv[1:] or list(FAMILY)):
        cols = fam[FAMILY[key]]
        assert set(cols) <= set(X.columns)
        # Fit the full pipeline on this family's columns only.
        t0 = time.time()
        print(key, "features", len(cols), flush=True)
        P.fit(f"v2_discordant_only_{key}", X[cols], y, pos, True)
        print(f"  {key} alone: {time.time() - t0:.0f} s", flush=True)


# Run only when executed as a script.
if __name__ == "__main__":
    # Fit the single-family models.
    main()
