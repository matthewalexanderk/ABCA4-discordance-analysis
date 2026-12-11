"""Position check over all 237 discordant variants (not only ECD1).

Residue position enters as a cubic B-spline with five quantile knots
fitted on each training set; the position-only model sees no descriptor.
Runs share the discordant model's folds (same seed and position groups),
so scripts/run_concordance_models.py must be run first. The
position-only run is compared with 100 permutations of the direction
labels among variants. Writes results/folds_all_*.csv,
all_position_runs.csv and all_position_only_label_null.csv.
Usage:
python3 -I scripts/run_position_check_all.py
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# sys gives the import path.
import sys

# Path handles file locations independently of the operating system.
from pathlib import Path

# pandas holds the feature matrices and the result tables.
import pandas as pd

# joblib.Memory caches fitted transformers between runs.
from joblib import Memory

# Repository root, one level above scripts/.
ROOT = Path(__file__).resolve().parents[1]

# Make the package importable without installing it.
sys.path.insert(0, str(ROOT / "src"))

# Package modules (imported after the path edit, hence the noqa
# markers).
from abca4_discordance import analyses as A  # noqa: E402
from abca4_discordance import cohort as C  # noqa: E402
from abca4_discordance import evaluate as E  # noqa: E402
from abca4_discordance import pipeline as P  # noqa: E402
from abca4_discordance.nested import run_nested  # noqa: E402

# Result tables are written here.
OUT = ROOT / "results"


def main() -> None:
    """Run the position runs and the label null; write the tables."""
    # Build the discordant cohort from the supplied inputs.
    table, am, esm, flags, descriptors = C.read_inputs(ROOT)
    cohort = C.build_cohort(table, am, esm, flags, descriptors)
    frame, features = cohort.frame, cohort.features
    # Outcome and residue positions (grouping and spline input).
    y = frame["direction"].to_numpy()
    positions = frame["Position"].to_numpy()
    pos = frame["Position"].astype(float).to_numpy()
    assert "Position" not in features.columns
    # Position alone, and the descriptors plus position.
    X_pos = pd.DataFrame({"Position": pos}, index=features.index)
    X_both = features.copy()
    X_both["Position"] = pos
    # Cache shared with the other scripts.
    memory = Memory(OUT / "cache", verbose=0)

    # Summary rows of the runs, one per model.
    runs = {}
    for name, X in (("position only", X_pos),
                    ("descriptors plus position", X_both)):
        # Same pipeline and folds as the discordant model.
        out = run_nested(X, y, positions, seed=P.SEED, tol=P.TOL,
                         max_iter=P.MAX_ITER, memory=memory,
                         n_jobs=P.N_JOBS, position_column="Position")
        out["folds"].to_csv(
            OUT / f"folds_all_{name.replace(' ', '_')}.csv")
        # Pooled metrics over the out-of-fold scores.
        pooled = E.pooled_metrics(y, out["oof_scores"])
        runs[name] = {
            "mean_fold_auc": out["folds"]["auc"].mean(),
            "sd_fold_auc": out["folds"]["auc"].std(ddof=1),
            "mean_fold_ap": out["folds"]["ap"].mean(),
            "pooled_auc": pooled["pooled_auc"],
            "pooled_ap": pooled["pooled_ap"],
            "min_test_positives": int(out["folds"]["n_test_positive"].min()),
        }
        print(name, {k: round(float(v), 3) for k, v in runs[name].items()},
              flush=True)
    # The full model's folds were written by run_concordance_models.py.
    full = pd.read_csv(OUT / "v2_discordant_folds.csv")
    runs["full model (140 features)"] = {
        "mean_fold_auc": full["auc"].mean(),
        "sd_fold_auc": full["auc"].std(ddof=1),
        "mean_fold_ap": full["ap"].mean(),
        "min_test_positives": int(full["n_test_positive"].min()),
    }
    pd.DataFrame(runs).T.to_csv(OUT / "all_position_runs.csv")

    # Null distribution: permute the direction labels among variants.
    null = A.permutation_null(
        X_pos, y, positions, n_permutations=100, seed=P.SEED,
        n_jobs=P.N_JOBS, tol=P.TOL, max_iter=P.MAX_ITER,
        position_column="Position")
    pd.DataFrame(null["null"], columns=["mean_fold_auc", "pooled_auc"]
                 ).to_csv(OUT / "all_position_only_label_null.csv")
    # Summary of the null (everything but the raw draws).
    print({k: v for k, v in null.items() if k != "null"}, flush=True)


# Run only when executed as a script.
if __name__ == "__main__":
    # Run the position check.
    main()
