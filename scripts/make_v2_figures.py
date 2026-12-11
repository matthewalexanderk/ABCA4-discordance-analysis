"""Figures for the concordant and discordant models.

Ablation: leave one family out (five families, listed in
data/derived/feature_families_P78363.csv). Each arm is the whole
pipeline refitted on the same five outer folds. Bars show the mean
change in fold ROC-AUC and dots show the folds. The figure is
descriptive: with five folds and about eight positives per discordant
test fold, a change inside the fold spread is not evidence of an effect.
The SHAP beeswarm jitter is drawn from a seeded generator so that the
figure is reproducible. Writes results/figures/figV2_*.png.
Usage:
python3 -I scripts/make_v2_figures.py [conc] [disc]
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# sys gives the command line and the import path.
import sys

# Path handles file locations independently of the operating system.
from pathlib import Path

# matplotlib draws the figures; the Agg backend needs no display.
import matplotlib

# Select the backend before pyplot is imported.
matplotlib.use("Agg")
# pyplot is imported after the backend is chosen, hence the noqa marker.
import matplotlib.pyplot as plt  # noqa: E402

# numpy holds arrays and the seeded random generator.
import numpy as np  # noqa: E402

# pandas reads the result tables.
import pandas as pd  # noqa: E402

# shap draws the beeswarm plot.
import shap  # noqa: E402

# Repository root, one level above scripts/.
ROOT = Path(__file__).resolve().parents[1]

# Make the package importable without installing it.
sys.path.insert(0, str(ROOT / "src"))

# Package modules (imported after the path edit, hence the noqa
# markers).
from abca4_discordance import cohort as C  # noqa: E402
from abca4_discordance import pipeline as P  # noqa: E402

# Result tables are read from here and figures written to FIG.
T = ROOT / "results"
FIG = ROOT / "results" / "figures"
# Seed of the beeswarm jitter.
SEED = 42
# Colour and title of each model.
COL = {"conc": "#7B5EA7", "disc": "#1F4E79"}
NAME = {"conc": "Concordant model", "disc": "Discordant model"}
# Output-file prefix of each model.
FILE = {"conc": "concordant", "disc": "discordant"}
# Ablation arms: file tag and axis label of each feature family.
GROUPS = (
    ("domain", "Domain (7)"),
    ("conservation", "Conservation (7)"),
    ("population", "Population\nconstraint (2)"),
    ("structurebased", "Structure-based (113)"),
    ("substitution", "Substitution and\nsequence properties (11)"),
)
# Plain style: small font, no top or right frame, 300 dpi output.
plt.rcParams.update({
    "font.size": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "savefig.dpi": 300,
})


def folds(m: str, arm: str = "") -> pd.DataFrame:
    """Return the per-fold table of model ``m`` or one arm."""
    # File names follow v2_<model><arm>_folds.csv.
    return pd.read_csv(T / f"v2_{FILE[m]}{arm}_folds.csv")


def summ(m: str) -> pd.Series:
    """Return the one-column summary of model ``m``."""
    # The summary has the metric names as the index.
    return pd.read_csv(T / f"v2_{FILE[m]}_summary.csv", index_col=0)["value"]


def performance(m: str, name: str, w: float = 5.2) -> None:
    """Plot held-out AUC and average precision for each outer fold."""
    # Per-fold metrics and the summary of the model.
    f, s = folds(m), summ(m)
    # Fold numbers 1 to 5 on the x axis.
    x = np.arange(1, 6)
    assert len(f) == 5
    fig, ax = plt.subplots(figsize=(w, 2.9))
    # ROC-AUC as a solid line with circles.
    ax.plot(x, f.auc, "o-", color=COL[m], label="ROC-AUC")
    # Average precision as a dashed line with squares.
    ax.plot(x, f.ap, "s--", color=COL[m], alpha=.6,
            label="Average precision")
    # Prevalence is the average precision of a random scorer.
    ax.axhline(s.prevalence, color="#7f7f7f", ls=":", lw=1)
    ax.text(5.1, s.prevalence, "prevalence", fontsize=7, color="#7f7f7f",
            va="center")
    # Title, ticks and labels.
    ax.set_title(NAME[m], fontsize=10, color=COL[m], fontweight="bold")
    ax.set_xticks(x)
    ax.set_xlabel("Outer fold")
    ax.set_xlim(.8, 6)
    # Start the y axis at 0 when prevalence is low, otherwise at 0.5.
    lo = 0.0 if s.prevalence < 0.3 else 0.5
    ax.set_ylim(lo, 1.02)
    ax.legend(frameon=False, fontsize=7, loc="lower left")
    ax.set_ylabel("Held-out fold performance")
    # Save and close to free memory.
    fig.tight_layout()
    fig.savefig(FIG / name, bbox_inches="tight")
    plt.close(fig)


def features(m: str, name: str, w: float = 6.8, n: int = 8) -> None:
    """Bar chart of the ``n`` features with the largest mean |SHAP|."""
    # One horizontal bar chart.
    fig, ax = plt.subplots(figsize=(w, 3.2))
    # Top features by mean absolute SHAP value, smallest first for barh.
    sh = pd.read_csv(T / f"v2_{FILE[m]}_shap.csv",
                     index_col=0)["mean_abs_shap"].head(n)[::-1]
    # Number of outer folds in which each feature was selected.
    sel = pd.read_csv(T / f"v2_{FILE[m]}_selection.csv",
                      index_col=0)["folds_selected"]
    # Label each bar with the feature name and its selection count.
    ax.barh([f"{c} ({int(sel.get(c, 0))}/5)" for c in sh.index], sh.values,
            color=COL[m])
    ax.set_title(NAME[m], fontsize=10, color=COL[m], fontweight="bold")
    ax.set_xlabel("Mean absolute SHAP value")
    ax.tick_params(axis="y", labelsize=8)
    # Save and close to free memory.
    fig.tight_layout()
    fig.savefig(FIG / name, bbox_inches="tight")
    plt.close(fig)


def ablation(m: str, name: str, w: float = 5.6) -> None:
    """Plot the change in fold AUC when each family is removed."""
    # Fold table of the full model.
    full = folds(m)
    fig, ax = plt.subplots(figsize=(w, 3.0))
    for y, (g, lab) in enumerate(GROUPS):
        # Fold table of the arm without family ``g``.
        arm = folds(m, f"_without_{g}")
        # The arm must use the same folds as the full model.
        assert len(arm) == 5
        assert (arm.n_test_positive.to_numpy()
                == full.n_test_positive.to_numpy()).all(), (m, g)
        # Change in fold AUC when the family is removed.
        d = arm.auc - full.auc
        # Bar for the mean change; grey when the mean is not negative.
        ax.barh(y, d.mean(), color=COL[m] if d.mean() < 0 else "#b8c4c9",
                height=.55)
        # One dot per fold.
        ax.scatter(d, np.full(len(d), y), color="black", s=14, zorder=3)
        # Mean change written at the right-hand edge.
        ax.text(0.98, y, f"{d.mean():+.3f}",
                transform=ax.get_yaxis_transform(), ha="right",
                va="center", fontsize=8)
    # Zero line, family labels and room for the printed means.
    ax.axvline(0, color="black", lw=.8, ls="--")
    ax.set_yticks(range(len(GROUPS)), [lab for _, lab in GROUPS])
    ax.invert_yaxis()
    lo, hi = ax.get_xlim()
    ax.set_xlim(lo * 1.05, hi + (hi - lo) * 0.45)
    ax.set_title(NAME[m], fontsize=10, color=COL[m], fontweight="bold")
    ax.set_xlabel("Change in fold ROC-AUC when the family is removed")
    # Save and close to free memory.
    fig.tight_layout()
    fig.savefig(FIG / name, bbox_inches="tight")
    plt.close(fig)


def beeswarm(name: str, n: int = 10) -> None:
    """SHAP beeswarm of the discordant model with seeded jitter."""
    # Rebuild the discordant cohort and its 140 features.
    table, am, esm, flags, desc = C.read_inputs(ROOT)
    co = C.build_cohort(table, am, esm, flags, desc)
    X = P.add_mtr3d(co.frame["Position"], co.features)
    # Per-variant SHAP values from the fold model that held each one
    # out.
    v = pd.read_csv(T / "v2_discordant_shap_per_variant.csv", index_col=0)
    v.pop("fold")
    # Align columns and rows with the feature matrix; absent means zero.
    v = v.reindex(columns=X.columns).fillna(0.0).reindex(X.index)
    # Number of folds in which each feature was selected.
    sel = pd.read_csv(T / "v2_discordant_selection.csv",
                      index_col=0)["folds_selected"]
    # The ``n`` features with the largest mean absolute SHAP value.
    top = v.abs().mean().sort_values(ascending=False).index[:n]
    plt.figure(figsize=(7.2, 3.8))
    # Draw the beeswarm; the seeded generator fixes the vertical jitter.
    shap.summary_plot(
        v[top].to_numpy(), features=X[top],
        feature_names=[f"{c} ({int(sel.get(c, 0))}/5)" for c in top],
        max_display=n, show=False, plot_size=None, sort=False,
        rng=np.random.default_rng(SEED))
    plt.gca().set_xlabel(
        "SHAP value (log-odds); positive = towards AlphaMissense-only")
    # Save and close to free memory.
    plt.savefig(FIG / name, bbox_inches="tight", dpi=300)
    plt.close()


def main() -> None:
    """Draw the figures of the requested models."""
    # Models to draw: the command-line choices or both.
    which = sys.argv[1:] or ["conc", "disc"]
    for m in which:
        # Performance, feature and ablation figures of each model.
        performance(m, f"figV2_perf_{m}.png")
        features(m, f"figV2_features_{m}.png")
        ablation(m, f"figV2_ablation_{m}.png")
    # The beeswarm exists only for the discordant model.
    if "disc" in which:
        beeswarm("figV2_beeswarm_disc.png")
    print("done", which)


# Run only when executed as a script.
if __name__ == "__main__":
    # Draw the figures.
    main()
