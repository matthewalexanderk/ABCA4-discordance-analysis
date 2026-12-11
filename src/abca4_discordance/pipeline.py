"""Shared steps of the concordant and discordant models.

The cohort of 905 labelled variants, the 140-feature matrix, and the
nested cross-validation run with its per-model result tables. The
scripts in ``scripts/`` call these functions so that every model uses
the same settings.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# Path handles file locations independently of the operating system.
from pathlib import Path

# pandas holds the variant table and the result tables.
import pandas as pd

# shap explains each fold's held-out variants.
import shap

# joblib.Memory caches the fitted transformers between runs.
from joblib import Memory

# Cohort construction and the evaluation helpers of this package.
from abca4_discordance import cohort as C
from abca4_discordance import evaluate as E
from abca4_discordance.nested import run_nested

# Seed, solver tolerance, iteration limit and parallel jobs for every
# fit.
SEED, TOL, MAX_ITER, N_JOBS = 42, 1e-8, 100000, 5
# Repository root, two levels above this file's package folder.
ROOT = Path(__file__).resolve().parents[2]
# Result tables are written here.
OUT = ROOT / "results"
# MTR3D-AF2 score per residue, built by
# data_pipeline/build_mtr3d_feature.py.
MTR3D_FILE = ROOT / "data" / "derived" / "mtr3d_af2_P78363.csv"
# Name of the MTR3D-AF2 feature column.
MTR3D = "MTR3D_AF2_14A"


def build_all_variants():
    """Return the 905 labelled variants and their 139 features.

    COSMIC variants, variants of uncertain significance and
    gnomAD-labelled variants are excluded. Neither tool's score is a
    feature.
    """
    # Read the supplied table and the two tools' scores.
    table, am, esm, flags, descriptors = C.read_inputs(ROOT)
    # Apply the exclusions shared with the discordance cohort.
    t = table[
        (~table["Source"].isin(C.EXCLUDED_SOURCES))
        & (~table["Significance"].isin(C.EXCLUDED_SIGNIFICANCE))
    ].copy()
    # The labelled cohort has 905 variants.
    assert len(t) == 905, len(t)
    # Attach each tool's score by variant name.
    t["am_score"] = t["Variant"].map(am)
    t["esm_score"] = t["Variant"].map(esm)
    # Every variant must have both scores.
    assert not t[["am_score", "esm_score"]].isna().any().any(), "missing"
    # No score may sit exactly on the AlphaMissense cutoff.
    assert not (t["am_score"] == C.AM_CUTOFF).any()
    # Pathogenic calls: AlphaMissense at or above, ESM1b at or below.
    t["am_call"] = (t["am_score"] >= C.AM_CUTOFF).astype(int)
    t["esm_call"] = (t["esm_score"] <= C.ESM_CUTOFF).astype(int)
    # Remember the row count to detect a lossy merge.
    n = len(t)
    # Attach the domain indicators by residue position.
    t = t.merge(flags[["Position", *C.FLAG_COLUMNS]], on="Position",
                how="left")
    # The merge must keep every row and leave no flag missing.
    assert len(t) == n
    assert not t[list(C.FLAG_COLUMNS)].isna().any().any()
    # Renumber rows 0..n-1 so positions line up with the feature matrix.
    t = t.reset_index(drop=True)
    # Features: the supplied descriptors followed by the domain flags.
    names = list(descriptors) + list(C.FLAG_COLUMNS)
    # No feature may carry either tool's score or class.
    bad = [
        c for c in names
        if any(k in c.lower()
               for k in ("alphamissense", "am_score", "am_class", "esm"))
    ]
    assert not bad, bad
    # Return the variant table and the numeric feature matrix.
    return t, t[names].astype(float)


def add_mtr3d(positions: pd.Series, X: pd.DataFrame) -> pd.DataFrame:
    """Return ``X`` with the MTR3D-AF2 score of each residue."""
    # Read the per-residue score table indexed by position.
    scores = pd.read_csv(MTR3D_FILE).set_index("Position")[MTR3D]
    # Every residue must have a score.
    assert not scores.isna().any()
    # Copy so that the caller's matrix is not modified.
    out = X.copy()
    # Look up each variant's residue and store it as a float column.
    out[MTR3D] = scores.reindex(positions.to_numpy()).to_numpy().astype(float)
    # Exactly one column was added and it did not exist before.
    assert out.shape[1] == X.shape[1] + 1 and MTR3D not in X.columns
    # Return the extended matrix.
    return out


def fit(prefix: str, X, y, positions, save_all: bool) -> None:
    """Run the nested cross-validation; write ``results/<prefix>_*``.

    With ``save_all`` False only the per-fold table is written. With
    True the summary, selection counts, SHAP means and per-variant SHAP
    values are written as well.
    """
    # Nested CV: position-grouped outer folds, 1-SE rule on inner folds.
    out = run_nested(X, y, positions, seed=SEED, tol=TOL,
                     max_iter=MAX_ITER, memory=Memory(OUT / "cache",
                                                      verbose=0),
                     n_jobs=N_JOBS)
    # Per-fold metrics are always saved.
    folds = out["folds"]
    folds.to_csv(OUT / f"{prefix}_folds.csv")
    # Ablation arms stop here after printing the mean fold AUC.
    if not save_all:
        print(prefix, "mean fold AUC", round(float(folds.auc.mean()), 3),
              flush=True)
        return
    # Pooled and threshold metrics over all out-of-fold scores.
    pooled = E.pooled_metrics(y, out["oof_scores"])
    thr = E.threshold_metrics(y, out["oof_scores"])
    # One-row summary of the whole run.
    summ = {
        "n": len(y), "n_positive": int(y.sum()),
        "prevalence": float(y.mean()), "mean_fold_auc": folds.auc.mean(),
        "sd_fold_auc": folds.auc.std(ddof=1), "mean_fold_ap": folds.ap.mean(),
        **pooled, **thr,
        "min_test_positives": int(folds.n_test_positive.min()),
        "n_features": X.shape[1],
    }
    pd.Series(summ).to_csv(OUT / f"{prefix}_summary.csv", header=["value"])
    # How often each feature survived filtering and was selected.
    E.selection_table(out, X.columns).to_csv(OUT / f"{prefix}_selection.csv")
    # Mean absolute SHAP value of each feature across folds.
    (E.shap_by_fold(out, X, X.columns).mean(axis=1)
     .sort_values(ascending=False).to_frame("mean_abs_shap")
     .to_csv(OUT / f"{prefix}_shap.csv"))
    # Per-variant SHAP values from the fold model that held each one
    # out.
    rows = []
    for fold, (guard, train, test) in enumerate(
            zip(out["estimators"], out["train_indices"],
                out["test_indices"])):
        # Folds without a fitted model have nothing to explain.
        if guard.not_evaluable_:
            continue
        # Preprocessing steps and the fitted classifier of this fold.
        best = guard.estimator_.best_estimator_
        prep, clf = best[:-1], best.named_steps["clf"]
        # Background sample of training rows for the linear explainer.
        bg = shap.sample(prep.transform(X.iloc[train]), 100,
                         random_state=SEED).to_numpy()
        # Held-out rows after the same preprocessing.
        held = prep.transform(X.iloc[test])
        # Exact SHAP values for the linear model on the held-out rows.
        vals = shap.LinearExplainer(
            (clf.coef_.ravel(), float(clf.intercept_[0])), bg
        ).shap_values(held.to_numpy())
        # Keep the values with their variant index and fold number.
        rows.append(pd.DataFrame(vals, index=X.index[test],
                                 columns=held.columns).assign(fold=fold))
    # Write all folds' per-variant values together.
    pd.concat(rows).to_csv(OUT / f"{prefix}_shap_per_variant.csv")
    # Print the headline numbers of the run.
    print(prefix, {k: round(float(v), 3) for k, v in summ.items()
                   if k in ("mean_fold_auc", "sd_fold_auc", "mean_fold_ap",
                            "mcc")}, flush=True)
