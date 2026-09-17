"""Do the 9 documented ABCA4 hypomorphs that AlphaMissense misses get caught by ESM1b?

Hypomorph list and AlphaMissense scores from Lindquist et al., Ophthalmol Sci 2025
(PMID 41492285), which reported AM sensitivity 73.1% / specificity 100% on ABCA4
and showed AM called 8 of these 9 benign or ambiguous.
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
AM_T, ESM_T = 0.564, -7.5

HYPOMORPHS = {  # key -> (HGVS p., AM score reported by Lindquist et al.)
    "G863A": ("p.Gly863Ala", 0.343),
    "A1038V": ("p.Ala1038Val", 0.164),
    "P1486L": ("p.Pro1486Leu", 0.201),
    "T1526M": ("p.Thr1526Met", 0.366),
    "I1562T": ("p.Ile1562Thr", 0.180),
    "N1868I": ("p.Asn1868Ile", 0.223),
    "G1961E": ("p.Gly1961Glu", 0.853),
    "R2030Q": ("p.Arg2030Gln", 0.106),
    "R2107H": ("p.Arg2107His", 0.326),
}


def banner(t):
    print(f"\n{'=' * 86}\n{t}\n{'=' * 86}")


df = pd.read_csv(ROOT / "derived" / "merged_scored_variants.csv")
esm_all = pd.read_csv(ROOT / "ESM1b-P78363.csv").rename(
    columns={"variant": "key", "score": "esm1b"})
am_all = pd.read_csv(ROOT / "AlphaMissense-Search-P78363.tsv", sep="\t")
am_all.columns = [c.lstrip("# ").strip() for c in am_all.columns]
am_all["key"] = am_all["a.a.1"] + am_all["position"].astype(str) + am_all["a.a.2"]
am_all = am_all.rename(columns={"pathogenicity score": "am"})

lookup = esm_all[["key", "esm1b"]].merge(am_all[["key", "am"]], on="key", how="inner")
annotated = df.set_index("key")

banner("THE 9 DOCUMENTED ABCA4 HYPOMORPHS (Lindquist et al. 2025)")

rows = []
for key, (hgvs, am_published) in HYPOMORPHS.items():
    hit = lookup[lookup["key"] == key]
    if hit.empty:
        rows.append({"variant": key, "HGVS": hgvs, "note": "not in scan"})
        continue
    r = hit.iloc[0]
    in_set = key in annotated.index
    rows.append({
        "variant": key,
        "HGVS": hgvs,
        "AM (ours)": round(r["am"], 3),
        "AM (paper)": am_published,
        "AM call": "PATH" if r["am"] >= AM_T else "benign",
        "ESM1b": round(r["esm1b"], 2),
        "ESM call": "PATH" if r["esm1b"] <= ESM_T else "benign",
        "agree?": ("concordant" if (r["am"] >= AM_T) == (r["esm1b"] <= ESM_T)
                   else ("AM-direction" if r["am"] >= AM_T else "ESM-direction")),
        "in dataset": "yes" if in_set else "no",
        "Significance": annotated.loc[key, "Significance"] if in_set else "-",
        "Source": annotated.loc[key, "Source"] if in_set else "-",
    })

out = pd.DataFrame(rows)
print(out.to_string(index=False))

banner("SUMMARY")

scored = out[out.get("ESM1b").notna()] if "ESM1b" in out else out
n = len(scored)
am_caught = (scored["AM call"] == "PATH").sum()
esm_caught = (scored["ESM call"] == "PATH").sum()
print(f"Hypomorphs found in the ABCA4 scans:        {n} / {len(HYPOMORPHS)}")
print(f"Called pathogenic by AlphaMissense:         {am_caught} / {n}")
print(f"Called pathogenic by ESM1b:                 {esm_caught} / {n}")
print(f"ESM-direction discordant (ESM catches, AM misses): "
      f"{(scored['agree?'] == 'ESM-direction').sum()} / {n}")

print("\nOur AM scores vs those published by Lindquist et al. (sanity check on the same source data):")
delta = (scored["AM (ours)"] - scored["AM (paper)"]).abs()
print(f"  max absolute difference: {delta.max():.4f}")

banner("INTERPRETATION CHECK: is the ESM-direction class enriched for known-pathogenic variants?")

d = df[df["direction"] != "concordant"]
tab = pd.crosstab(d["direction"], d["Significance"], normalize="index") * 100
print("Row-normalised (% of each direction class):")
print(tab.round(1).to_string())
print("\nRaw counts:")
print(pd.crosstab(d["direction"], d["Significance"]).to_string())

print("\nAmong ClinVar-Pathogenic variants only:")
p = df[df["Significance"] == "Pathogenic"]
print(f"  n = {len(p):,}")
print(f"  AlphaMissense calls pathogenic: {p['am_path'].sum():,} ({p['am_path'].mean():.1%})")
print(f"  ESM1b calls pathogenic:         {p['esm_path'].sum():,} ({p['esm_path'].mean():.1%})")
print("\nAmong ClinVar-Benign variants only:")
b = df[df["Significance"] == "Benign"]
print(f"  n = {len(b):,}")
print(f"  AlphaMissense calls pathogenic: {b['am_path'].sum():,} ({b['am_path'].mean():.1%})")
print(f"  ESM1b calls pathogenic:         {b['esm_path'].sum():,} ({b['esm_path'].mean():.1%})")

print("\nImplied sensitivity / specificity against the ClinVar labels in this dataset:")
for name, col in [("AlphaMissense", "am_path"), ("ESM1b", "esm_path")]:
    sens = p[col].mean() * 100
    spec = (~b[col]).mean() * 100
    print(f"  {name:<14} sensitivity {sens:5.1f}%   specificity {spec:5.1f}%")
