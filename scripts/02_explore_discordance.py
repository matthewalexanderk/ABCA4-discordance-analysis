"""Follow-up: threshold behaviour, positional/window effects, and feature readiness."""

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore")
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 50)

ROOT = Path(__file__).resolve().parent.parent
AM_T, ESM_T = 0.564, -7.5


def banner(t):
    print(f"\n{'=' * 78}\n{t}\n{'=' * 78}")


df = pd.read_csv(ROOT / "derived" / "merged_scored_variants.csv")
esm_all = pd.read_csv(ROOT / "ESM1b-P78363.csv").rename(
    columns={"variant": "key", "score": "esm1b", "pos": "position"})
# DeepMind's proteome-wide release, cut to ABCA4; the licence lines at the top start with '#'.
am_all = pd.read_csv(ROOT / "AlphaMissense_aa_substitutions_P78363.tsv", sep="\t", comment="#")
am_all = am_all.rename(columns={"am_pathogenicity": "am"})
am_all["position"] = am_all["protein_variant"].str[1:-1].astype(int)   # used for the region bins

# ---------------------------------------------------------------- full proteome-wide view
banner("PROTEOME-WIDE (all possible ABCA4 substitutions, not just annotated)")

print(f"ESM1b:          n={len(esm_all):,}   "
      f"pathogenic at <= {ESM_T}: {(esm_all['esm1b'] <= ESM_T).mean():.1%}")
print(f"AlphaMissense:  n={len(am_all):,}   "
      f"pathogenic at >= {AM_T}: {(am_all['am'] >= AM_T).mean():.1%}")
print("\nAlphaMissense published class distribution (full scan):")
print(am_all["am_class"].value_counts(dropna=False).to_string())

print("\nESM1b score quantiles (full scan):")
print(esm_all["esm1b"].describe(percentiles=[.05, .25, .5, .75, .95]).round(3).to_string())
print(f"\nDeepMind reports ~32% of all human missense as likely pathogenic.")
print(f"Brandes reports the -7.5 cut sits near the pathogenic/benign distribution crossing.")

# ---------------------------------------------------------------- window effects
banner("ESM1b SLIDING-WINDOW POSITION EFFECTS (ABCA4 = 2273 aa > 1022 context)")

# Tiling exactly as specified in Brandes et al. 2023, Nat Genet, "Handling long sequences":
# 1,022-aa windows generated from BOTH ends with exactly 511-aa overlap, until the windows
# from the two ends meet at the centre. This yields at most 3 windows per residue.
L, W, OV = 2273, 1022, 511
step = W - OV
centre = (L + 1) / 2

fw, s = [], 1
while True:
    w = (s, s + W - 1)
    fw.append(w)
    if w[0] <= centre <= w[1] or s + step + W - 1 > L:
        break
    s += step

bw, e = [], L
while True:
    w = (e - W + 1, e)
    bw.append(w)
    if w[0] <= centre <= w[1] or e - step - W + 1 < 1:
        break
    e -= step

wins = sorted(set(fw + bw))
central = [w for w in wins if w[0] <= centre <= w[1]]
if len(central) >= 2:
    overlap = min(w[1] for w in central) - max(w[0] for w in central) + 1
    if overlap < OV:  # paper adds an extra central window in this case
        mid = int(centre - W / 2)
        wins = sorted(set(wins + [(mid, mid + W - 1)]))
print(f"Windows ({len(wins)}): {wins}")

edges = sorted({b for w in wins for b in w})
print(f"Window boundaries: {edges}")

pos_mean = esm_all.groupby("position")["esm1b"].mean()
# coverage = how many windows contain each position
cov = pd.Series({p: sum(a <= p <= b for a, b in wins) for p in pos_mean.index})
print("\nMean ESM1b score by number of covering windows:")
summary = pd.DataFrame({"mean_esm1b": pos_mean, "n_windows": cov})
print(summary.groupby("n_windows")["mean_esm1b"].agg(["count", "mean", "std"]).round(3))

print("\nKruskal-Wallis across window-coverage strata:")
groups = [g["mean_esm1b"].values for _, g in summary.groupby("n_windows")]
h, p = stats.kruskal(*groups)
print(f"  H={h:.2f}  p={p:.3g}")

# ---------------------------------------------------------------- positional trend
banner("POSITIONAL TREND IN SCORES AND DISCORDANCE")

bins = np.arange(0, 2400, 200)
esm_all["bin"] = pd.cut(esm_all["position"], bins)
am_all["bin"] = pd.cut(am_all["position"], bins)
trend = pd.DataFrame({
    "mean_ESM1b": esm_all.groupby("bin", observed=True)["esm1b"].mean(),
    "%ESM path": esm_all.groupby("bin", observed=True)["esm1b"].apply(lambda s: (s <= ESM_T).mean() * 100),
    "mean_AM": am_all.groupby("bin", observed=True)["am"].mean(),
    "%AM path": am_all.groupby("bin", observed=True)["am"].apply(lambda s: (s >= AM_T).mean() * 100),
})
trend["gap (%ESM-%AM)"] = trend["%ESM path"] - trend["%AM path"]
print(trend.round(2))

# ---------------------------------------------------------------- threshold sensitivity
banner("THRESHOLD SENSITIVITY (annotated set, n=%d)" % len(df))

print("How does the AM-direction / ESM-direction balance move with the ESM1b cut?\n")
rows = []
for t in [-6.0, -6.5, -7.0, -7.5, -8.0, -8.5, -9.0, -10.0, -11.0]:
    ep = df["esm1b"] <= t
    ap = df["am"] >= AM_T
    rows.append({
        "ESM cut": t,
        "%ESM path": ep.mean() * 100,
        "AM-dir": int((ap & ~ep).sum()),
        "ESM-dir": int((~ap & ep).sum()),
        "discordant %": (ap != ep).mean() * 100,
        "ratio ESM:AM": (~ap & ep).sum() / max((ap & ~ep).sum(), 1),
    })
print(pd.DataFrame(rows).round(2).to_string(index=False))

print("\nSame, varying the AlphaMissense cut at fixed ESM1b = -7.5:\n")
rows = []
for t in [0.34, 0.45, 0.564, 0.65, 0.75, 0.85]:
    ep = df["esm1b"] <= ESM_T
    ap = df["am"] >= t
    rows.append({
        "AM cut": t,
        "%AM path": ap.mean() * 100,
        "AM-dir": int((ap & ~ep).sum()),
        "ESM-dir": int((~ap & ep).sum()),
        "discordant %": (ap != ep).mean() * 100,
    })
print(pd.DataFrame(rows).round(2).to_string(index=False))

# ---------------------------------------------------------------- full breakdown tables
banner("FULL BREAKDOWN TABLES (untruncated)")

for col in ["Source", "Significance", "region"]:
    tab = pd.crosstab(df[col], df["direction"])
    tab["total"] = tab.sum(axis=1)
    tab["disc %"] = (1 - tab["concordant"] / tab["total"]) * 100
    tab["AM-dir % of disc"] = tab["AM-direction"] / (tab["AM-direction"] + tab["ESM-direction"]) * 100
    print(f"\n--- by {col} ---")
    print(tab.sort_values("total", ascending=False).round(1).to_string())

# gnomAD vs non-gnomAD, explicitly
banner("gnomAD vs NON-gnomAD (Axis 2 prediction: gnomAD skews ESM-direction)")

df["is_gnomad"] = df["Source"] == "gnomAD"
tab = pd.crosstab(df["is_gnomad"], df["direction"])
tab["total"] = tab.sum(axis=1)
tab["disc %"] = (1 - tab["concordant"] / tab["total"]) * 100
tab["AM-dir % of disc"] = tab["AM-direction"] / (tab["AM-direction"] + tab["ESM-direction"]) * 100
print(tab.round(1).to_string())

d = df[df["direction"] != "concordant"]
ctab = pd.crosstab(d["is_gnomad"], d["direction"])
chi2, p, _, _ = stats.chi2_contingency(ctab)
odds, pf = stats.fisher_exact(ctab)
print(f"\nAmong discordant only: chi2={chi2:.2f} p={p:.3g} | Fisher OR={odds:.2f} p={pf:.3g}")
print(ctab.to_string())
# scipy orders the OR as odds(row0)/odds(row1); row0 is is_gnomad=False
print(f"\nOR is odds(AM-dir) in NON-gnomAD relative to gnomAD.")
print(f"  OR = {odds:.2f} > 1  =>  gnomAD variants skew towards the ESM-direction.")
for label, sub in [("non-gnomAD", d[~d["is_gnomad"]]), ("gnomAD", d[d["is_gnomad"]])]:
    share = (sub["direction"] == "AM-direction").mean() * 100
    print(f"  {label:<11} AM-direction share of discordant: {share:.1f}%")

# ---------------------------------------------------------------- feature readiness
banner("FEATURE READINESS")

meta = {"key", "Significance", "Source", "Annotation", "position", "esm1b", "am",
        "am_class", "region", "in_pocket", "am_path", "esm_path", "direction", "is_gnomad"}
feats = [c for c in df.columns if c not in meta]
X = df[feats].apply(pd.to_numeric, errors="coerce")

print(f"Candidate feature columns: {len(feats)}")
print(f"  non-numeric / coerced to NaN entirely: {X.columns[X.isna().all()].tolist()}")
nunique = X.nunique()
print(f"  zero-variance (constant): {nunique[nunique <= 1].index.tolist()}")
miss = X.isna().mean()
print(f"  columns with any missing: {(miss > 0).sum()}")
if (miss > 0).any():
    print(miss[miss > 0].sort_values(ascending=False).head(15).round(4).to_string())

X = X.loc[:, nunique > 1].dropna(axis=1, how="all")
print(f"\nUsable numeric features: {X.shape[1]}")

corr = X.corr(numeric_only=True).abs()
upper = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool))
pairs = upper.stack().sort_values(ascending=False)
print(f"\nFeature pairs with |r| > 0.95: {(pairs > 0.95).sum()}")
print(f"Feature pairs with |r| > 0.90: {(pairs > 0.90).sum()}")
print("\nTop 15 most correlated pairs:")
print(pairs.head(15).round(3).to_string())

# events per variable guidance
n_min = min((df["direction"] == "AM-direction").sum(), (df["direction"] == "ESM-direction").sum())
print(f"\nMinority class size (AM-direction): {n_min}")
print(f"Events-per-variable budget at 10 EPV: ~{n_min // 10} features")
print(f"Events-per-variable budget at 20 EPV: ~{n_min // 20} features")
