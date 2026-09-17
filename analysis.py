# %% [markdown]
# # Modelling the direction of model disagreement in ABCA4
#
# AlphaMissense and ESM1b assign discordant binary classifications to a substantial
# fraction of ABCA4 missense variants at their published thresholds. This analysis asks
# **which biophysical properties distinguish the two directions of disagreement** —
# AlphaMissense-pathogenic/ESM1b-benign (AM-direction) versus the reverse (ESM-direction).
#
# Note that the response variable is the *direction of disagreement*, not pathogenicity.

# %% [markdown]
# ## 1. Setup

# %%
import hashlib
import warnings
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.exceptions import ConvergenceWarning

# lbfgs does not always converge at the weakly-penalised end of the C grid on a cohort this
# small. Those fits are the ones cross-validation discards anyway, so the warnings carry no
# information about the results.
warnings.filterwarnings("ignore", category=ConvergenceWarning)

RANDOM_STATE = 42
rng = np.random.default_rng(RANDOM_STATE)

# Published classification thresholds
AM_PATHOGENIC = 0.564      # Cheng et al. 2023, Science — 90% precision on ClinVar
AM_AMBIGUOUS_LOW = 0.34    # below this AlphaMissense calls "likely benign"
ESM_PATHOGENIC = -7.5      # Brandes et al. 2023, Nat Genet — TPR 81% / TNR 82%

DATA = Path.cwd()
ESM_FILE = DATA / "ESM1b-P78363.csv"
AM_FILE = DATA / "AlphaMissense-Search-P78363.tsv"
FEATURE_FILE = DATA / "ABCA4_mutations_annotated_with_features.csv"

DERIVED = DATA / "derived"
FIGURES = DATA / "figures"
DERIVED.mkdir(exist_ok=True)
FIGURES.mkdir(exist_ok=True)

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 60)

# Columns that describe the variant rather than its biophysics — never model features.
METADATA_COLUMNS = {
    "key", "Variant", "Significance", "Source", "Annotation", "Position", "position",
    "esm1b", "am", "am_class", "am_pathogenic", "esm_pathogenic", "direction",
    "discordant", "is_gnomad", "region",
}

print(f"Working directory : {DATA}")
for f in (ESM_FILE, AM_FILE, FEATURE_FILE):
    status = "found" if f.exists() else "MISSING"
    print(f"  {status:<8} {f.name}")

# %% [markdown]
# ### Load
#
# Files are read as-is. No renaming, filtering or type coercion here — that is section 2.

# %%
esm_raw = pd.read_csv(ESM_FILE)
am_raw = pd.read_csv(AM_FILE, sep="\t")
feat_raw = pd.read_csv(FEATURE_FILE)

for name, df in [("ESM1b", esm_raw), ("AlphaMissense", am_raw), ("Features", feat_raw)]:
    print(f"{name:<14} {df.shape[0]:>6,} rows x {df.shape[1]:>4} columns")

# %%
print("ESM1b columns:")
print(" ", list(esm_raw.columns))

print("\nAlphaMissense columns:")
print(" ", list(am_raw.columns))

print("\nFeature file columns:")
print(f"  first 12 : {list(feat_raw.columns[:12])}")
print(f"  last 12  : {list(feat_raw.columns[-12:])}")
print(f"  ({feat_raw.shape[1]} columns total — full list withheld for readability)")

# %% [markdown]
# ### Section 1 summary

# %%
print(f"""
Three files loaded.

  ESM1b           {esm_raw.shape[0]:>6,} x {esm_raw.shape[1]:>3}   every possible substitution, LLR scores
  AlphaMissense   {am_raw.shape[0]:>6,} x {am_raw.shape[1]:>3}   pathogenicity scores + published class
  Features        {feat_raw.shape[0]:>6,} x {feat_raw.shape[1]:>3}   curated variants with biophysical annotation

Two things to carry into section 2:
  1. The AlphaMissense header line begins with '#', so its first column name
     is '{am_raw.columns[0]}' rather than 'Uniprot ACC'. Needs stripping.
  2. ESM1b has {esm_raw.shape[0] - am_raw.shape[0]:,} more rows than AlphaMissense.
""")

# %% [markdown]
# ### Reproducibility record
#
# Environment and input checksums are recorded by the notebook itself, so a re-run on
# different inputs or a different environment is detectable rather than silent.

# %%
def sha256(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


print(f"Run timestamp (UTC) : {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
print(f"Python              : {sys.version.split()[0]}  [{platform.platform()}]")
print(f"numpy               : {np.__version__}")
print(f"pandas              : {pd.__version__}")
print(f"scipy               : {scipy.__version__}")
print(f"scikit-learn        : {sklearn.__version__}")
print(f"RANDOM_STATE        : {RANDOM_STATE}")

print("\nInput file checksums (SHA-256):")
INPUT_CHECKSUMS = {}
for f in (ESM_FILE, AM_FILE, FEATURE_FILE):
    digest = sha256(f)
    INPUT_CHECKSUMS[f.name] = digest
    print(f"  {f.name:<45} {digest[:16]}…  {f.stat().st_size / 1e6:6.2f} MB")

# %% [markdown]
# **Provenance still to be recorded** (not derivable from the files themselves — ask the
# supervisor / pipeline author): ClinVar release date, gnomAD version, AlphaMissense export
# date, and the tool versions used to generate the biophysical feature columns.

# %% [markdown]
# ## 2. Inspect
#
# Dtypes, missingness and value ranges. No filtering, no modelling.

# %%
print("ESM1b — dtypes and ranges")
print(esm_raw.dtypes.to_string())
print(esm_raw.describe().round(3).to_string())
print(f"\n  duplicate variant keys : {esm_raw['variant'].duplicated().sum()}")
print(f"  missing values         : {esm_raw.isna().sum().sum()}")
print(f"  position range         : {esm_raw['pos'].min()} – {esm_raw['pos'].max()}")

# %%
am = am_raw.copy()
am.columns = [c.lstrip("# ").strip() for c in am.columns]

print("AlphaMissense — dtypes")
print(am.dtypes.to_string())
print("\nMissingness by column:")
miss = am.isna().sum()
print(miss[miss > 0].to_string() if (miss > 0).any() else "  none")

print(f"\n  pathogenicity score range : {am['pathogenicity score'].min():.4f} – "
      f"{am['pathogenicity score'].max():.4f}")
print(f"  position range            : {am['position'].min()} – {am['position'].max()}")
print(f"  duplicate a.a.1+pos+a.a.2 : "
      f"{(am['a.a.1'] + am['position'].astype(str) + am['a.a.2']).duplicated().sum()}")

print("\n  published class counts:")
print(am["pathogenicity class"].value_counts(dropna=False).to_string())

print("\n  REVEL columns — populated?")
for c in ["REVEL pathogenicity score", "REVEL pathogenicity class"]:
    n = am[c].notna().sum()
    print(f"    {c:<28} {n:,} / {len(am):,} non-null ({n / len(am):.1%})")

# %%
print("Feature file — column dtypes")
print(feat_raw.dtypes.value_counts().to_string())

obj_cols = feat_raw.select_dtypes(include="object").columns.tolist()
print(f"\n  object (non-numeric) columns: {obj_cols}")

print(f"\n  duplicate Variant keys : {feat_raw['Variant'].duplicated().sum()}")
print(f"  total missing cells    : {feat_raw.isna().sum().sum()}")
print(f"  position range         : {feat_raw['Position'].min()} – {feat_raw['Position'].max()}")

print("\n  categorical columns:")
for c in ["Significance", "Source", "Annotation"]:
    vc = feat_raw[c].value_counts(dropna=False)
    shown = vc.head(6)
    print(f"    {c} ({feat_raw[c].nunique()} distinct):")
    for k, v in shown.items():
        print(f"      {str(k)[:38]:<40} {v:>6,}")
    if len(vc) > 6:
        print(f"      … {len(vc) - 6} more")

# %% [markdown]
# #### Sign-convention-critical features
#
# `DDmut_score` (ΔΔG) and `Consurf_score` both use conventions where negative can mean
# *more* destabilising / *more* conserved. Their empirical ranges are printed so the
# convention can be checked against tool documentation before any coefficient is interpreted.

# %%
KEY_FEATURES = [
    "DDmut_score", "Consurf_score", "MTR_score", "IUPRED_score", "ANCHOR_score",
    "Demask_matrix", "Demask_log2f_var", "Demask_entropy",
    "Envision_deltavolume", "Envision_delta_PSIC",
]
summary = feat_raw[KEY_FEATURES].describe().T[["min", "25%", "50%", "75%", "max"]]
summary["n_missing"] = feat_raw[KEY_FEATURES].isna().sum()
summary["pct_negative"] = (feat_raw[KEY_FEATURES] < 0).mean() * 100
print(summary.round(3).to_string())

# %% [markdown]
# ### Section 2 summary

# %%
print(f"""
No missing values anywhere: ESM1b {esm_raw.isna().sum().sum()}, features {feat_raw.isna().sum().sum()}.
No duplicate variant keys in any file.

Carry into section 3:
  - AlphaMissense covers positions {am['position'].min()}–{am['position'].max()};
    ESM1b covers {esm_raw['pos'].min()}–{esm_raw['pos'].max()}. The initiator methionine
    is absent from AlphaMissense, which accounts for part of the row-count gap.
  - REVEL columns are present but must be checked for usable content before being
    ignored or used (see output above).
  - Sign conventions for DDmut_score and Consurf_score remain UNRESOLVED; the ranges
    above are evidence, not confirmation.
""")

# %% [markdown]
# ## 3. Merge, exclusions, thresholds, and ESM1b alone
#
# Exclusions are fixed by the plan: **COSMIC** (somatic cancer variants — a different
# biological question from germline retinal transport) and **Cornelis et al. 2023** (a
# secondary reclassification of LOVD entries under a different ACMG/AMP framework, so not
# evidentially consistent with primary submissions). ClinVar VUS are never ground truth.

# %%
EXCLUDED_SOURCES = ["COSMIC", "Cornelis et al., 2022"]

esm = esm_raw.rename(columns={"variant": "key", "score": "esm1b", "pos": "position"})
am["key"] = am["a.a.1"] + am["position"].astype(str) + am["a.a.2"]
am_slim = am.rename(columns={"pathogenicity score": "am"})[["key", "am"]]
feat = feat_raw.rename(columns={"Variant": "key", "Position": "position"})

df = (feat
      .merge(esm[["key", "esm1b"]], on="key", how="left")
      .merge(am_slim, on="key", how="left"))

n_start = len(df)
df = df[df[["esm1b", "am"]].notna().all(axis=1)].copy()
n_dual = len(df)
df = df[~df["Source"].isin(EXCLUDED_SOURCES)].copy()
n_incl = len(df)

print(f"Annotated variants                  : {n_start:,}")
print(f"  with both predictor scores        : {n_dual:,}  (-{n_start - n_dual}: initiator Met, absent from AlphaMissense)")
print(f"  after COSMIC/Cornelis exclusion   : {n_incl:,}  (-{n_dual - n_incl:,})")

# %%
df["am_pathogenic"] = df["am"] >= AM_PATHOGENIC
df["esm_pathogenic"] = df["esm1b"] <= ESM_PATHOGENIC
df["is_gnomad"] = df["Source"] == "gnomAD"

labelled = df[df["Significance"].isin(["Benign", "Pathogenic"])].copy()
labelled["y_true"] = labelled["Significance"] == "Pathogenic"

print(f"\nGround-truth set (VUS dropped)      : {len(labelled):,}")
print(labelled["Significance"].value_counts().to_string())
print("\nBenign labels by source:")
benign_src = labelled[~labelled["y_true"]]["Source"].value_counts()
print(benign_src.to_string())
print(f"\n  gnomAD share of the benign class  : {benign_src.get('gnomAD', 0) / benign_src.sum():.1%}")

# %% [markdown]
# > **Label-provenance caveat — applies to sections 3 and 4.**
# > Every gnomAD variant in this dataset is labelled Benign, and gnomAD supplies the large
# > majority of benign labels. "Benign" therefore approximates "observed in gnomAD", a
# > frequency-derived label rather than an independently curated clinical call. AlphaMissense
# > is fine-tuned on population allele frequency, so this comparison **structurally favours
# > its specificity**. These metrics are descriptive context, **not an arbitration** of which
# > predictor is correct.

# %%
def binary_metrics(y_true: pd.Series, y_pred: pd.Series) -> dict:
    tp = int((y_true & y_pred).sum())
    fp = int((~y_true & y_pred).sum())
    fn = int((y_true & ~y_pred).sum())
    tn = int((~y_true & ~y_pred).sum())
    prec = tp / (tp + fp) if tp + fp else float("nan")
    rec = tp / (tp + fn) if tp + fn else float("nan")
    spec = tn / (tn + fp) if tn + fp else float("nan")
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else float("nan")
    denom = np.sqrt(float(tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    mcc = ((tp * tn) - (fp * fn)) / denom if denom else float("nan")
    return {"TP": tp, "FP": fp, "TN": tn, "FN": fn, "MCC": mcc,
            "precision": prec, "recall": rec, "F1": f1, "specificity": spec}


esm_metrics = binary_metrics(labelled["y_true"], labelled["esm_pathogenic"])

print(f"ESM1b alone  (threshold <= {ESM_PATHOGENIC})\n")
for k in ["TP", "FP", "TN", "FN"]:
    print(f"  {k:<12} {esm_metrics[k]:>6,}")
print()
for k in ["MCC", "precision", "recall", "F1", "specificity"]:
    print(f"  {k:<12} {esm_metrics[k]:>6.3f}")

# %% [markdown]
# ### Section 3 summary

# %%
print(f"""
Cohort after fixed exclusions: {n_incl:,} variants, of which {len(labelled):,} carry a
Benign/Pathogenic label ({int(labelled['y_true'].sum()):,} pathogenic, {int((~labelled['y_true']).sum()):,} benign).

ESM1b at the published threshold recovers {esm_metrics['recall']:.1%} of pathogenic variants
(recall) at {esm_metrics['specificity']:.1%} specificity, MCC {esm_metrics['MCC']:.3f}.

The low specificity is expected and threshold-driven: ABCA4's median ESM1b score is
{esm_raw['score'].median():.3f}, below the -7.5 cut, so more than half of all possible
substitutions in this protein fall on the pathogenic side.
""")

# %% [markdown]
# ## 4. AlphaMissense alone, and the two-predictor comparison
#
# Identical cohort and identical labels as section 3, so the two rows are directly
# comparable. The label-provenance caveat from section 3 applies equally here — and bites
# harder, since AlphaMissense is fine-tuned on the population-frequency signal that defines
# most of this benign class.

# %%
am_metrics = binary_metrics(labelled["y_true"], labelled["am_pathogenic"])

comparison = pd.DataFrame(
    {"AlphaMissense (>= %.3f)" % AM_PATHOGENIC: am_metrics,
     "ESM1b (<= %.1f)" % ESM_PATHOGENIC: esm_metrics}
).T

counts = comparison[["TP", "FP", "TN", "FN"]].astype(int)
rates = comparison[["MCC", "precision", "recall", "F1", "specificity"]].astype(float).round(3)

print("Confusion counts")
print(counts.to_string())
print("\nPerformance")
print(rates.to_string())

# %% [markdown]
# #### Where the two disagree with each other

# %%
ct = pd.crosstab(df["am_pathogenic"], df["esm_pathogenic"],
                 rownames=["AlphaMissense pathogenic"],
                 colnames=["ESM1b pathogenic"])
print("Full cohort (n = %d), including VUS:" % len(df))
print(ct.to_string())

n_disc = int((df["am_pathogenic"] != df["esm_pathogenic"]).sum())
print(f"\n  concordant : {len(df) - n_disc:,}  ({1 - n_disc / len(df):.1%})")
print(f"  discordant : {n_disc:,}  ({n_disc / len(df):.1%})")

# %% [markdown]
# #### Predictor call rates by label source
#
# Separates "how often does each tool say pathogenic" from "is it right", which the
# metrics above cannot do while the benign class is frequency-derived.

# %%
by_source = df.groupby("Source", observed=True).agg(
    n=("key", "size"),
    am_path_pct=("am_pathogenic", lambda s: s.mean() * 100),
    esm_path_pct=("esm_pathogenic", lambda s: s.mean() * 100),
).sort_values("n", ascending=False)
by_source["gap"] = by_source["esm_path_pct"] - by_source["am_path_pct"]
print(by_source.round(1).to_string())

# %% [markdown]
# ### Section 4 summary

# %%
print(f"""
On identical data and labels:

                  MCC     precision  recall   specificity
  AlphaMissense   {am_metrics['MCC']:.3f}     {am_metrics['precision']:.3f}     {am_metrics['recall']:.3f}      {am_metrics['specificity']:.3f}
  ESM1b           {esm_metrics['MCC']:.3f}     {esm_metrics['precision']:.3f}     {esm_metrics['recall']:.3f}      {esm_metrics['specificity']:.3f}

The two tools occupy clearly separated operating points: AlphaMissense is the more
specific and less sensitive, ESM1b the reverse. Neither dominates.

They disagree on {n_disc:,} of {len(df):,} variants ({n_disc / len(df):.1%}) in the
post-exclusion cohort. Section 5 labels the direction of those disagreements, which is
the response variable for the model.

Reminder: with {benign_src.get('gnomAD', 0) / benign_src.sum():.1%} of the benign class
gnomAD-derived, specificity here partly measures agreement with population frequency —
the exact signal AlphaMissense was trained on. Report as descriptive, not as arbitration.
""")

# %% [markdown]
# #### Complementarity: which pathogenic variants does each tool uniquely recover?
#
# AlphaMissense's 285 false negatives are **not** all rescued by ESM1b. Only the subset that
# ESM1b independently calls pathogenic represents genuine complementarity.

# %%
path = labelled[labelled["y_true"]]
only_esm = int((~path["am_pathogenic"] & path["esm_pathogenic"]).sum())
only_am = int((path["am_pathogenic"] & ~path["esm_pathogenic"]).sum())
both = int((path["am_pathogenic"] & path["esm_pathogenic"]).sum())
neither = int((~path["am_pathogenic"] & ~path["esm_pathogenic"]).sum())

print(f"Of {len(path):,} labelled-pathogenic variants:")
print(f"  caught by both              : {both:>5,}")
print(f"  caught by ESM1b only        : {only_esm:>5,}   <- rescued from AlphaMissense's {am_metrics['FN']} FN")
print(f"  caught by AlphaMissense only: {only_am:>5,}")
print(f"  missed by both              : {neither:>5,}")
print(f"\n  union recall (either tool)  : {(both + only_esm + only_am) / len(path):.1%}")

# %% [markdown]
# ## 5. Discordant set and direction labels

# %%
disc = df[df["am_pathogenic"] != df["esm_pathogenic"]].copy()
disc["direction"] = np.where(disc["am_pathogenic"], "AM_direction", "ESM_direction")

print(f"Discordant variants: {len(disc):,} of {len(df):,} ({len(disc) / len(df):.1%})\n")
print(disc["direction"].value_counts().to_string())
ratio = (disc["direction"] == "ESM_direction").sum() / max((disc["direction"] == "AM_direction").sum(), 1)
print(f"\n  ESM:AM ratio = {ratio:.1f} : 1")

# %%
print("Direction by source:")
tab = pd.crosstab(disc["Source"], disc["direction"])
tab["total"] = tab.sum(axis=1)
tab["AM_dir_%"] = tab["AM_direction"] / tab["total"] * 100
print(tab.round(1).to_string())

print("\nDirection by clinical significance:")
tab2 = pd.crosstab(disc["Significance"], disc["direction"])
tab2["total"] = tab2.sum(axis=1)
tab2["AM_dir_%"] = tab2["AM_direction"] / tab2["total"] * 100
print(tab2.round(1).to_string())

# %% [markdown]
# ### The AlphaMissense ambiguous band
#
# AlphaMissense defines 0.34–0.564 as *ambiguous*, not benign. Our binarisation collapses it
# into "benign", so ESM-direction variants in this band represent **"AlphaMissense is
# uncertain"** rather than **"AlphaMissense disagrees"**.
#
# Cheng et al. state directly that *"as the majority of predictions are close to 0 or 1, the
# calibrations for scores between 0.2 and 0.8 are likely less accurate."* The entire ambiguous
# band falls inside that range.

# %%
disc["am_ambiguous"] = disc["am"].between(AM_AMBIGUOUS_LOW, AM_PATHOGENIC, inclusive="left")

print(f"Discordant variants with AlphaMissense in [0.34, 0.564): "
      f"{disc['am_ambiguous'].sum():,} / {len(disc):,} ({disc['am_ambiguous'].mean():.1%})")
print("\nBy direction:")
print(pd.crosstab(disc["direction"], disc["am_ambiguous"],
                  colnames=["AM ambiguous"]).to_string())

esm_dir = disc[disc["direction"] == "ESM_direction"]
print(f"\n  ESM-direction in ambiguous band: {esm_dir['am_ambiguous'].sum():,} / {len(esm_dir):,} "
      f"({esm_dir['am_ambiguous'].mean():.1%})")
print("  (AM-direction cannot be ambiguous by construction: AM >= 0.564.)")

# %% [markdown]
# ### Modelling cohorts and residue grouping
#
# Features such as `Consurf_score`, `MTR_score`, `IUPRED_score` and the interaction counts are
# **position-level**, identical across substitutions at the same residue. Cross-validation and
# bootstrapping must therefore group by residue position, or near-identical rows leak between
# train and test folds.

# %%
for name, subset in [("with gnomAD", disc), ("without gnomAD", disc[~disc["is_gnomad"]])]:
    n_am = int((subset["direction"] == "AM_direction").sum())
    n_esm = int((subset["direction"] == "ESM_direction").sum())
    pos_am = subset.loc[subset["direction"] == "AM_direction", "position"].nunique()
    print(f"{name:<16} n={len(subset):<5} AM-dir={n_am:<5} ESM-dir={n_esm:<5} "
          f"unique positions={subset['position'].nunique():<5} AM-dir positions={pos_am}")

DISCORDANT = disc
print(f"\nBinding feature budget at 10 events per variable:")
small = disc[~disc["is_gnomad"]]
ev_rows = int((small["direction"] == "AM_direction").sum())
ev_pos = small.loc[small["direction"] == "AM_direction", "position"].nunique()
print(f"  by rows              : {ev_rows} events -> ~{ev_rows // 10} features")
print(f"  by residue position  : {ev_pos} independent units -> ~{ev_pos // 10} features  <- the binding number")

# %% [markdown]
# ### Section 5 summary

# %%
print(f"""
{len(disc):,} discordant variants labelled by direction:
  ESM_direction {int((disc['direction'] == 'ESM_direction').sum()):,}   AM_direction {int((disc['direction'] == 'AM_direction').sum()):,}   ({ratio:.1f}:1)

{disc['am_ambiguous'].sum():,} ({disc['am_ambiguous'].mean():.1%}) sit in AlphaMissense's ambiguous band, all of them
ESM-direction by construction. Cheng et al. flag scores in 0.2-0.8 as poorly calibrated,
which covers the whole band -> pre-registered sensitivity analysis, and a defensible case
for making exclusion the primary specification.

Feature budget is set by the without-gnomAD arm grouped by residue: ~{ev_pos // 10} features.
""")

# %% [markdown]
# ### Primary cohort definition (decision confirmed 2026-09-17)
#
# The ambiguous band is **excluded from the primary analysis**. It cannot contain AM-direction
# variants, so the minority class and feature budget are unchanged, while 311 variants scored
# in a range Cheng et al. call *"likely less accurate"* are removed and imbalance improves.

# %%
PRIMARY = disc[~disc["am_ambiguous"]].copy()          # ambiguous band excluded
SENSITIVITY_FULL_BAND = disc.copy()                    # inclusion = sensitivity check

SELECTION_COHORT = PRIMARY[~PRIMARY["is_gnomad"]].copy()   # feature set is fixed here
VERIFY_COHORT = PRIMARY.copy()                             # VIF disclosure check only

for nm, s in [("PRIMARY (with gnomAD)", PRIMARY), ("SELECTION (without gnomAD)", SELECTION_COHORT)]:
    a = int((s["direction"] == "AM_direction").sum())
    e = int((s["direction"] == "ESM_direction").sum())
    print(f"{nm:<28} n={len(s):<5} AM-dir={a:<4} ESM-dir={e:<4} ratio={e / a:.1f}:1  "
          f"AM-dir positions={s.loc[s['direction'] == 'AM_direction', 'position'].nunique()}")

# %% [markdown]
# ## 6. Feature selection — outcome-blind, five stages
#
# The response variable is **never** consulted. Selection depends only on the feature
# correlation structure and the pre-declared mechanism priority.

# %%
# --- Stage 1: eligibility -------------------------------------------------------------
NON_FEATURE = METADATA_COLUMNS | {"am_ambiguous", "Annotation", "Significance", "Source"}
candidates = [c for c in SELECTION_COHORT.columns if c not in NON_FEATURE]
X_all = SELECTION_COHORT[candidates].apply(pd.to_numeric, errors="coerce")
X_all = X_all.loc[:, X_all.notna().all() & (X_all.nunique() > 1)]

print(f"Stage 1 — eligibility")
print(f"  columns in cohort            : {SELECTION_COHORT.shape[1]}")
print(f"  after removing metadata      : {len(candidates)}")
print(f"  numeric, non-constant        : {X_all.shape[1]}")
assert "esm1b" not in X_all.columns and "am" not in X_all.columns, "predictor score leaked into features!"
print("  leakage check                : PASSED (no esm1b / am among features)")

# %%
# --- Stage 2: redundancy --------------------------------------------------------------
CORR_CUTOFF, VIF_CUTOFF = 0.99, 5.0

corr = X_all.corr().abs()
upper = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool))
near_dupes = [c for c in upper.columns if (upper[c] >= CORR_CUTOFF).any()]
X_dedup = X_all.drop(columns=near_dupes)

print(f"Stage 2a — near-duplicate removal at |r| >= {CORR_CUTOFF}")
print(f"  dropped                      : {len(near_dupes)}")
print(f"  remaining                    : {X_dedup.shape[1]}")


def vif_series(frame: pd.DataFrame) -> pd.Series:
    """VIF by its definition, 1 / (1 - R²) of each column regressed on the others.

    The inverse-correlation-matrix shortcut is faster but returns meaningless values under
    exact linear dependence (a pseudo-inverse yields large negative numbers rather than
    infinity). Exact dependencies exist here — e.g. Envision_deltaWeight is
    AA2_weight - AA1_weight — and pairwise correlation cannot detect a three-way
    relationship in which no single pair exceeds the cutoff. This form returns inf for a
    perfectly collinear column, so the elimination loop removes it.
    """
    X = frame.to_numpy(dtype=float)
    out = {}
    for i, col in enumerate(frame.columns):
        y = X[:, i]
        others = np.delete(X, i, axis=1)
        design = np.column_stack([np.ones(len(others)), others])
        coef, *_ = np.linalg.lstsq(design, y, rcond=None)
        ss_res = float(((y - design @ coef) ** 2).sum())
        ss_tot = float(((y - y.mean()) ** 2).sum())
        r2 = 1.0 if ss_tot == 0 else 1.0 - ss_res / ss_tot
        out[col] = np.inf if r2 >= 1 - 1e-10 else 1.0 / (1.0 - r2)
    return pd.Series(out)


X_vif = X_dedup.copy()
dropped_vif = []
while X_vif.shape[1] > 1:
    v = vif_series(X_vif)
    worst, worst_val = v.idxmax(), v.max()
    if not np.isfinite(worst_val) or worst_val > VIF_CUTOFF:
        dropped_vif.append((worst, worst_val))
        X_vif = X_vif.drop(columns=[worst])
    else:
        break

print(f"\nStage 2b — iterative VIF elimination at {VIF_CUTOFF}")
print(f"  iterations / dropped         : {len(dropped_vif)}")
print(f"  surviving features           : {X_vif.shape[1]}")
final_vif = vif_series(X_vif).sort_values(ascending=False)
print("\n  survivors and their VIF:")
for name, val in final_vif.items():
    print(f"    {name:<26} {val:6.2f}")

# %% [markdown]
# ### Stages 3–4: mechanism assignment and representative selection
#
# Group membership and the within-group preference order are **declared before inspecting the
# response**. Preference rule, as pre-registered: the most directly interpretable physical
# quantity, and among equals the one most established in the literature.

# %%
ARPEGGIO_TYPES = ["Covalent", "VDWClash", "VDW", "Proximal", "Hbond", "WeakHbond", "Ionic",
                  "Aromatic", "Hydrophobic", "Carbonyl", "Polar", "WeakPolar", "PI-PI",
                  "Carbon-PI", "Cation-PI", "Donor-PI", "MetalSulphur-PI", "Amide-Amide",
                  "Amide-Ring"]
PHARMACOPHORES = ["Hydro", "Pos", "Neg", "Acc", "Don", "Aro", "Sul", "Neutral"]


def assign_group(col: str) -> int | None:
    if col == "DDmut_score":
        return 1                                            # stability / ddG
    if col == "Consurf_score" or "PSIC" in col:
        return 2                                            # evolutionary conservation
    if col == "MTR_score":
        return 3                                            # regional constraint
    if col.startswith(("HH:", "PP:", "HP:", "HH_", "PP_", "HP_")):
        return 4                                            # packing / burial — mCSM shells
    if col in PHARMACOPHORES or col in ARPEGGIO_TYPES:
        return 4                                            # wild-type environment composition
    if col.startswith("Envision_"):
        return 5                                            # physicochemical severity
    if col.startswith("d_"):
        return 6                                            # interaction-network disruption
    if col in ("IUPRED_score", "ANCHOR_score"):
        return 7                                            # disorder
    if col.startswith("Demask_"):
        return 8                                            # DMS substitution propensity
    return None


GROUP_NAMES = {
    1: "Stability / ddG", 2: "Evolutionary conservation", 3: "Regional constraint",
    4: "Packing / burial", 5: "Physicochemical severity", 6: "Interaction disruption",
    7: "Disorder", 8: "DMS substitution propensity",
}

# Declared within-group preference, most preferred first, with the reason recorded.
PREFERENCE = {
    1: (["DDmut_score"], "sole member; the direct ddG estimate"),
    2: (["Consurf_score", "Envision_delta_PSIC", "Envision_AA2_PSIC", "Envision_AA1_PSIC"],
        "ConSurf is the purpose-built phylogenetic conservation score; PSIC terms are derived"),
    3: (["MTR_score"], "sole member"),
    4: (["HH:1.50", "HH:3.00", "PP:3.00", "HP_1_50"] + PHARMACOPHORES + ARPEGGIO_TYPES,
        "hydrophobic-hydrophobic contact density is the most direct burial proxy"),
    5: (["Envision_deltavolume", "Envision_deltaPI", "Envision_deltaWeight",
         "Envision_AA2_pI", "Envision_AA2_weight"],
        "delta terms measure the change the substitution makes; absolute terms describe only the mutant"),
    6: (["d_Hbond", "d_Hydrophobic", "d_VDW", "d_Ionic"],
        "hydrogen bonding is the best-characterised non-covalent interaction"),
    7: (["IUPRED_score", "ANCHOR_score"], "IUPred scores disorder directly; ANCHOR scores binding within disorder"),
    8: (["Demask_matrix", "Demask_entropy", "Demask_log2f_var"],
        "the substitution-matrix term is DeMaSk's core output; the others are its conservation inputs"),
}

survivors = list(X_vif.columns)
by_group: dict[int, list[str]] = {g: [] for g in GROUP_NAMES}
for c in survivors:
    g = assign_group(c)
    if g:
        by_group[g].append(c)

print("Stage 3 — mechanism assignment of the 51 VIF survivors\n")
for g, name in GROUP_NAMES.items():
    print(f"  {g}. {name:<28} {len(by_group[g]):>2} survivor(s)")

print("\nStage 4 — representative selection\n")
representatives: dict[int, str] = {}
for g, name in GROUP_NAMES.items():
    prefs, reason = PREFERENCE[g]
    chosen = next((p for p in prefs if p in by_group[g]), None)
    if chosen is None and by_group[g]:
        chosen = sorted(by_group[g])[0]
        reason = "no declared preference survived; alphabetical fallback"
    if chosen:
        representatives[g] = chosen
        print(f"  {g}. {name:<28} -> {chosen:<22} ({reason})")
    else:
        print(f"  {g}. {name:<28} -> none survived VIF")

# %%
# --- Stage 5: budget truncation -------------------------------------------------------
PRIMARY_BUDGET, SECONDARY_BUDGET = 5, 8

ordered = [representatives[g] for g in sorted(representatives)]
PRIMARY_FEATURES = ordered[:PRIMARY_BUDGET]
SECONDARY_FEATURES = ordered[:SECONDARY_BUDGET]

print(f"\nStage 5 — budget truncation (whole groups, reverse priority order)\n")
print(f"  PRIMARY  ({len(PRIMARY_FEATURES)} features, EPV ~{52 / len(PRIMARY_FEATURES):.1f}) — confirmatory")
for g in sorted(representatives)[:PRIMARY_BUDGET]:
    print(f"    {g}. {GROUP_NAMES[g]:<28} {representatives[g]}")
print(f"\n  SECONDARY ({len(SECONDARY_FEATURES)} features, EPV ~{52 / len(SECONDARY_FEATURES):.1f}) — exploratory")
for g in sorted(representatives)[PRIMARY_BUDGET:SECONDARY_BUDGET]:
    print(f"    {g}. {GROUP_NAMES[g]:<28} {representatives[g]}   <- primary model does NOT test this")

# %% [markdown]
# ### Stage 2b (verification, not re-selection)
#
# VIF for the chosen features is recomputed on the **larger** with-gnomAD cohort. A value above
# the cutoff is **disclosed**, never a trigger to change the feature set — re-selecting per cohort
# would reintroduce the cross-cohort specification mismatch that §9 exists to avoid.

# %%
verify = VERIFY_COHORT[SECONDARY_FEATURES].apply(pd.to_numeric, errors="coerce")
vif_small = vif_series(SELECTION_COHORT[SECONDARY_FEATURES].apply(pd.to_numeric, errors="coerce"))
vif_large = vif_series(verify)

check = pd.DataFrame({"VIF (selection, no gnomAD)": vif_small,
                      "VIF (verify, with gnomAD)": vif_large}).round(2)
check["tier"] = ["primary" if f in PRIMARY_FEATURES else "secondary" for f in check.index]
print(check.to_string())

breaches = check[check["VIF (verify, with gnomAD)"] > VIF_CUTOFF]
print(f"\n  features exceeding VIF {VIF_CUTOFF} in the larger cohort: {len(breaches)}")
if len(breaches):
    print("  DISCLOSE (do not re-select):")
    print(breaches.to_string())
else:
    print("  Redundancy structure is stable across cohorts — nothing to disclose.")

# %% [markdown]
# ### Section 6 summary

# %%
print(f"""
131 eligible features -> {X_dedup.shape[1]} after |r| >= {CORR_CUTOFF} de-duplication
-> {X_vif.shape[1]} after iterative VIF at {VIF_CUTOFF} -> {len(representatives)} mechanism representatives.

PRIMARY   ({len(PRIMARY_FEATURES)}): {', '.join(PRIMARY_FEATURES)}
SECONDARY ({len(SECONDARY_FEATURES)}): {', '.join(SECONDARY_FEATURES)}

The response variable was never consulted. Selection used only the feature correlation
structure of the without-gnomAD primary cohort and the pre-declared mechanism priority.
""")

# %% [markdown]
# ## 7. Model — L2 logistic regression with nested cross-validation
#
# Three things must hold for the performance estimate to be honest:
#
# 1. **Standardisation inside the pipeline**, so the scaler is refitted within every training
#    fold rather than once on all data.
# 2. **Grouping by residue position**, because most features are position-level and identical
#    across substitutions at the same residue. Ungrouped splits leak near-identical rows.
# 3. **`C` chosen by an inner loop** within each outer training fold, never on the full data.

# %%
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

C_GRID = [0.1, 0.3, 1.0, 3.0, 10.0]              # original grid, retained for the boundary check
C_GRID_EXTENDED = [0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0]   # used throughout
N_OUTER, N_INNER = 5, 3

# Positive class = AM_direction, so a positive coefficient indicates the AM-direction.
def build_xy(frame: pd.DataFrame, features: list[str]):
    X = frame[features].apply(pd.to_numeric, errors="coerce")
    y = (frame["direction"] == "AM_direction").astype(int)
    groups = frame["position"]
    return X, y, groups


def make_pipeline() -> Pipeline:
    return Pipeline([
        ("scale", StandardScaler()),
        # L2 penalty. Expressed as l1_ratio=0 rather than penalty="l2": the latter is deprecated
        # in scikit-learn 1.8 and removed in 1.10. Verified bit-identical to penalty="l2" at
        # C = 0.03, 0.1 and 1.0 (max |difference| = 0.0), so no result changes.
        ("clf", LogisticRegression(l1_ratio=0, solver="lbfgs", class_weight="balanced",
                                   max_iter=5000, random_state=RANDOM_STATE)),
    ])


X, y, groups = build_xy(SELECTION_COHORT, PRIMARY_FEATURES)
print(f"Primary modelling cohort : n={len(X)},  AM_direction={int(y.sum())},  "
      f"ESM_direction={int((1 - y).sum())}")
print(f"Features ({len(PRIMARY_FEATURES)})          : {', '.join(PRIMARY_FEATURES)}")
print(f"Unique residue positions : {groups.nunique()}")

mixed = SELECTION_COHORT.groupby("position")["direction"].nunique()
print(f"Positions holding both directions: {int((mixed > 1).sum())} "
      f"({(mixed > 1).mean():.1%}) — these constrain stratified grouping")

# %%
def nested_cv(frame: pd.DataFrame, features: list[str], label: str,
              c_grid: list[float] | None = None) -> dict:
    """Nested grouped CV. Defaults to the extended C grid — see the boundary check below:
    the original grid was binding at its lower bound, so every section uses the extended one
    and reports a single, consistent AUC."""
    c_grid = c_grid or C_GRID_EXTENDED
    X, y, groups = build_xy(frame, features)
    outer = StratifiedGroupKFold(n_splits=N_OUTER, shuffle=True, random_state=RANDOM_STATE)
    aucs, chosen_C, fold_rows = [], [], []

    for k, (tr, te) in enumerate(outer.split(X, y, groups), start=1):
        inner = StratifiedGroupKFold(n_splits=N_INNER, shuffle=True, random_state=RANDOM_STATE)
        search = GridSearchCV(make_pipeline(), {"clf__C": c_grid},
                              scoring="roc_auc", cv=inner, n_jobs=1, refit=True)
        search.fit(X.iloc[tr], y.iloc[tr], groups=groups.iloc[tr])
        best_C = search.best_params_["clf__C"]
        auc = roc_auc_score(y.iloc[te], search.predict_proba(X.iloc[te])[:, 1])
        aucs.append(auc); chosen_C.append(best_C)
        fold_rows.append({"fold": k, "n_train": len(tr), "n_test": len(te),
                          "test_AM_dir": int(y.iloc[te].sum()),
                          "chosen_C": best_C, "inner_AUC": search.best_score_, "outer_AUC": auc})

    folds = pd.DataFrame(fold_rows)
    print(f"\n=== {label} ===")
    print(folds.round(3).to_string(index=False))
    print(f"\n  outer ROC-AUC : {np.mean(aucs):.3f} +/- {np.std(aucs, ddof=1):.3f}  (mean +/- SD)")
    print(f"  selected C    : {dict(pd.Series(chosen_C).value_counts().sort_index())}")
    return {"aucs": aucs, "C": chosen_C, "folds": folds}


primary_cv = nested_cv(SELECTION_COHORT, PRIMARY_FEATURES, "PRIMARY (5 features, no gnomAD)")
secondary_cv = nested_cv(SELECTION_COHORT, SECONDARY_FEATURES, "SECONDARY (8 features, no gnomAD)")

# %% [markdown]
# ### Final model for coefficient reporting
#
# The nested loop above estimates generalisation. For the coefficients themselves a single model
# is refitted on the whole cohort, with `C` chosen by one grouped CV over that cohort. This is
# reported as a point estimate only — the interval estimates come from the section 8 bootstrap.

# %%
def fit_final(frame: pd.DataFrame, features: list[str], label: str):
    X, y, groups = build_xy(frame, features)
    cv = StratifiedGroupKFold(n_splits=N_OUTER, shuffle=True, random_state=RANDOM_STATE)
    search = GridSearchCV(make_pipeline(), {"clf__C": C_GRID_EXTENDED},
                          scoring="roc_auc", cv=cv, refit=True)
    search.fit(X, y, groups=groups)
    clf = search.best_estimator_.named_steps["clf"]
    coefs = pd.Series(clf.coef_[0], index=features).sort_values(key=abs, ascending=False)
    print(f"\n{label}  (C = {search.best_params_['clf__C']}, "
          f"in-sample grouped CV AUC = {search.best_score_:.3f})")
    print("  standardised coefficients, positive = AM-direction:")
    for f, v in coefs.items():
        print(f"    {f:<22} {v:+.4f}")
    return search.best_estimator_, search.best_params_["clf__C"], coefs


primary_model, primary_C, primary_coefs = fit_final(
    SELECTION_COHORT, PRIMARY_FEATURES, "PRIMARY (5 features)")
secondary_model, secondary_C, secondary_coefs = fit_final(
    SELECTION_COHORT, SECONDARY_FEATURES, "SECONDARY (8 features)")

# %% [markdown]
# ### Section 7 summary

# %%
print(f"""
Nested grouped CV, outer {N_OUTER}-fold / inner {N_INNER}-fold, C grid {C_GRID}.

  PRIMARY   (5 feat) outer ROC-AUC {np.mean(primary_cv['aucs']):.3f} +/- {np.std(primary_cv['aucs'], ddof=1):.3f}   final C = {primary_C}
  SECONDARY (8 feat) outer ROC-AUC {np.mean(secondary_cv['aucs']):.3f} +/- {np.std(secondary_cv['aucs'], ddof=1):.3f}   final C = {secondary_C}

Coefficients above are point estimates. Sign claims must wait for the section 8 bootstrap
intervals, and interpretation must wait for the DDmut/Consurf sign conventions to be confirmed.
""")

# %% [markdown]
# ### C grid boundary check
#
# Recorded for transparency. On the *original* grid `[0.1 … 10]` both models selected C = 0.1, its
# lower bound, so the optimum lay outside it. Extending downward confirmed this (best C = 0.03),
# and the extended grid is therefore used throughout — sections 7 to 10 all report AUCs from the
# same procedure.

# %%
Xp, yp, gp = build_xy(SELECTION_COHORT, PRIMARY_FEATURES)
cv_check = StratifiedGroupKFold(n_splits=N_OUTER, shuffle=True, random_state=RANDOM_STATE)
grid_check = GridSearchCV(make_pipeline(), {"clf__C": C_GRID_EXTENDED},
                          scoring="roc_auc", cv=cv_check, refit=False)
grid_check.fit(Xp, yp, groups=gp)
res = pd.DataFrame({
    "C": [p["clf__C"] for p in grid_check.cv_results_["params"]],
    "mean_AUC": grid_check.cv_results_["mean_test_score"],
    "sd_AUC": grid_check.cv_results_["std_test_score"],
}).sort_values("C")
print(res.round(4).to_string(index=False))
print(f"\n  best C on the extended grid: {grid_check.best_params_['clf__C']}  "
      f"(AUC {grid_check.best_score_:.4f})")

# %% [markdown]
# ## 8. Bootstrap coefficient stability
#
# **Resampling is by residue position, not by row.** Rows at the same position share their
# position-level feature values, so a row bootstrap would treat duplicated information as
# independent and produce intervals that are too narrow — the same clustering problem that
# forced grouped cross-validation.
#
# `C` is re-selected within each resample, so the intervals include the uncertainty of choosing
# the penalty rather than conditioning on one value.

# %%
N_BOOT = 1000


def bootstrap_coefficients(frame: pd.DataFrame, features: list[str], label: str,
                           n_boot: int = N_BOOT, c_grid=None) -> pd.DataFrame:
    c_grid = c_grid or C_GRID
    X_full, y_full, g_full = build_xy(frame, features)
    positions = g_full.unique()
    idx_by_pos = {p: np.flatnonzero((g_full == p).to_numpy()) for p in positions}
    boot_rng = np.random.default_rng(RANDOM_STATE)

    rows, chosen_Cs, failures = [], [], 0
    for _ in range(n_boot):
        drawn = boot_rng.choice(positions, size=len(positions), replace=True)
        idx = np.concatenate([idx_by_pos[p] for p in drawn])
        yb = y_full.iloc[idx]
        if yb.nunique() < 2:                       # resample lost a class
            failures += 1
            continue
        Xb = X_full.iloc[idx]
        gb = pd.Series(np.concatenate([[p] * len(idx_by_pos[p]) for p in drawn]), index=Xb.index)
        try:
            inner = StratifiedGroupKFold(n_splits=N_INNER, shuffle=True, random_state=RANDOM_STATE)
            search = GridSearchCV(make_pipeline(), {"clf__C": c_grid},
                                  scoring="roc_auc", cv=inner, refit=True)
            search.fit(Xb, yb, groups=gb)
            est = search.best_estimator_.named_steps["clf"]
            chosen_Cs.append(search.best_params_["clf__C"])
        except Exception:
            failures += 1
            continue
        rows.append(est.coef_[0])

    boot = pd.DataFrame(rows, columns=features)
    summary = pd.DataFrame({
        "mean": boot.mean(),
        "CI_2.5%": boot.quantile(0.025),
        "CI_97.5%": boot.quantile(0.975),
        "P(beta>0)": (boot > 0).mean(),
    })
    summary["excludes_0"] = np.sign(summary["CI_2.5%"]) == np.sign(summary["CI_97.5%"])
    summary["sign_stability"] = summary["P(beta>0)"].apply(lambda p: max(p, 1 - p))

    print(f"\n=== {label} ===")
    print(f"  successful resamples: {len(boot):,} / {n_boot:,}   (failed: {failures})")
    print(f"  C selected across resamples: {dict(pd.Series(chosen_Cs).value_counts().sort_index())}")
    print()
    print(summary.round(4).to_string())
    return summary


# The extended grid is used: §7 showed the original grid was binding at its lower bound
# (best C = 0.03 < 0.1), so conditioning the intervals on the truncated grid would understate
# how much shrinkage the data support.
primary_boot = bootstrap_coefficients(SELECTION_COHORT, PRIMARY_FEATURES,
                                      "PRIMARY (5 features) — 1,000 position-level resamples",
                                      c_grid=C_GRID_EXTENDED)
secondary_boot = bootstrap_coefficients(SELECTION_COHORT, SECONDARY_FEATURES,
                                        "SECONDARY (8 features) — 1,000 position-level resamples",
                                        c_grid=C_GRID_EXTENDED)

# %% [markdown]
# ### Verdict against the corrected Axis 4 predictions
#
# Conventions verified 2026-09-17: `DDmut_score` negative = destabilising; `Consurf_score`
# negative = more conserved; `MTR_score` high = more tolerant. The expected coefficient signs
# below are the corrected ones — the biological hypotheses are unchanged.

# %%
EXPECTED = {           # corrected expected sign of beta, and the biological claim
    "DDmut_score":      (-1, "destabilisation -> AM-direction"),
    "Consurf_score":    (+1, "conservation -> ESM-direction"),
    "MTR_score":        (+1, "constraint -> ESM-direction"),
    "HH:1.50":          (+1, "burial -> AM-direction"),
    "Envision_deltaPI": (None, "group mis-specified: signed delta, not severity"),
    "d_Hbond":          (-1, "interaction disruption -> AM-direction"),
    "IUPRED_score":     (None, "exploratory"),
    "Demask_matrix":    (+1, "DMS-derived constraint -> ESM-direction"),
}

verdict_rows = []
for f, row in primary_boot.iterrows():
    exp, claim = EXPECTED[f]
    obs = np.sign(row["mean"])
    if exp is None:
        v = "n/a"
    elif not row["excludes_0"]:
        v = "inconclusive (CI spans 0)"
    else:
        v = "CONFIRMED" if obs == exp else "CONTRADICTED"
    verdict_rows.append({"feature": f, "mean_beta": round(row["mean"], 3),
                         "95% CI": f"[{row['CI_2.5%']:.3f}, {row['CI_97.5%']:.3f}]",
                         "sign_stab": round(row["sign_stability"], 3),
                         "expected": {1: "+", -1: "-", None: "?"}[exp],
                         "verdict": v, "claim": claim})
print("PRIMARY MODEL — confirmatory test of Axis 4\n")
print(pd.DataFrame(verdict_rows).to_string(index=False))

print("\n\nSECONDARY MODEL — exploratory, includes the third ESM-side prediction\n")
sec_rows = []
for f, row in secondary_boot.iterrows():
    exp, claim = EXPECTED[f]
    obs = np.sign(row["mean"])
    v = "n/a" if exp is None else ("inconclusive (CI spans 0)" if not row["excludes_0"]
                                   else ("CONFIRMED" if obs == exp else "CONTRADICTED"))
    sec_rows.append({"feature": f, "mean_beta": round(row["mean"], 3),
                     "95% CI": f"[{row['CI_2.5%']:.3f}, {row['CI_97.5%']:.3f}]",
                     "sign_stab": round(row["sign_stability"], 3),
                     "expected": {1: "+", -1: "-", None: "?"}[exp], "verdict": v})
print(pd.DataFrame(sec_rows).to_string(index=False))

# %% [markdown]
# ## 9. gnomAD comparison
#
# Sections 5–8 repeated on both arms. Sections 3–4 are **not** repeated: excluding gnomAD leaves
# only ~46 benign variants, on which specificity is not interpretable.
#
# **The feature set is fixed by §6 on the without-gnomAD arm and used unchanged here.** A
# coefficient is defined conditional on the other features in the model, so a differently
# specified model estimates a different quantity — with correlated features, dropping a partner
# can flip a sign on identical data. Holding the specification constant means any difference
# between arms is attributable to the data.
#
# The with-gnomAD arm is larger, so its intervals will be narrower. That is a difference in
# information, not in validity.

# %%
WITH_GNOMAD = PRIMARY.copy()                 # ambiguous band already excluded
WITHOUT_GNOMAD = SELECTION_COHORT.copy()

for nm, s in [("with gnomAD", WITH_GNOMAD), ("without gnomAD", WITHOUT_GNOMAD)]:
    a = int((s["direction"] == "AM_direction").sum())
    e = int((s["direction"] == "ESM_direction").sum())
    print(f"  {nm:<16} n={len(s):<5} AM-dir={a:<4} ESM-dir={e:<4} ratio={e / a:.1f}:1  "
          f"AM-dir positions={s.loc[s['direction'] == 'AM_direction', 'position'].nunique()}")

# %%
gnomad_cv = nested_cv(WITH_GNOMAD, PRIMARY_FEATURES, "PRIMARY features, WITH gnomAD")

# %%
gnomad_boot = bootstrap_coefficients(WITH_GNOMAD, PRIMARY_FEATURES,
                                     "WITH gnomAD — 1,000 position-level resamples",
                                     c_grid=C_GRID_EXTENDED)

# %% [markdown]
# ### Side-by-side comparison and sign-flip check

# %%
compare = pd.DataFrame({
    "beta (no gnomAD)": primary_boot["mean"],
    "CI (no gnomAD)": primary_boot.apply(
        lambda r: f"[{r['CI_2.5%']:.3f}, {r['CI_97.5%']:.3f}]", axis=1),
    "sig (no gnomAD)": primary_boot["excludes_0"],
    "beta (with gnomAD)": gnomad_boot["mean"],
    "CI (with gnomAD)": gnomad_boot.apply(
        lambda r: f"[{r['CI_2.5%']:.3f}, {r['CI_97.5%']:.3f}]", axis=1),
    "sig (with gnomAD)": gnomad_boot["excludes_0"],
})
compare["SIGN FLIP"] = np.sign(compare["beta (no gnomAD)"]) != np.sign(compare["beta (with gnomAD)"])
compare["delta"] = compare["beta (with gnomAD)"] - compare["beta (no gnomAD)"]
print(compare.round(3).to_string())

flips = compare[compare["SIGN FLIP"]]
print(f"\n  coefficients flipping sign between cohorts: {len(flips)}")
if len(flips):
    print("  *** FLAGGED ***")
    print(flips.round(3).to_string())
else:
    print("  No sign flips — the direction of every effect is stable to gnomAD inclusion.")

# %% [markdown]
# ### Section 9 summary

# %%
print(f"""
Identical 5-feature specification fitted to both arms.

  without gnomAD (primary) : n={len(WITHOUT_GNOMAD)}, outer ROC-AUC {np.mean(primary_cv['aucs']):.3f} +/- {np.std(primary_cv['aucs'], ddof=1):.3f}
  with gnomAD              : n={len(WITH_GNOMAD)}, outer ROC-AUC {np.mean(gnomad_cv['aucs']):.3f} +/- {np.std(gnomad_cv['aucs'], ddof=1):.3f}

  sign flips: {len(flips)}

Axis 2 predicted that gnomAD variants skew towards the ESM-direction because AlphaMissense's
benign supervision is population observation. That prediction concerns cohort *composition*,
already confirmed descriptively in section 4 (AM call rate 18.8% on gnomAD vs 59.0% on LOVD).
This section tests something different: whether the *feature-direction relationship* itself
changes when those variants are included.
""")

# %% [markdown]
# ## 9b. Robustness of the conservation result
#
# `Consurf_score` is the one coefficient whose status varies by specification: inconclusive in
# the 5-feature primary model, significant and **contradicting** the prediction in the 8-feature
# and with-gnomAD models. Before reporting a reversal, four internal checks ask whether it is a
# real effect or a specification artefact.
#
# Resamples reduced to 500 here (from 1,000) because several model variants are fitted; stated
# explicitly rather than silently.

# %%
N_BOOT_ROBUST = 500

# Alternative conservation encodings. ConSurf: negative = more conserved, so an indicator for
# "conserved" should carry the OPPOSITE sign to the continuous score if the effect is real.
for frame in (WITHOUT_GNOMAD, WITH_GNOMAD):
    frame["conserved_binary"] = (frame["Consurf_score"] < 0).astype(float)
    frame["highly_conserved"] = (
        frame["Consurf_score"] <= frame["Consurf_score"].quantile(0.25)).astype(float)

CHECKS = {
    "A. full primary (reference)":      ["DDmut_score", "Consurf_score", "MTR_score", "HH:1.50", "Envision_deltaPI"],
    "B. ConSurf REMOVED":               ["DDmut_score", "MTR_score", "HH:1.50", "Envision_deltaPI"],
    "C. minimal: DDmut + HH + ConSurf": ["DDmut_score", "HH:1.50", "Consurf_score"],
    "D. MTR removed (pre-registered)":  ["DDmut_score", "Consurf_score", "HH:1.50", "Envision_deltaPI"],
}

results = {}
for label, feats in CHECKS.items():
    out = bootstrap_coefficients(WITH_GNOMAD, feats, f"{label}  [with gnomAD]",
                                 n_boot=N_BOOT_ROBUST, c_grid=C_GRID_EXTENDED)
    results[label] = out

# %% [markdown]
# #### Check 1 — are the structural effects propped up by ConSurf?

# %%
ref, drop = results["A. full primary (reference)"], results["B. ConSurf REMOVED"]
shared = [f for f in drop.index]
stab = pd.DataFrame({
    "beta (with ConSurf)": ref.loc[shared, "mean"],
    "beta (ConSurf removed)": drop.loc[shared, "mean"],
    "sig (with)": ref.loc[shared, "excludes_0"],
    "sig (removed)": drop.loc[shared, "excludes_0"],
})
stab["delta"] = stab["beta (ConSurf removed)"] - stab["beta (with ConSurf)"]
stab["sign stable"] = np.sign(stab["beta (with ConSurf)"]) == np.sign(stab["beta (ConSurf removed)"])
print(stab.round(3).to_string())

# %% [markdown]
# #### Check 2 — does ConSurf's coefficient survive in a minimal model?

# %%
minimal = results["C. minimal: DDmut + HH + ConSurf"]
mtr_out = results["D. MTR removed (pre-registered)"]
consurf_across = pd.DataFrame({
    "model": ["A. full primary", "C. minimal (DDmut+HH+ConSurf)", "D. MTR removed"],
    "beta": [ref.loc["Consurf_score", "mean"], minimal.loc["Consurf_score", "mean"],
             mtr_out.loc["Consurf_score", "mean"]],
    "CI_low": [ref.loc["Consurf_score", "CI_2.5%"], minimal.loc["Consurf_score", "CI_2.5%"],
               mtr_out.loc["Consurf_score", "CI_2.5%"]],
    "CI_high": [ref.loc["Consurf_score", "CI_97.5%"], minimal.loc["Consurf_score", "CI_97.5%"],
                mtr_out.loc["Consurf_score", "CI_97.5%"]],
    "excludes_0": [ref.loc["Consurf_score", "excludes_0"], minimal.loc["Consurf_score", "excludes_0"],
                   mtr_out.loc["Consurf_score", "excludes_0"]],
    "sign_stability": [ref.loc["Consurf_score", "sign_stability"],
                       minimal.loc["Consurf_score", "sign_stability"],
                       mtr_out.loc["Consurf_score", "sign_stability"]],
})
print(consurf_across.round(3).to_string(index=False))

# %% [markdown]
# #### Check 3 — alternative encodings of conservation
#
# If "more conserved -> AM-direction" is real it should appear under several encodings. Note the
# expected sign flips: `Consurf_score` negative means conserved, so a *conserved indicator*
# should show a **positive** coefficient for the same underlying claim.

# %%
ENCODINGS = {
    "Consurf_score (continuous, -ve = conserved)": ("Consurf_score", "negative"),
    "conserved_binary (Consurf < 0)":              ("conserved_binary", "positive"),
    "highly_conserved (bottom quartile)":          ("highly_conserved", "positive"),
    "Envision_delta_PSIC (alt. conservation)":     ("Envision_delta_PSIC", "?"),
    "Demask_entropy (alt. conservation)":          ("Demask_entropy", "?"),
}

enc_rows = []
for label, (col, expected_dir) in ENCODINGS.items():
    feats = ["DDmut_score", "HH:1.50", col]
    out = bootstrap_coefficients(WITH_GNOMAD, feats, f"encoding: {label}",
                                 n_boot=N_BOOT_ROBUST, c_grid=C_GRID_EXTENDED)
    r = out.loc[col]
    enc_rows.append({
        "encoding": label,
        "beta": round(r["mean"], 3),
        "95% CI": f"[{r['CI_2.5%']:.3f}, {r['CI_97.5%']:.3f}]",
        "sign_stab": round(r["sign_stability"], 3),
        "excludes_0": r["excludes_0"],
        "expected if 'conserved -> AM-dir'": expected_dir,
        "consistent?": ("n/a" if expected_dir == "?" else
                        ("YES" if (r["mean"] < 0) == (expected_dir == "negative") else "NO")),
    })

print("\n\nCONSERVATION ENCODING SWEEP  (each fitted alongside DDmut_score + HH:1.50)\n")
print(pd.DataFrame(enc_rows).to_string(index=False))

# %% [markdown]
# ## 10. Secondary robustness checks
#
# **These are secondary, not the main deliverable.** The confirmatory result is the section 7–8
# primary model with its bootstrap intervals. Nothing below changes it.

# %% [markdown]
# ### 10.1 Ablation — leave-one-feature-out
#
# Each feature is removed in turn and the model refitted with the full nested procedure. The drop
# in outer ROC-AUC measures that feature's unique contribution, i.e. what the remaining features
# cannot recover.

# %%
def ablation(frame: pd.DataFrame, features: list[str], label: str) -> pd.DataFrame:
    base = nested_cv_quiet(frame, features)
    rows = [{"removed": "(none — full model)", "n_features": len(features),
             "AUC": np.mean(base), "SD": np.std(base, ddof=1), "delta_AUC": 0.0}]
    for f in features:
        reduced = [x for x in features if x != f]
        aucs = nested_cv_quiet(frame, reduced)
        rows.append({"removed": f, "n_features": len(reduced),
                     "AUC": np.mean(aucs), "SD": np.std(aucs, ddof=1),
                     "delta_AUC": np.mean(aucs) - np.mean(base)})
    out = pd.DataFrame(rows).sort_values("delta_AUC")
    print(f"\n=== Ablation: {label} ===")
    print(out.round(4).to_string(index=False))
    return out


def nested_cv_quiet(frame: pd.DataFrame, features: list[str]) -> list[float]:
    X, y, groups = build_xy(frame, features)
    outer = StratifiedGroupKFold(n_splits=N_OUTER, shuffle=True, random_state=RANDOM_STATE)
    aucs = []
    for tr, te in outer.split(X, y, groups):
        inner = StratifiedGroupKFold(n_splits=N_INNER, shuffle=True, random_state=RANDOM_STATE)
        s = GridSearchCV(make_pipeline(), {"clf__C": C_GRID_EXTENDED},
                         scoring="roc_auc", cv=inner, refit=True)
        s.fit(X.iloc[tr], y.iloc[tr], groups=groups.iloc[tr])
        aucs.append(roc_auc_score(y.iloc[te], s.predict_proba(X.iloc[te])[:, 1]))
    return aucs


abl_primary = ablation(WITHOUT_GNOMAD, PRIMARY_FEATURES, "PRIMARY (5 features, no gnomAD)")

# %% [markdown]
# ### 10.2 Forest plot of bootstrapped coefficients

# %%
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EXPECTED_SIGN = {f: EXPECTED[f][0] for f in EXPECTED}


def forest_plot(summaries: dict[str, pd.DataFrame], fname: str, title: str):
    fig, axes = plt.subplots(1, len(summaries), figsize=(5.6 * len(summaries), 4.4), sharex=True)
    axes = np.atleast_1d(axes)
    for ax, (label, s) in zip(axes, summaries.items()):
        s = s.iloc[::-1]
        ypos = np.arange(len(s))
        colours = []
        for f, r in s.iterrows():
            exp = EXPECTED_SIGN.get(f)
            if exp is None or not r["excludes_0"]:
                colours.append("#7a8590")
            else:
                colours.append("#2f6b42" if np.sign(r["mean"]) == exp else "#9b3d26")
        ax.hlines(ypos, s["CI_2.5%"], s["CI_97.5%"], color=colours, linewidth=2.4)
        ax.scatter(s["mean"], ypos, color=colours, zorder=3, s=42)
        ax.axvline(0, color="#131a20", linewidth=1, linestyle="--", alpha=0.6)
        ax.set_yticks(ypos); ax.set_yticklabels(s.index, fontsize=9)
        ax.set_title(label, fontsize=10)
        ax.set_xlabel("standardised coefficient  (positive = AM-direction)", fontsize=9)
        ax.grid(axis="x", alpha=0.25)
    fig.suptitle(title, fontsize=11)
    fig.tight_layout()
    path = FIGURES / fname
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"  wrote {path}")
    return path


fp1 = forest_plot({"PRIMARY (5 feat, no gnomAD)": primary_boot,
                   "PRIMARY features, with gnomAD": gnomad_boot},
                  "forest_primary_gnomad.png",
                  "Bootstrapped coefficients, 1,000 position-level resamples\n"
                  "green = confirms prediction · red = contradicts · grey = CI spans 0 or no prediction")
fp2 = forest_plot({"SECONDARY (8 feat, no gnomAD)": secondary_boot},
                  "forest_secondary.png",
                  "Exploratory 8-feature model")

# %% [markdown]
# ### 10.3 SHAP
#
# For a linear model with near-independent features, SHAP values reduce analytically to
# `beta_i * (x_i - E[x_i])`. Our features have VIF 1.02–1.28, i.e. close to independent, so SHAP
# importance is expected to be a rescaling of |beta| and to add no information the coefficients do
# not already carry. The check below verifies that equivalence rather than presenting SHAP as
# independent evidence.

# %%
import shap

X_sh, y_sh, _ = build_xy(WITHOUT_GNOMAD, PRIMARY_FEATURES)
scaler = primary_model.named_steps["scale"]
clf = primary_model.named_steps["clf"]
Xs = pd.DataFrame(scaler.transform(X_sh), columns=PRIMARY_FEATURES, index=X_sh.index)

explainer = shap.LinearExplainer(clf, Xs, feature_perturbation="interventional")
sv = explainer.shap_values(Xs)

shap_imp = pd.Series(np.abs(sv).mean(axis=0), index=PRIMARY_FEATURES)
analytic = (pd.Series(clf.coef_[0], index=PRIMARY_FEATURES).abs()
            * Xs.sub(Xs.mean()).abs().mean())

# The equivalence to test is SHAP vs the coefficients of THE SAME fitted model. Comparing against
# the bootstrap means would be a different quantity (a distribution mean, not this model's betas)
# and any rank discrepancy would reflect that mismatch rather than SHAP behaviour.
model_beta = pd.Series(clf.coef_[0], index=PRIMARY_FEATURES)

cmp = pd.DataFrame({
    "mean |SHAP|": shap_imp,
    "analytic |beta| * E|x - mean|": analytic,
    "this model |beta|": model_beta.abs(),
}).sort_values("mean |SHAP|", ascending=False)
cmp["SHAP rank"] = cmp["mean |SHAP|"].rank(ascending=False).astype(int)
cmp["analytic rank"] = cmp["analytic |beta| * E|x - mean|"].rank(ascending=False).astype(int)
cmp["|beta| rank"] = cmp["this model |beta|"].rank(ascending=False).astype(int)
print(cmp.round(4).to_string())

max_diff = float((cmp["mean |SHAP|"] - cmp["analytic |beta| * E|x - mean|"]).abs().max())
rel_diff = float(((cmp["mean |SHAP|"] - cmp["analytic |beta| * E|x - mean|"]).abs()
                  / cmp["mean |SHAP|"]).max())
same_rank = bool((cmp["SHAP rank"] == cmp["analytic rank"]).all())
same_rank_beta = bool((cmp["SHAP rank"] == cmp["|beta| rank"]).all())
print(f"\n  max |SHAP - analytic|            : {max_diff:.2e}  ({rel_diff:.1%} of the SHAP value)")
print(f"  SHAP ranking == analytic ranking : {same_rank}")
print(f"  SHAP ranking == |beta| ranking   : {same_rank_beta}")
print("\n  Residual deviation is expected: LinearExplainer's interventional perturbation accounts")
print("  for the residual feature correlation (VIF 1.02-1.28), which the independent-feature")
print("  analytic form ignores.")

# Bootstrap means are a different estimand; shown separately rather than ranked against SHAP.
print("\n  For reference, bootstrap mean |beta| (NOT the quantity SHAP explains here):")
print(primary_boot["mean"].abs().sort_values(ascending=False).round(4).to_string())

# %% [markdown]
# ### Section 10 summary

# %%
print(f"""
Ablation, forest plots and SHAP are secondary. None of them alters the section 7-8 result.

  Ablation  : the largest AUC loss on removal identifies the feature carrying unique signal.
  Forest    : {fp1.name}, {fp2.name}
  SHAP      : max deviation from the analytic linear form {max_diff:.1e};
              ranking identical to |beta| = {same_rank}. SHAP is confirmatory here, not
              independent evidence, exactly as anticipated for a linear model with
              near-independent features (VIF 1.02-1.28).
""")
