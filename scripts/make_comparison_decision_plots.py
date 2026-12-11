"""One SHAP decision plot per example variant, both models.

Reads the explanations cached by
scripts/explain_concordant_discordant.py (results/v2_explain_cache.npz);
nothing is refitted. Uses shap.multioutput_decision_plot (shap 0.52.0):
as its docstring states, the plotted base value is the mean of the two
models' base values and each model's SHAP values are shifted to it, so
every line ends at its own model's predicted probability (asserted
below). The concordant model is the dash-dot line. Features are shown in
the function's own importance order, seven per plot, on a probability
axis (link "logit"). Lines keep SHAP's colouring by model output. The
two outputs are probabilities of different outcomes: concordant = both
tools call pathogenic (against neither); discordant = AlphaMissense only
(against ESM1b only). A variant outside a model's own cohort is
explained by the average of that model's five fold models. Selection
(pathogenic-labelled variants, fixed rule): each type is taken where
most of its variants lie, AlphaMissense-only in ECD1 (35 of 40),
ESM1b-only outside ECD1 (163 of 197) and both-call outside ECD1 (408 of
499). Within that location: the AlphaMissense-only variant with the
highest discordant-model probability, the ESM1b-only variant with the
lowest, and the both-call variant at the median concordant-model
probability. The first two are the clearest cases of their type, not
typical ones. Inside ECD1 the discordant model predicts
AlphaMissense-only for every ESM1b-only variant, so an ECD1 example of
that type would be one the model gets wrong. Writes
results/figures/figV2_compare_<variant>.png and
results/v2_comparison_choices.csv.
Usage: python3 -I
scripts/make_comparison_decision_plots.py
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# sys gives the import path.
import sys

# Path handles file locations independently of the operating system.
from pathlib import Path

# matplotlib draws the figures; the Agg backend needs no display.
import matplotlib

# Select the backend before pyplot is imported.
matplotlib.use("Agg")
# pyplot is imported after the backend is chosen, hence the noqa marker.
import matplotlib.pyplot as plt  # noqa: E402

# numpy holds the cached explanation arrays.
import numpy as np  # noqa: E402

# pandas holds the variant table and the choices table.
import pandas as pd  # noqa: E402

# shap draws the decision plots.
import shap  # noqa: E402

# Repository root, one level above scripts/.
ROOT = Path(__file__).resolve().parents[1]

# Make the package importable without installing it.
sys.path.insert(0, str(ROOT / "src"))

# Shared pipeline steps (imported after the path edit, hence noqa).
from abca4_discordance import pipeline as P  # noqa: E402

# Result tables are read from OUT and figures written to FIG.
OUT = ROOT / "results"
FIG = ROOT / "results" / "figures"
# Number of features shown on each plot.
SHOWN = 7


def sigmoid(v):
    """Return the logistic function of ``v``."""
    # Map log-odds to a probability.
    return 1 / (1 + np.exp(-v))


def choose_examples(t, z):
    """Return the table rows of the three example variants."""
    # Probabilities of the two models for every variant.
    p_conc, p_disc = z["prob_conc"], z["prob_disc"]
    # Masks: labelled pathogenic, inside ECD1, and each call pattern.
    path = (t.Significance == "Pathogenic").to_numpy()
    in_ecd1 = (t.ECD1 == 1).to_numpy()
    am_only = ((t.am_call == 1) & (t.esm_call == 0)).to_numpy()
    esm_only = ((t.am_call == 0) & (t.esm_call == 1)).to_numpy()
    both = ((t.am_call == 1) & (t.esm_call == 1)).to_numpy()

    def pick(mask, ecd1, order):
        """Return the candidate pool and its preference order."""
        # Pathogenic-labelled variants of the type, in or outside ECD1.
        pool = np.flatnonzero(path & (in_ecd1 if ecd1 else ~in_ecd1) & mask)
        # Sort the pool by the given rule.
        return pool, pool[order(pool)]

    # AlphaMissense-only in ECD1: highest discordant-model probability.
    pool_a, ia = pick(am_only, True,
                      lambda p: np.argsort(-p_disc[p], kind="stable"))
    # ESM1b-only outside ECD1: lowest discordant-model probability.
    pool_e, ie = pick(esm_only, False,
                      lambda p: np.argsort(p_disc[p], kind="stable"))
    # Both-call outside ECD1: closest to the median concordant
    # probability.
    pool_b, ib = pick(both, False, lambda p: np.argsort(
        np.abs(p_conc[p] - np.median(p_conc[p])), kind="stable"))
    rows = []
    for label, pool, order in (
            ("AlphaMissense only", pool_a, ia),
            ("ESM1b only", pool_e, ie),
            ("both tools call pathogenic", pool_b, ib)):
        # Show the best few candidates for the record.
        print(f"{label}: pool {len(pool)}; top candidates (variant, "
              "concordant p, discordant p):",
              [(t.Variant[i], round(float(p_conc[i]), 2),
                round(float(p_disc[i]), 2)) for i in order[:4]])
        # The first candidate in preference order is the example.
        i = int(order[0])
        rows.append({
            "index": i, "variant": t.Variant[i],
            "position": int(t.Position[i]), "group": label,
            "label": t.Significance[i], "ECD1": int(t.ECD1[i]),
            "in_concordant_cohort": bool(z["in_cohort_conc"][i]),
            "in_discordant_cohort": bool(z["in_cohort_disc"][i]),
            "p_concordant_model": round(float(p_conc[i]), 3),
            "p_discordant_model": round(float(p_disc[i]), 3),
        })
    # Return the three chosen rows.
    return rows


def draw(r, z, X) -> None:
    """Draw the two-model decision plot of one example variant."""
    # Row of the example variant.
    i = r["index"]
    # SHAP values, base values and probabilities of both models.
    sv = [z["shap_conc"][i:i + 1].copy(), z["shap_disc"][i:i + 1].copy()]
    base = [float(z["base_conc"][i]), float(z["base_disc"][i])]
    prob = [float(z["prob_conc"][i]), float(z["prob_disc"][i])]
    # Each model's explanation must reproduce its own probability.
    assert all(abs(sigmoid(base[j] + sv[j].sum()) - prob[j]) < 1e-9
               for j in range(2))
    # Feature labels with the variant's own values.
    names = [f"{c} = {X.iloc[i][c]:.3g}" for c in X.columns]
    plt.figure(figsize=(3.6, 3.0))
    # Decision plot of both models; SHAP shifts both to a common base.
    res = shap.multioutput_decision_plot(
        base, sv, 0, feature_names=names,
        feature_display_range=slice(-1, -SHOWN - 1, -1), link="logit",
        highlight=[0],
        legend_labels=[f"Concordant model ({prob[0]:.2f})",
                       f"Discordant model ({prob[1]:.2f})"],
        legend_location="lower right", auto_size_plot=False, show=False,
        return_objects=True)
    # The common base is the mean of the two bases.
    assert abs(res.base_value - np.mean(base)) < 1e-12
    # Both lines still end at their own model's probability.
    assert np.allclose(
        [sigmoid(res.base_value + res.shap_values[j].sum())
         for j in range(2)], prob, atol=1e-9)
    # Move the legend below the axes.
    ax = plt.gca()
    leg = ax.get_legend()
    leg.set_loc("upper center")
    leg.set_bbox_to_anchor((0.5, -0.30), transform=ax.transAxes)
    # Save and close to free memory.
    plt.savefig(FIG / f"figV2_compare_{r['variant']}.png", dpi=300,
                bbox_inches="tight")
    plt.close()
    print("drawn", r["variant"], prob)


def main() -> None:
    """Choose the example variants and draw their plots."""
    # The 905 variants with the 140 features.
    t, X0 = P.build_all_variants()
    X = P.add_mtr3d(t.Position, X0)
    # Explanations cached by explain_concordant_discordant.py.
    z = np.load(OUT / "v2_explain_cache.npz")
    # Choose and record the example variants.
    rows = choose_examples(t, z)
    pd.DataFrame(rows).to_csv(OUT / "v2_comparison_choices.csv", index=False)
    # Draw one plot per example.
    for r in rows:
        draw(r, z, X)


# Run only when executed as a script.
if __name__ == "__main__":
    # Draw the plots.
    main()
