"""Refit the discordant models at the ClinGen Supporting thresholds.

Post hoc and exploratory (docs/analysis_spec.md section 9). The
discordant cohort is rebuilt with AlphaMissense >= 0.792 and ESM1b <=
-10.7, the Supporting pathogenic thresholds of both tools, and three
models are fitted with the pipeline, fold rule and seed of the primary
analysis: the full 140-feature model, the domain family alone and a
position-only spline. Only this pair is refitted. The readings that are
evaluated at the end (R1 to R3) were fixed in the specification before
this script was first run. The primary run is evaluated by the same
rules for reference. Writes results/cal_discordant_*.csv,
cal_discordant_only_domain_*.csv, cal_folds_position_only.csv,
cal_refit_summary.csv, cal_cohort_overlap.csv and cal_readings.csv.
Usage: python3 -I scripts/run_calibrated_cutoff_models.py
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# sys gives the import path.
import sys

# time reports how long each fit takes.
import time

# Path handles file locations independently of the operating system.
from pathlib import Path

# pandas holds the feature matrices and the result tables.
import pandas as pd

# joblib.Memory caches fitted transformers between runs.
from joblib import Memory

# Repository root, one level above scripts/.
ROOT = Path(__file__).resolve().parents[1]

# Make the package and the sibling scripts importable.
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

# Package and script modules (imported after the path edit, hence noqa).
from run_concordance_models import families  # noqa: E402

from abca4_discordance import cohort as C  # noqa: E402
from abca4_discordance import evaluate as E  # noqa: E402
from abca4_discordance import pipeline as P  # noqa: E402
from abca4_discordance.nested import run_nested  # noqa: E402

# Result tables are written here.
OUT = ROOT / "results"
# ClinGen Supporting pathogenic thresholds (claims register C87).
AM_CAL = 0.792
ESM_CAL = -10.7
# Counts fixed in the specification for this pair.
EXPECTED = {"n": 235, "am_only": 106, "esm_only": 129}


def cohort_at(am_cutoff: float, esm_cutoff: float):
    """Return the discordant cohort for one cutoff pair."""
    # Read the inputs and build the cohort at the requested cutoffs.
    table, am, esm, flags, desc = C.read_inputs(ROOT)
    return C.build_cohort(table, am, esm, flags, desc,
                          am_cutoff=am_cutoff, esm_cutoff=esm_cutoff)


def fold_row(folds: pd.DataFrame, oof=None, y=None) -> dict:
    """Summarise a per-fold table (and pooled scores if given)."""
    # Fold-level mean and spread of the AUC, and the smallest test set.
    row = {
        "mean_fold_auc": folds["auc"].mean(),
        "sd_fold_auc": folds["auc"].std(ddof=1),
        "mean_fold_ap": folds["ap"].mean(),
        "min_test_positives": int(folds["n_test_positive"].min()),
    }
    # Pooled metrics need the out-of-fold scores.
    if oof is not None:
        pooled = E.pooled_metrics(y, oof)
        row["pooled_auc"] = pooled["pooled_auc"]
        row["pooled_ap"] = pooled["pooled_ap"]
    # Return the one-row summary.
    return row


def ecd1_counts(frame: pd.DataFrame) -> tuple[int, int, int, int]:
    """Return AlphaMissense-only and ESM1b-only counts, and in ECD1."""
    # Split the cohort by direction.
    am_only = frame[frame["direction"] == 1]
    esm_only = frame[frame["direction"] == 0]
    # Counts of each direction and of those inside ECD1.
    return (len(am_only), int((am_only["ECD1"] == 1).sum()),
            len(esm_only), int((esm_only["ECD1"] == 1).sum()))


def readings(tag: str, full: dict, domain: dict, position: dict,
             frame: pd.DataFrame) -> list[dict]:
    """Evaluate the three readings fixed in the specification."""
    # Spread of the full model's fold AUCs is the yardstick for R1, R2.
    spread = full["sd_fold_auc"]
    # R1: domain family alone within the fold spread of the full model.
    d_dom = abs(domain["mean_fold_auc"] - full["mean_fold_auc"])
    # R2: position-only within the fold spread of the full model.
    d_pos = abs(position["mean_fold_auc"] - full["mean_fold_auc"])
    # R3: ECD1 share is larger among AlphaMissense-only variants.
    n_am, am_in, n_esm, esm_in = ecd1_counts(frame)
    share_am, share_esm = am_in / n_am, esm_in / n_esm
    # One row per reading with the numbers and the verdict.
    return [
        {"run": tag, "reading": "R1 domain alone within fold spread",
         "value": d_dom, "limit": spread, "met": bool(d_dom <= spread)},
        {"run": tag, "reading": "R2 position only within fold spread",
         "value": d_pos, "limit": spread, "met": bool(d_pos <= spread)},
        {"run": tag, "reading": "R3 ECD1 share AM-only > ESM1b-only",
         "value": share_am, "limit": share_esm,
         "met": bool(share_am > share_esm)},
    ]


def main() -> None:
    """Build the cohort, fit the three models, write the tables."""
    # Primary cohort (developers' cutoffs) and the refit cohort.
    primary = cohort_at(C.AM_CUTOFF, C.ESM_CUTOFF)
    cal = cohort_at(AM_CAL, ESM_CAL)
    frame = cal.frame
    # The counts were fixed in the specification before the refit.
    assert len(frame) == EXPECTED["n"], len(frame)
    assert int(frame["direction"].sum()) == EXPECTED["am_only"]
    assert int((frame["direction"] == 0).sum()) == EXPECTED["esm_only"]
    # Features with the MTR3D-AF2 column, outcome and positions.
    X = P.add_mtr3d(frame["Position"], cal.features)
    y = frame["direction"].to_numpy()
    positions = frame["Position"].to_numpy()
    assert X.shape[1] == 140, X.shape

    # Overlap of the two cohorts, by variant name.
    both = primary.frame.merge(
        frame, on="Variant", suffixes=("_primary", "_cal"))
    pd.Series({
        "primary_n": len(primary.frame), "refit_n": len(frame),
        "shared": len(both),
        "shared_same_direction": int(
            (both["direction_primary"] == both["direction_cal"]).sum()),
    }).to_csv(OUT / "cal_cohort_overlap.csv", header=["value"])

    # Full 140-feature model; writes cal_discordant_*.csv.
    t0 = time.time()
    P.fit("cal_discordant", X, y, positions, True)
    print(f"  full fit {time.time() - t0:.0f} s", flush=True)
    # Domain family alone; writes cal_discordant_only_domain_*.csv.
    domain_cols = families(X.columns)["Domain"]
    assert len(domain_cols) == 7, domain_cols
    t0 = time.time()
    P.fit("cal_discordant_only_domain", X[domain_cols], y, positions, True)
    print(f"  domain alone {time.time() - t0:.0f} s", flush=True)
    # Position-only cubic spline, the same comparator as the primary.
    pos = frame["Position"].astype(float).to_numpy()
    X_pos = pd.DataFrame({"Position": pos}, index=cal.features.index)
    out = run_nested(X_pos, y, positions, seed=P.SEED, tol=P.TOL,
                     max_iter=P.MAX_ITER,
                     memory=Memory(OUT / "cache", verbose=0),
                     n_jobs=P.N_JOBS, position_column="Position")
    out["folds"].to_csv(OUT / "cal_folds_position_only.csv")

    # Summary of the three refit models (pooled scores of the two
    # fitted by P.fit are in their summary files).
    def from_files(prefix: str) -> dict:
        """Return the fold summary and pooled metrics of a fit."""
        # Per-fold table and one-row summary written by P.fit.
        folds = pd.read_csv(OUT / f"{prefix}_folds.csv")
        pooled = pd.read_csv(OUT / f"{prefix}_summary.csv",
                             index_col=0)["value"]
        # Fold summary plus the pooled AUC and AP.
        row = fold_row(folds)
        row.update(pooled_auc=pooled["pooled_auc"],
                   pooled_ap=pooled["pooled_ap"])
        return row

    # Full model and domain family alone, from their written tables.
    full = from_files("cal_discordant")
    domain = from_files("cal_discordant_only_domain")
    # Position-only model, from the run above.
    position = fold_row(out["folds"], out["oof_scores"], y)
    # One row per refit model.
    summary = pd.DataFrame({"full model (140 features)": full,
                            "domain family alone": domain,
                            "position only": position}).T
    # Save the summary table.
    summary.to_csv(OUT / "cal_refit_summary.csv")

    # Primary run, from the committed results, evaluated by the rules.
    p_full = fold_row(pd.read_csv(OUT / "v2_discordant_folds.csv"))
    p_dom = fold_row(pd.read_csv(OUT / "v2_discordant_only_domain_folds.csv"))
    p_pos = fold_row(pd.read_csv(OUT / "folds_all_position_only.csv"))
    rows = readings("primary (0.564, -7.5)", p_full, p_dom, p_pos,
                    primary.frame)
    # The same rules on the refit.
    rows += readings("refit (0.792, -10.7)", full, domain, position, frame)
    pd.DataFrame(rows).to_csv(OUT / "cal_readings.csv", index=False)
    # Print everything that is reported.
    print(summary.round(3).to_string(), flush=True)
    print(pd.DataFrame(rows).round(3).to_string(), flush=True)


# Run only when executed as a script.
if __name__ == "__main__":
    # Refit at the calibrated thresholds.
    main()
