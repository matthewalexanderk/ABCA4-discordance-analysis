"""Figures for the deck, drawn from the saved report tables of the joint subset and model search.

The look is the deck's: Arial, teal for AlphaMissense, amber for ESM1b, grey dotted reference lines. Nothing here reads the
outcome or the labels. The curves come from the stored curve points; the SHAP plot uses the saved SHAP values with the
features' own values for the colour (the variants' identifiers and positions are read, not their outcome).
"""
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

TEAL, AMBER, GREY, BLUE, DARK = "#0097A7", "#FFAB40", "#78909C", "#4285F4", "#212121"
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.edgecolor": "#595959",
                     "axes.labelcolor": DARK, "xtick.color": DARK, "ytick.color": DARK,
                     "axes.spines.top": False, "axes.spines.right": False})
DPI = 250


def tool_curves_figure(curves, prevalence, path, size=(5.8, 2.75)):
    """ROC and precision-recall curves of the raw tool scores (ESM1b negated)."""
    am, es = curves["AlphaMissense"], curves["ESM1b"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=size)
    a1.plot([0, 1], [0, 1], linestyle=":", color=GREY, linewidth=1)
    a1.plot(am["fpr"], am["tpr"], color=TEAL, linewidth=1.7, label=f"AlphaMissense  {am['ROC-AUC']:.3f}")
    a1.plot(es["fpr"], es["tpr"], color=AMBER, linewidth=1.7, label=f"ESM1b, negated  {es['ROC-AUC']:.3f}")
    a1.set_xlabel("false-positive rate"); a1.set_ylabel("sensitivity")
    a1.set_title("ROC curve (ROC-AUC)", fontsize=10, loc="left")
    a1.legend(fontsize=8, frameon=False, loc="lower right")
    a2.axhline(prevalence, linestyle=":", color=GREY, linewidth=1)
    a2.text(0.02, prevalence + 0.015, f"prevalence {prevalence:.3f}", color=GREY, fontsize=8, va="bottom")
    a2.plot(am["recall"], am["precision"], color=TEAL, linewidth=1.7, label=f"AlphaMissense  {am['AP']:.3f}")
    a2.plot(es["recall"], es["precision"], color=AMBER, linewidth=1.7, label=f"ESM1b, negated  {es['AP']:.3f}")
    a2.set_xlabel("recall"); a2.set_ylabel("precision")
    a2.set_title("Precision-recall curve (AP)", fontsize=10, loc="left")
    a2.legend(fontsize=8, frameon=False, loc="upper right")
    for ax in (a1, a2):
        ax.set_xlim(0, 1); ax.set_ylim(0, 1.02)
    fig.tight_layout(w_pad=1.6)
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    return path


def fold_auc_figure(fold_auc, path, size=(5.8, 1.85)):
    """Held-out ROC-AUC in each outer fold."""
    folds = np.arange(1, len(fold_auc) + 1)
    fig, ax = plt.subplots(figsize=size)
    ax.axhline(0.5, color=GREY, linestyle="--", linewidth=1)
    ax.text(0.72, 0.512, "random ordering", color=GREY, fontsize=8.5, ha="left", va="bottom")
    ax.plot(folds, fold_auc, marker="o", color=TEAL, linewidth=1.8, markersize=6)
    for x, value in zip(folds, fold_auc):
        ax.annotate(f"{value:.2f}", (x, value), textcoords="offset points", xytext=(0, 7), ha="center",
                    fontsize=8.5, color=DARK)
    ax.set_xticks(folds)
    ax.set_xlabel("outer fold"); ax.set_ylabel("held-out ROC-AUC")
    ax.set_xlim(0.7, 5.3); ax.set_ylim(0.4, 1.12)
    ax.set_title("ROC-AUC in each held-out fold", fontsize=10.5, loc="left")
    fig.tight_layout()
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    return path


def family_ablation_figure(fam, path, size=(5.9, 3.3)):
    """Change in held-out ROC-AUC (reduced minus complete) when a whole family is removed: a bar for the mean, a dot for
    each of the five folds."""
    fam = fam.sort_values("mean delta", ascending=True).reset_index(drop=True)
    labels = {"Amino-acid physicochemical properties": "Amino-acid properties",
              "Structural environment and stability": "Structure and stability",
              "Evolutionary sequence context": "Evolutionary context",
              "Human population constraint": "Population constraint",
              "Predicted disorder and binding": "Disorder and binding",
              "Empirical substitution effects": "Empirical substitution effects",
              "Domain membership": "Domain membership (ECD1)"}
    fig, ax = plt.subplots(figsize=size)
    n = len(fam)
    for i, r in fam.iterrows():
        y = n - 1 - i
        folds = np.array([r[f"fold {k} delta"] for k in range(1, 6)])
        costs = r["mean delta"] < 0
        ax.barh(y, r["mean delta"], height=0.55, color=BLUE if costs else GREY, alpha=0.9 if costs else 0.45)
        ax.scatter(folds, np.full(5, y), s=14, color=DARK, zorder=3)
        ax.text(0.285, y, f"{r['mean delta']:+.3f}".replace("-", "−"), va="center", ha="right", fontsize=9, color=DARK)
    ax.axvline(0, color=DARK, linewidth=0.8, linestyle="--")
    ax.set_yticks(range(n))
    ax.set_yticklabels([f"{labels[r['family']]} ({int(r['removed candidate columns'])})" for _, r in fam.iloc[::-1].iterrows()],
                       fontsize=9.5)
    ax.set_xlim(-0.30, 0.30)
    ax.set_xlabel("change in held-out ROC-AUC when the family is removed")
    ax.text(0.285, n - 0.35, "mean", ha="right", va="bottom", fontsize=8.5, color="#595959")
    fig.tight_layout()
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    return path


def shap_figure(rep, main_csv, path, size=(6.0, 3.4), max_shown=8):
    """Held-out SHAP beeswarm. SHAP values are the saved ones; colours are the features' own values. A value of zero means
    the fold model that explained the variant did not use the input. Raises if the saved rows do not line up with the
    features (ECD1's SHAP sign must follow ECD1 membership for every variant)."""
    warnings.filterwarnings("ignore", message="IProgress not found")
    import shap
    sv = pd.read_csv(rep / "held_out_SHAP.csv", index_col=0)
    interp = pd.read_csv(rep / "SHAP_interpretation.csv").set_index("feature")
    ident = pd.read_csv(rep / "out_of_fold_predictions.csv", usecols=["Variant", "Position"])
    assert len(ident) == len(sv) == 237
    feats = pd.read_csv(main_csv, usecols=lambda c: c in set(sv.columns) | {"Variant"}).set_index("Variant")
    X = feats.loc[ident["Variant"], [c for c in sv.columns if c != "ECD1_membership"]].reset_index(drop=True)
    ecd1 = pd.Series(((ident["Position"] >= 43) & (ident["Position"] <= 646)).astype(int).to_numpy(), name="ECD1_membership")
    X = pd.concat([X, ecd1], axis=1)[list(sv.columns)]
    assert not X.isna().any().any()
    expected = np.where(X["ECD1_membership"].to_numpy() == 1, 1, -1)
    assert (np.sign(sv["ECD1_membership"].to_numpy()) == expected).all(), "saved SHAP rows do not match the features"
    mean_abs = sv.abs().mean()
    assert abs(mean_abs["ECD1_membership"] - interp.loc["ECD1_membership", "mean abs SHAP all variants"]) < 1e-9
    shown = list(mean_abs.sort_values(ascending=False, kind="mergesort").index[:max_shown])
    names = [f"{f} ({int(interp.loc[f, 'nonzero folds'])}/5)" for f in shown]
    exp = shap.Explanation(values=sv[shown].to_numpy(), base_values=np.zeros(len(sv)), data=X[shown].to_numpy(),
                           feature_names=names)
    np.random.seed(42)
    plt.figure(figsize=size)
    shap.plots.beeswarm(exp, show=False, max_display=max_shown, plot_size=size)
    ax = plt.gca()
    ax.tick_params(axis="y", labelsize=10); ax.tick_params(axis="x", labelsize=9.5)
    ax.set_xlabel("SHAP value (log-odds); positive = towards AlphaMissense-only", fontsize=9.5)
    plt.gcf().axes[-1].yaxis.label.set_size(9)
    plt.tight_layout()
    plt.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close("all")
    return path, shown
