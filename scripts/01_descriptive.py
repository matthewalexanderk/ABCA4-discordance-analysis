"""Descriptive pass: merge ESM1b + AlphaMissense + annotated features, characterise discordance."""

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
pd.set_option("display.width", 200)

ROOT = Path(__file__).resolve().parent.parent
AM_THRESHOLD = 0.564
ESM_THRESHOLD = -7.5

# UniProt P78363 boundaries, priority-ordered (first match wins)
REGIONS = [
    ("NBD1", 929, 1160),
    ("NBD2", 1938, 2170),
    ("TMD1", 22, 42), ("TMD1", 647, 667), ("TMD1", 700, 720),
    ("TMD1", 731, 751), ("TMD1", 760, 780), ("TMD1", 836, 856),
    ("TMD2", 1377, 1397), ("TMD2", 1728, 1748), ("TMD2", 1760, 1780),
    ("TMD2", 1793, 1813), ("TMD2", 1832, 1852), ("TMD2", 1874, 1894),
    ("ECD1", 43, 646),
    ("ECD2", 1398, 1727),
    ("N-term cyto", 1, 21),
    ("Cyto linker", 857, 1376),
    ("RD2 / C-term cyto", 1895, 2273),
]

# N-Ret-PE binding pocket residues (Scortecci et al. 2021)
POCKET = {42, 336, 338, 339, 340, 345, 348, 587, 649, 650, 653,
          1397, 1674, 1677, 1812, 1815}


def assign_region(pos):
    for name, start, end in REGIONS:
        if start <= pos <= end:
            return name
    return "other"


def banner(title):
    print(f"\n{'=' * 78}\n{title}\n{'=' * 78}")


# ---------------------------------------------------------------- load
banner("LOADING")

esm = pd.read_csv(ROOT / "ESM1b-P78363.csv")
esm = esm.rename(columns={"variant": "key", "score": "esm1b", "pos": "position"})
print(f"ESM1b                 {len(esm):>7,} rows")

# DeepMind's proteome-wide release, cut to ABCA4; the licence lines at the top start with '#'.
am = pd.read_csv(ROOT / "AlphaMissense_aa_substitutions_P78363.tsv", sep="\t", comment="#")
am = am.rename(columns={"protein_variant": "key", "am_pathogenicity": "am"})
am["position"] = am["key"].str[1:-1].astype(int)      # "G1961E" -> 1961
am = am[["key", "position", "am", "am_class"]]
print(f"AlphaMissense         {len(am):>7,} rows")

feat = pd.read_csv(ROOT / "ABCA4_mutations_annotated_with_features.csv")
feat = feat.rename(columns={"Variant": "key", "Position": "position"})
print(f"Annotated features    {len(feat):>7,} rows, {feat.shape[1]} columns")

# ---------------------------------------------------------------- merge
banner("MERGE")

for name, df in [("ESM1b", esm), ("AlphaMissense", am), ("features", feat)]:
    dups = df["key"].duplicated().sum()
    print(f"{name:<16} duplicate keys: {dups}")

scores = esm[["key", "esm1b"]].merge(am[["key", "am", "am_class"]], on="key", how="outer")
print(f"\nESM1b ∪ AlphaMissense:        {len(scores):,}")
print(f"  both scored:               {scores[['esm1b', 'am']].notna().all(axis=1).sum():,}")
print(f"  ESM1b only:                {(scores['esm1b'].notna() & scores['am'].isna()).sum():,}")
print(f"  AlphaMissense only:        {(scores['am'].notna() & scores['esm1b'].isna()).sum():,}")

df = feat.merge(scores, on="key", how="left")
both = df[["esm1b", "am"]].notna().all(axis=1)
print(f"\nAnnotated variants:          {len(df):,}")
print(f"  with BOTH predictor scores:{both.sum():,}  ({both.mean():.1%})")
print(f"  missing ESM1b:             {df['esm1b'].isna().sum():,}")
print(f"  missing AlphaMissense:     {df['am'].isna().sum():,}")

df = df[both].copy()
df["region"] = df["position"].apply(assign_region)
df["in_pocket"] = df["position"].isin(POCKET)

# ---------------------------------------------------------------- classify
banner("BINARY CLASSIFICATION AT PUBLISHED THRESHOLDS")

df["am_path"] = df["am"] >= AM_THRESHOLD
df["esm_path"] = df["esm1b"] <= ESM_THRESHOLD

print(f"AlphaMissense pathogenic (>= {AM_THRESHOLD}):  {df['am_path'].sum():,} / {len(df):,}"
      f"  ({df['am_path'].mean():.1%})")
print(f"ESM1b pathogenic       (<= {ESM_THRESHOLD}):  {df['esm_path'].sum():,} / {len(df):,}"
      f"  ({df['esm_path'].mean():.1%})")

ct = pd.crosstab(df["am_path"], df["esm_path"], rownames=["AM path"], colnames=["ESM path"])
print("\nConcordance table:")
print(ct)

concordant = (df["am_path"] == df["esm_path"]).sum()
print(f"\nConcordant:  {concordant:,}  ({concordant / len(df):.1%})")
print(f"Discordant:  {len(df) - concordant:,}  ({1 - concordant / len(df):.1%})")

df["direction"] = np.where(
    df["am_path"] & ~df["esm_path"], "AM-direction",
    np.where(~df["am_path"] & df["esm_path"], "ESM-direction", "concordant"),
)
disc = df[df["direction"] != "concordant"].copy()

print(f"\n  AM-direction  (AM path / ESM benign): {(disc['direction'] == 'AM-direction').sum():,}")
print(f"  ESM-direction (ESM path / AM benign): {(disc['direction'] == 'ESM-direction').sum():,}")

# ---------------------------------------------------------------- ambiguous band
banner("ALPHAMISSENSE AMBIGUOUS BAND (0.34 - 0.564) AMONG DISCORDANT")

amb = disc["am"].between(0.34, AM_THRESHOLD, inclusive="left")
print(f"Discordant variants with AM in ambiguous band: {amb.sum():,} / {len(disc):,} ({amb.mean():.1%})")
print("\nBy direction:")
print(pd.crosstab(disc["direction"], amb, colnames=["AM ambiguous"]))

# ---------------------------------------------------------------- breakdowns
banner("DISCORDANCE BY SOURCE")

tab = pd.crosstab(df["Source"], df["direction"])
tab["total"] = tab.sum(axis=1)
tab["discordant %"] = (1 - tab["concordant"] / tab["total"]) * 100
tab["AM-dir % of disc"] = tab["AM-direction"] / (tab["AM-direction"] + tab["ESM-direction"]) * 100
print(tab.round(1))

banner("DISCORDANCE BY CLINICAL SIGNIFICANCE")

tab = pd.crosstab(df["Significance"], df["direction"])
tab["total"] = tab.sum(axis=1)
tab["discordant %"] = (1 - tab["concordant"] / tab["total"]) * 100
tab["AM-dir % of disc"] = tab["AM-direction"] / (tab["AM-direction"] + tab["ESM-direction"]) * 100
print(tab.round(1))

banner("DISCORDANCE BY STRUCTURAL REGION")

tab = pd.crosstab(df["region"], df["direction"])
tab["total"] = tab.sum(axis=1)
tab["discordant %"] = (1 - tab["concordant"] / tab["total"]) * 100
tab["AM-dir % of disc"] = tab["AM-direction"] / (tab["AM-direction"] + tab["ESM-direction"]) * 100
print(tab.sort_values("total", ascending=False).round(1))

banner("BINDING POCKET RESIDUES (Scortecci et al. 2021)")

tab = pd.crosstab(df["in_pocket"], df["direction"])
tab["total"] = tab.sum(axis=1)
tab["discordant %"] = (1 - tab["concordant"] / tab["total"]) * 100
print(tab.round(1))
print(f"\nPocket variants in dataset: {df['in_pocket'].sum()}")

# ---------------------------------------------------------------- score dists
banner("SCORE DISTRIBUTIONS BY DIRECTION")

print(df.groupby("direction")[["am", "esm1b"]].describe().round(3).T)

print("\nSpearman correlation AM vs ESM1b (all scored variants):")
print(f"  {df['am'].corr(df['esm1b'], method='spearman'):.3f}")

# ---------------------------------------------------------------- save
out = ROOT / "derived"
out.mkdir(exist_ok=True)
df.to_csv(out / "merged_scored_variants.csv", index=False)
disc.to_csv(out / "discordant_variants.csv", index=False)
print(f"\nWrote {out / 'merged_scored_variants.csv'}  ({len(df):,} rows)")
print(f"Wrote {out / 'discordant_variants.csv'}  ({len(disc):,} rows)")
