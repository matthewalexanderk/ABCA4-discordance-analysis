"""Two descriptive sensitivity analyses on the labelled cohort.

Both are post hoc and are not used to choose anything in the models.

1. Position bootstrap of the pooled discordant AUC and average
   precision. The discordant model is refitted with the pipeline and
   folds of scripts/run_concordance_models.py (the refit must reproduce
   results/v2_discordant_folds.csv, which is asserted). Its out-of-fold
   scores are pooled and the 190 positions are resampled with
   replacement (1,000 draws, seed 42) by ``evaluate.cluster_bootstrap``.
   A second route, ``scipy.stats.bootstrap`` with the percentile method,
   is run on the same scores and reported beside it. The model is not
   refitted within a draw, so the interval describes the fitted fold
   models and is not a confidence interval for the method.
2. Cutoff sweep. The number of variants called pathogenic by exactly one
   tool, per direction, over two 3 x 3 grids. The calibrated grid pairs
   the developers' cutoffs (AlphaMissense 0.564, ESM1b -7.5) with the
   ClinGen-calibrated Supporting and Moderate pathogenic thresholds of
   Bergquist et al. 2025, Table 1 (AlphaMissense 0.792 and 0.906, ESM1b
   -10.7 and -12.2; claims register C87). The round-number grid uses
   AlphaMissense 0.34 (the developers' lower ambiguity bound), 0.564 and
   0.8 (a rounding of 0.792) with ESM1b -6.0, -7.5 and -9.0; the points
   other than the developers' cutoffs are round numbers without a
   published anchor. Counts only: the models are not refitted.

Writes results/discordant_oof_scores.csv,
results/bootstrap_pooled_auc.csv and results/cutoff_sweep.csv.
Usage:
python3 -I scripts/run_sensitivity.py
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# sys gives access to the import path.
import sys

# Path handles file locations independently of the operating system.
from pathlib import Path

# numpy holds the score arrays and the random generator.
import numpy as np

# pandas reads and writes the tables.
import pandas as pd

# joblib.Memory caches fitted transformers between runs.
from joblib import Memory

# scipy provides the second bootstrap route.
from scipy import stats

# Repository root, one level above scripts/.
ROOT = Path(__file__).resolve().parents[1]

# Make the package importable without installing it.
sys.path.insert(0, str(ROOT / "src"))

# Package modules (imported after the path edit, hence the noqa
# markers).
from abca4_discordance import cohort as C  # noqa: E402
from abca4_discordance import evaluate as E  # noqa: E402
from abca4_discordance import pipeline as P  # noqa: E402
from abca4_discordance.nested import run_nested  # noqa: E402

# Result tables are written here.
OUT = ROOT / "results"
# Bootstrap draws and the seed shared by both routes.
N_DRAWS, SEED = 1000, 42
# Cutoff grids as {name: (AlphaMissense points, ESM1b points)}, each
# point being (cutoff, basis). AlphaMissense is pathogenic at or above
# its cutoff and ESM1b at or below.
GRIDS = {
    "calibrated": (
        ((0.564, "developer, 90% precision"),
         (0.792, "ClinGen Supporting pathogenic"),
         (0.906, "ClinGen Moderate pathogenic")),
        ((-7.5, "developer, TPR 81% TNR 82%"),
         (-10.7, "ClinGen Supporting pathogenic"),
         (-12.2, "ClinGen Moderate pathogenic")),
    ),
    "round_number": (
        ((0.34, "developer, lower ambiguity bound"),
         (0.564, "developer, 90% precision"),
         (0.8, "round number near ClinGen Supporting 0.792")),
        ((-6.0, "round number"),
         (-7.5, "developer, TPR 81% TNR 82%"),
         (-9.0, "round number")),
    ),
}


def refit_discordant():
    """Refit the discordant model; return outcome, positions, scores."""
    # Build the discordant cohort from the supplied inputs.
    table, am, esm, flags, desc = C.read_inputs(ROOT)
    co = C.build_cohort(table, am, esm, flags, desc)
    # Attach the MTR3D-AF2 feature to get the 140 features.
    X = P.add_mtr3d(co.frame["Position"], co.features)
    y = co.frame["direction"].to_numpy()
    pos = co.frame["Position"].to_numpy()
    # Variant names, to label the saved scores.
    names = co.frame["Variant"].to_numpy()
    # The cohort has 237 variants, 40 of them AlphaMissense-only.
    assert len(y) == 237 and int(y.sum()) == 40 and X.shape[1] == 140
    # Run the same nested cross-validation as the main script.
    out = run_nested(X, y, pos, seed=P.SEED, tol=P.TOL,
                     max_iter=P.MAX_ITER,
                     memory=Memory(OUT / "cache", verbose=0),
                     n_jobs=P.N_JOBS)
    # The refit must reproduce the committed per-fold table.
    committed = pd.read_csv(OUT / "v2_discordant_folds.csv", index_col=0)
    new = out["folds"].reset_index(drop=True)
    # The empty "reason" column reads back with another dtype, so it is
    # checked separately and the numeric columns are compared.
    assert new["reason"].fillna("").eq("").all()
    assert committed["reason"].isna().all()
    pd.testing.assert_frame_equal(
        new.drop(columns="reason"),
        committed.drop(columns="reason").reset_index(drop=True),
        check_exact=False, rtol=1e-9)
    # Return the outcome, positions, pooled scores and variant names.
    return y, pos, np.asarray(out["oof_scores"], dtype=float), names


def scipy_percentile_route(y, pos, scores):
    """Return the 2.5th and 97.5th AUC percentiles (scipy)."""
    # Resample position identifiers, the clusters of the design.
    ids = np.unique(pos)
    # Rows belonging to each position.
    rows = {p: np.flatnonzero(pos == p) for p in ids}

    def auc_of(drawn):
        """AUC over the drawn positions; NaN if one class."""
        # Collect the rows of every drawn position, with multiplicity.
        take = np.concatenate([rows[p] for p in drawn])
        # A single-class draw has no AUC.
        if y[take].min() == y[take].max():
            return np.nan
        # Pooled AUC of the drawn rows.
        return E.pooled_metrics(y[take], scores[take])["pooled_auc"]

    # Percentile method, same number of draws and seed as the other
    # route.
    res = stats.bootstrap((ids,), auc_of, vectorized=False,
                          n_resamples=N_DRAWS, method="percentile",
                          confidence_level=0.95,
                          rng=np.random.default_rng(SEED))
    # Return the interval endpoints.
    return (float(res.confidence_interval.low),
            float(res.confidence_interval.high))


def bootstrap() -> None:
    """Write the pooled out-of-fold scores and the bootstrap summary."""
    # Refit and pool the out-of-fold scores.
    y, pos, scores, names = refit_discordant()
    # Keep the scores so that the figures and checks can reuse them.
    pd.DataFrame({"variant": names, "position": pos, "direction": y,
                  "score": scores}).to_csv(
        OUT / "discordant_oof_scores.csv", index=False)
    # Pooled AUC must equal the value in the committed summary.
    summary = pd.read_csv(OUT / "v2_discordant_summary.csv", index_col=0)
    pooled = E.pooled_metrics(y, scores)["pooled_auc"]
    assert abs(pooled - summary.loc["pooled_auc", "value"]) < 1e-9
    # Primary route: the package's cluster bootstrap.
    boot = E.cluster_bootstrap(y, scores, pos, n=N_DRAWS, seed=SEED)
    # Second route: scipy's percentile bootstrap.
    lo, hi = scipy_percentile_route(y, pos, scores)
    # One row per quantity.
    rows = {
        "pooled_auc": pooled,
        "n_positions": len(np.unique(pos)),
        "n_draws": N_DRAWS,
        "seed": SEED,
        "auc_p2.5": boot["auc"]["p2.5"],
        "auc_median": boot["auc"]["median"],
        "auc_p97.5": boot["auc"]["p97.5"],
        "auc_n_single_class_draws": boot["auc"]["n_nan"],
        "ap_p2.5": boot["ap"]["p2.5"],
        "ap_median": boot["ap"]["median"],
        "ap_p97.5": boot["ap"]["p97.5"],
        "scipy_auc_p2.5": lo,
        "scipy_auc_p97.5": hi,
    }
    pd.Series(rows).to_csv(OUT / "bootstrap_pooled_auc.csv",
                           header=["value"])
    # Show the headline numbers of both routes.
    print("pooled", round(pooled, 4),
          "cluster_bootstrap", round(boot["auc"]["p2.5"], 3),
          round(boot["auc"]["p97.5"], 3),
          "scipy", round(lo, 3), round(hi, 3))


def sweep() -> None:
    """Count one-tool calls over the cutoff grid and write the table."""
    # The 905 labelled variants with both tools' scores.
    t, _ = P.build_all_variants()
    rows = []
    for grid, (am_points, esm_points) in GRIDS.items():
        for a, a_basis in am_points:
            for e, e_basis in esm_points:
                # Pathogenic calls of each tool at this pair of cutoffs.
                ap, ep = t.am_score >= a, t.esm_score <= e
                # Counts of agreement and of each direction of
                # disagreement.
                rows.append({
                    "grid": grid,
                    "am_cutoff": a, "am_basis": a_basis,
                    "esm_cutoff": e, "esm_basis": e_basis,
                    "developer_pair": bool(a == C.AM_CUTOFF
                                           and e == C.ESM_CUTOFF),
                    "n_both": int((ap & ep).sum()),
                    "n_neither": int((~ap & ~ep).sum()),
                    "n_am_only": int((ap & ~ep).sum()),
                    "n_esm_only": int((~ap & ep).sum()),
                })
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "cutoff_sweep.csv", index=False)
    # In each grid the developers' pair must reproduce the cohort of the
    # models.
    for _, p in df[df.developer_pair].iterrows():
        assert (p.n_both, p.n_neither, p.n_am_only, p.n_esm_only) == (
            499, 169, 40, 197)
    # Show the full table.
    print(df.drop(columns=["am_basis", "esm_basis"]).to_string(index=False))


def main() -> None:
    """Run the bootstrap and then the cutoff sweep."""
    # Bootstrap of the pooled discordant AUC.
    bootstrap()
    # Counts over the cutoff grid.
    sweep()


# Run only when executed as a script.
if __name__ == "__main__":
    # Run both analyses.
    main()
