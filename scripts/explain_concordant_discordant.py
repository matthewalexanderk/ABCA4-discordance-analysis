"""SHAP explanations of all 905 labelled variants through both models.

Each model is refitted with the same nested procedure as
scripts/run_concordance_models.py (same folds, seed 42), so its fold
models are identical to those behind the v2_* tables. For a variant
inside the model's own cohort the explanation comes from the fold model
that held it out. For a variant outside the cohort (a concordant variant
through the discordant model, or the reverse) no fold model has seen it,
so the five fold models' log-odds baselines and SHAP values are
averaged. Explanations are linear SHAP values on the preprocessed
features (training rows as background, 100 sampled), reported in
log-odds and aligned to the 140 input features; a feature that a fold's
filters removed counts as 0. Writes results/v2_explain_cache.npz (arrays
shap_<m>, base_<m>, prob_<m> and in_cohort_<m> for m in conc, disc).
Usage: python3 -I scripts/explain_concordant_discordant.py
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# sys gives the import path.
import sys

# Path handles file locations independently of the operating system.
from pathlib import Path

# numpy holds the explanation arrays.
import numpy as np

# pandas aligns explanations to the feature columns.
import pandas as pd

# shap computes the linear explanations.
import shap

# joblib.Memory caches fitted transformers between runs.
from joblib import Memory

# Repository root, one level above scripts/.
ROOT = Path(__file__).resolve().parents[1]

# Make the package importable without installing it.
sys.path.insert(0, str(ROOT / "src"))

# Package modules (imported after the path edit, hence the noqa
# markers).
from abca4_discordance import cohort as C  # noqa: E402
from abca4_discordance import pipeline as P  # noqa: E402
from abca4_discordance.nested import run_nested  # noqa: E402

# Result tables are written here.
OUT = ROOT / "results"


def sigmoid(z):
    """Return the logistic function of ``z``."""
    # Map log-odds to a probability.
    return 1 / (1 + np.exp(-z))


def job_rows(t):
    """Return {model: (row indices, outcome)} for the two cohorts."""
    # Concordant cohort: the tools agree; outcome 1 = both call
    # pathogenic.
    keep = (t.am_call == t.esm_call).to_numpy()
    conc_rows = np.flatnonzero(keep)
    assert len(conc_rows) == 668
    # Discordant cohort from the package, mapped back to rows of ``t``.
    table, am, esm, flags, desc = C.read_inputs(ROOT)
    co = C.build_cohort(table, am, esm, flags, desc)
    assert len(co.frame) == 237
    pos_of = {v: i for i, v in enumerate(t.Variant)}
    disc_rows = np.array([pos_of[v] for v in co.frame["Variant"]])
    # Outcome of each cohort.
    return {
        "conc": (conc_rows, t.am_call.to_numpy()[conc_rows]),
        "disc": (disc_rows, co.frame["direction"].to_numpy()),
    }


def explain_model(m, rows, y, t, XALL):
    """Return the explanation arrays of model ``m`` for all variants."""
    # Features of the model's own cohort, columns as in XALL.
    Xc = XALL.iloc[rows]
    assert (Xc.columns == XALL.columns).all()
    # Refit the nested cross-validation on the cohort.
    res = run_nested(Xc, y, t.Position.to_numpy()[rows], seed=P.SEED,
                     tol=P.TOL, max_iter=P.MAX_ITER,
                     memory=Memory(OUT / "cache", verbose=0),
                     n_jobs=P.N_JOBS)
    n, p = len(XALL), XALL.shape[1]
    # Held-out explanations for variants inside the cohort.
    shap_in = np.zeros((n, p))
    base_in = np.zeros(n)
    is_in = np.zeros(n, bool)
    # Sums over the fold models, for variants outside the cohort.
    shap_out_acc, base_out_acc, k_out = np.zeros((n, p)), np.zeros(n), 0
    for guard, train, test in zip(res["estimators"], res["train_indices"],
                                  res["test_indices"]):
        # Every fold needs a fitted model for complete explanations.
        if guard.not_evaluable_:
            raise RuntimeError(f"{m}: a fold was not evaluable; "
                               "explanations would be incomplete")
        # Preprocessing steps and fitted classifier of this fold.
        best = guard.estimator_.best_estimator_
        prep, clf = best[:-1], best.named_steps["clf"]
        # Background sample of training rows for the linear explainer.
        bg = shap.sample(prep.transform(Xc.iloc[train]), 100,
                         random_state=P.SEED).to_numpy()
        ex = shap.LinearExplainer(
            (clf.coef_.ravel(), float(clf.intercept_[0])), bg)

        def explain(frame):
            """SHAP values of ``frame`` aligned to all 140 features."""
            # Apply the fold's preprocessing to the rows.
            h = prep.transform(frame)
            # Exact linear SHAP values on the preprocessed features.
            v = pd.DataFrame(ex.shap_values(h.to_numpy()),
                             index=frame.index, columns=h.columns)
            # Features removed by the filters count as zero.
            return v.reindex(columns=XALL.columns).fillna(0.0).to_numpy()

        # Held-out variants of this fold (inside the cohort).
        gi = rows[test]
        shap_in[gi] = explain(XALL.iloc[gi])
        base_in[gi] = float(ex.expected_value)
        is_in[gi] = True
        # Every variant, for the average used outside the cohort.
        shap_out_acc += explain(XALL)
        base_out_acc += float(ex.expected_value)
        k_out += 1
    # Inside the cohort use the held-out fold; outside use the average.
    shap_all = np.where(is_in[:, None], shap_in, shap_out_acc / k_out)
    base_all = np.where(is_in, base_in, base_out_acc / k_out)
    # Probability implied by the explanation.
    prob = sigmoid(base_all + shap_all.sum(axis=1))
    # It must match the out-of-fold score of the cohort variants.
    err = np.abs(prob[rows] - res["oof_scores"]).max()
    assert err < 5e-3, (m, err)
    print(m, "explained", n, "variants;", int(is_in.sum()),
          "inside the cohort; max |prob - oof| =", float(err), flush=True)
    # Arrays stored under model-specific names.
    return {f"shap_{m}": shap_all, f"base_{m}": base_all,
            f"prob_{m}": prob, f"in_cohort_{m}": is_in}


def main() -> None:
    """Explain all variants through both models and save the arrays."""
    # The 905 labelled variants and their 139 features.
    t, X0 = P.build_all_variants()
    # Add MTR3D-AF2 to get the 140 features.
    XALL = P.add_mtr3d(t.Position, X0)
    assert XALL.shape == (905, 140)
    out_arrays = {}
    for m, (rows, y) in job_rows(t).items():
        # Merge each model's arrays into one dictionary.
        out_arrays |= explain_model(m, rows, y, t, XALL)
    # Save all arrays in one compressed-free archive.
    np.savez(OUT / "v2_explain_cache.npz", **out_arrays)
    print("saved", OUT / "v2_explain_cache.npz")


# Run only when executed as a script.
if __name__ == "__main__":
    # Compute and save the explanations.
    main()
