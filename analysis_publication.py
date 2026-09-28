# %% [markdown]
# # Biophysical determinants of AlphaMissense/ESM1b discordance in ABCA4
#
# This is the analysis record. Methods come first and confirmatory results come before
# exploratory ones, with the pre-registered plan, provenance and limitations stated in full.
#
# All analytical logic is imported from `abca4_core.py`, which is shared with the two teaching
# editions of this notebook. `test_equivalence.py` verifies that all three editions produce
# identical headline numbers and exits non-zero if they diverge.
#
# ---
#
# ## Summary
#
# AlphaMissense and ESM1b assign discordant binary classifications to 27.9% of the 2,648 labelled
# ABCA4 missense variants in this dataset at their published thresholds. We model the
# **direction** of that discordance from biophysical features, using L2-regularised logistic
# regression with residue-grouped cross-validation. On supervisor instruction, VUS are excluded
# throughout and the Cornelis et al. classifications are included (2026-09-24), AlphaMissense
# scores come from DeepMind's proteome-wide release, and AlphaMissense is applied as a strict
# cutoff at 0.564 with its ambiguous band kept (2026-09-28).
#
# | | |
# |---|---|
# | Primary cohort | **237** variants at 190 residue positions; 40 AM-direction at 28 positions (EPV 5.6) |
# | Cross-validated ROC-AUC | **0.753 ± 0.106** |
# | Held-out calls at 0.5 | balanced accuracy 0.70 [0.60, 0.78], MCC 0.32 [0.15, 0.46]; average precision 0.48 ± 0.16 against a prevalence of 0.17 (§5.4) |
# | Ablation *(declared)* | removing `DDmut_score` lowers ROC-AUC by 0.18, in all five folds; no other feature makes a detectable contribution (§6.5) |
# | Permutation null | 0.509 ± 0.096; **p < 0.005** (0/200 shuffles reached the observed value, so this is the resolution floor) |
# | **Confirmed** *(pre-registered, CI excludes 0)* | destabilisation favours the AlphaMissense direction |
# | **Not confirmed** | burial and both evolutionary predictions |
# | **Robustness** *(pre-registered)* | the confirmed sign survives five ESM1b thresholds, a group-5 substitution, stronger shrinkage and a Firth fit (§6.7–6.9), and holds on the band-excluded cohort (§6.13) |
#
# > **The response variable is the direction of disagreement, not pathogenicity.** This analysis
# > does not predict whether variants are disease-causing and cannot adjudicate which predictor
# > is correct; no experimental ground truth exists for ABCA4.
#
# > ### Two limitations that qualify every result below
# >
# > 1. The original pre-registration cannot be independently verified. Version control was
# > initialised only after the first analysis was complete, and the sign correction of 2026-09-17
# > was made on documentary grounds after at least one coefficient had been seen. Every design
# > change from 2026-09-21 on was committed before it ran, but the predictions themselves predate
# > that record. A reader requiring verifiable pre-registration should treat the confirmatory
# > results as exploratory.
# >
# > 2. The primary result may be partly circular. The confirmed feature, `DDmut_score`, is
# > structure-derived, and AlphaMissense conditions on predicted structure. The association between
# > structural features and the AlphaMissense direction is therefore partly expected from the
# > predictor's architecture, and this design cannot separate that from a genuine property of
# > the variants (quantified in §6.6).

# %% [markdown]
# ## 1. Methods
#
# ### 1.1 Pre-specified settings
#
# Recorded in `analysis_plan.md`, with the date of each change. Not re-derived here.
#
# | Setting | Value | Source |
# |---|---|---|
# | AlphaMissense pathogenic | ≥ 0.564 | Cheng et al. 2023; threshold for 90% precision on ClinVar |
# | ESM1b pathogenic | ≤ −7.5 | Brandes et al. 2023; TPR 81% / TNR 82% |
# | Excluded sources | COSMIC | somatic cancer biology, not germline Stargardt disease |
# | VUS | excluded from every cohort | no reliable label, so no frame of reference for which tool is right (supervisor, 2026-09-24) |
# | AlphaMissense scores | DeepMind's proteome-wide release, ABCA4 rows | supervisor, 2026-09-28; replaces the per-protein web export, same scores plus position 1 |
# | AlphaMissense ambiguous band | 0.34–0.564 kept, on the not-pathogenic side | strict cutoff on supervisor instruction (2026-09-28); excluded from 2026-09-17 because the authors state calibration is unreliable in 0.2–0.8 |
# | Random seed | 42 | fixed throughout |
# | Predictor scores as features | **prohibited** | they define the outcome |
#
# Cornelis et al. was excluded until 2026-09-24 and is now included, on supervisor instruction,
# as expert-curated classifications. The redefinition, and the design changes that follow from
# it, were committed before any model was fitted to the new cohort (see the 2026-09-24 cohort
# redefinition entry in `analysis_plan.md`).
#
# The two changes of 2026-09-28 were also committed before they ran. The new AlphaMissense source
# changes no modelled variant. Keeping the ambiguous band grows the primary cohort from 131 to 237,
# all of the additions ESM-direction. The earlier 131-variant cohort is kept as a declared
# comparison (§6.13). This cohort was changed after results on the old one had been presented,
# on the supervisor's instruction and not because of any result.
#
# ### 1.2 Feature selection
#
# Selection has five stages, and the response variable is never consulted at any of them.
#
# 1. **Eligibility**: drop metadata and both predictor scores (asserted in code).
# 2. **Redundancy**: drop duplicates at |r| ≥ 0.99, then eliminate by VIF at 5.0, one at a time.
# 3. **Mechanism assignment**: map the survivors to eight pre-declared biological groups.
# 4. **Representative selection**: keep one per group, by a preference order fixed in advance.
# 5. **Budget**: drop whole groups in reverse priority until the budget is met.
#
# VIF is computed as 1/(1−R²) by regression rather than from the inverse correlation matrix: the
# feature set contains exact linear dependencies (`Envision_deltaWeight` = `AA2_weight` −
# `AA1_weight`) that the matrix shortcut returns as large negative values instead of diverging,
# and which pairwise correlation cannot detect when no single pair exceeds the cutoff.
#
# ### 1.3 Sample size and the feature budget
#
# The binding constraint is the minority class in the arm used for selection: **40 AM-direction
# variants at 28 distinct residue positions**. Because most features are position-level and
# identical across substitutions at a residue, the independent-unit count is 28, not 40. With five
# features that is **EPV 5.6**, below the ten events per variable this plan cited before the counts
# were known (Peduzzi et al. 1996; Riley et al., doi:10.1002/sim.7992).
#
# The five-feature budget is kept regardless. Meeting EPV 10 would allow at most two features
# (three gives 9.3), and under the pre-declared priority order that drops group 4, burial, one of the two findings confirmed on
# the superseded cohort: a feature would be dropped because of what it had shown. The shortfall is
# stated as a limitation (§7) and checked by two pre-registered sensitivities that reduce
# small-sample distortion without dropping a feature: stronger shrinkage and a Firth fit (§6.9).
#
# A secondary 8-feature model (EPV 3.5) is reported as **exploratory only**.
#
# ### 1.4 Validation
#
# - **Grouped splitting** by residue position, in cross-validation and the bootstrap alike
# - **Standardisation inside the pipeline**, refitted within every training fold
# - **Nested cross-validation**: outer 5-fold for performance, inner 3-fold to select C
# - **Bootstrap**: 1,000 resamples of *positions*, with C re-selected inside each
# - **Permutation null**: 200 position-level label shuffles
# - **Held-out metrics**: each variant's out-of-fold probability, called AM-direction at ≥ 0.5,
#   pooled over the five test folds (§5.4)

# %%
import json
import warnings

import numpy as np
import pandas as pd

from sklearn.exceptions import ConvergenceWarning

# Scoped deliberately. A bare filterwarnings("ignore") also hides RuntimeWarnings from the
# core — including the one raised when bootstrap resamples are discarded — and this is the
# edition where a hidden numerical problem matters most. lbfgs not converging at the
# weakly-penalised end of the C grid is expected and uninformative; nothing else is.
warnings.filterwarnings("ignore", category=ConvergenceWarning)

import abca4_core as core

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 60)

# %% [markdown]
# ## 2. Provenance
#
# Environment and input checksums are recorded by the notebook itself, so a re-run against
# different inputs or a different environment is detectable rather than silent.

# %%
from pathlib import Path

PATHS = {
    "ESM1b-P78363.csv": Path("ESM1b-P78363.csv"),
    "AlphaMissense_aa_substitutions_P78363.tsv": Path("AlphaMissense_aa_substitutions_P78363.tsv"),
    "ABCA4_mutations_annotated_with_features.csv": Path("ABCA4_mutations_annotated_with_features.csv"),
}
env = core.environment_record(PATHS)

print(f"Python {env['python']}  |  {env['platform']}")
print(f"numpy {env['numpy']}  pandas {env['pandas']}  scipy {env['scipy']}  sklearn {env['sklearn']}")
print(f"RANDOM_STATE = {env['random_state']}\n")
print("Input checksums (SHA-256):")
for name, digest in env["checksums"].items():
    print(f"  {name:<45} {digest[:16]}…")

# %% [markdown]
# **Provenance not recoverable from the files themselves** and recorded here as explicitly
# unavailable: ClinVar release, gnomAD version, and the tool versions that generated the
# biophysical feature columns. AlphaMissense scores are the ABCA4 rows of DeepMind's
# proteome-wide release (`AlphaMissense_aa_substitutions.tsv`); the extract's header records the
# SHA-256 of the full file, and `analysis_plan.md` has the rest. The checksums pin exact file
# contents, which is the reproducibility-critical part; the version strings would add context only.

# %% [markdown]
# ## 3. Cohort construction

# %%
raw = core.load_inputs(".")
cohorts = core.build_cohorts(raw)
c = cohorts["counts"]
cb = cohorts["counts_band_excluded"]          # the earlier definition, kept as a comparison

print(f"""Cohort flow

  {c['annotated']:>6,}   variants with biophysical features
      -{c['annotated'] - c['dual_scored']:<4}  missing a score from either tool
  {c['dual_scored']:>6,}   scored by both predictors
    -{c['dual_scored'] - c['after_source_exclusion']:<5}  COSMIC (somatic)
    -{c['after_source_exclusion'] - c['analysis_cohort']:<5}  VUS (no reliable label)
  {c['analysis_cohort']:>6,}   analysis cohort
      |     apply published thresholds
  {c['discordant']:>6,}   DISCORDANT   ({c['analysis_cohort'] - c['discordant']:,} concordant, discarded)
            {c['ambiguous_band']} of them score 0.34-0.564, AlphaMissense's ambiguous band. Kept:
            a strict 0.564 cutoff counts them as not pathogenic (supervisor, 2026-09-28)
  {c['with_gnomad']:>6,}   with gnomAD
     -{c['with_gnomad'] - c['primary']:<5}  gnomAD-sourced
  {c['primary']:>6,}   PRIMARY COHORT

  Primary: {c['primary_am_direction']} AM-direction, {c['primary_esm_direction']} ESM-direction  ({c['primary_esm_direction']/c['primary_am_direction']:.1f}:1)
           {c['primary_positions']} distinct residue positions
           {c['primary_am_positions']} carry an AM-direction variant  <- sets the feature budget

  Comparison cohort, ambiguous band excluded as before 2026-09-28:
           {cb['primary']} without gnomAD ({cb['primary_am_direction']} AM / {cb['primary_esm_direction']} ESM, {cb['primary_positions']} positions), {cb['with_gnomad']} with gnomAD
""")

sel_cohort = cohorts["selection"]
_dirs = sel_cohort.groupby("position")["direction"].nunique()
_mixed = sel_cohort[sel_cohort["position"].isin(_dirs[_dirs > 1].index)]
print(f"Positions holding variants of both directions: {int((_dirs > 1).sum())} of {len(_dirs)}"
      + (f"  ({', '.join(_mixed.sort_values('position')['key'])})" if len(_mixed) else "") + "\n")
print("Clinical label composition of the primary cohort, by direction:")
print(pd.crosstab(sel_cohort["direction"], sel_cohort["Significance"], margins=True).to_string())
_path = sel_cohort.groupby("direction")["Significance"].apply(lambda s: (s == "Pathogenic").mean())
print(f"""
  Labelled pathogenic: {_path['ESM_direction']:.1%} of ESM-direction variants and
  {_path['AM_direction']:.1%} of AM-direction variants. The outcome is still the direction of
  disagreement, but in this cohort an ESM-direction variant is mostly a labelled-pathogenic
  variant that AlphaMissense calls benign, and an AM-direction variant one that ESM1b calls
  benign. The labels define the cohort; they do not enter the response.""")

# %% [markdown]
# ## 4. Feature selection

# %%
sel = core.select_features(sel_cohort)

print(f"{sel['eligible']} eligible -> {sel['after_dedup']} after |r| >= {core.CORR_CUTOFF} "
      f"-> {sel['after_vif']} after VIF <= {core.VIF_CUTOFF} -> {len(sel['representatives'])} representatives\n")
print("Mechanism representatives, in pre-declared priority order:")
for g in sorted(sel["representatives"]):
    tier = "PRIMARY" if sel["representatives"][g] in sel["primary"] else "secondary"
    print(f"  {g}. {core.GROUP_NAMES[g]:<36} {sel['representatives'][g]:<22} [{tier}]")

print(f"\nPRIMARY   ({len(sel['primary'])}): {', '.join(sel['primary'])}")
print(f"SECONDARY ({len(sel['secondary'])}): {', '.join(sel['secondary'])}")

vif_final = core.vif_series(sel_cohort[sel["secondary"]].apply(pd.to_numeric, errors="coerce"))
print(f"\nVIF of the retained features: {vif_final.min():.2f} to {vif_final.max():.2f}, "
      "so they are close to independent.")

# %% [markdown]
# ### Pre-registered predictions
#
# Derived from model architecture and ABCA4 biology. Positive coefficients indicate the
# AlphaMissense direction.
#
# > The sign conventions were checked against primary sources. `DDmut_score`: negative = destabilising
# > (Zhou et al. 2023). `Consurf_score`: negative = more conserved (ConSurf documentation).
# > `MTR_score`: high = more tolerant. The prediction table was originally written assuming the
# > opposite for the first two and was corrected on documentary grounds on 2026-09-17, after at
# > least one coefficient had been seen (`analysis_plan.md`, "Audit corrections"). The correction
# > moves one verdict in the analysis's favour, `DDmut_score` from contradicted to confirmed, and
# > none against it. `Consurf_score`'s point estimate agrees with the originally tabulated sign
# > and opposes the corrected one, but its interval spans zero, as does `MTR_score`'s.
#
# | Feature | Biological prediction | Expected β |
# |---|---|---|
# | `DDmut_score` | destabilisation → AM-direction | **−** |
# | `Consurf_score` | conservation → ESM-direction | **+** |
# | `MTR_score` | constraint → ESM-direction | **+** |
# | `HH:1.50` | burial → AM-direction | **+** |
# | `Envision_deltaPI` | — | **n/a**. The group's predicted sign was justified by "severity", but the feature is a signed difference that measures the direction of change, so no valid prediction attaches to it |

# %% [markdown]
# ## 5. Confirmatory results
#
# ### 5.1 Model performance

# %%
import matplotlib.pyplot as plt
from IPython.display import display

cv = core.nested_cv(sel_cohort, sel["primary"])
print(f"PRIMARY (5 features), nested grouped CV, outer {core.N_OUTER}-fold / inner {core.N_INNER}-fold\n")
print(f"  outer ROC-AUC : {cv['mean']:.3f} +/- {cv['sd']:.3f}")
print(f"  per fold      : {[round(a, 3) for a in cv['aucs']]}")
print(f"  C selected    : {dict(pd.Series(cv['chosen_C']).value_counts().sort_index())}")

cv2 = core.nested_cv(sel_cohort, sel["secondary"])
print(f"\nSECONDARY (8 features, exploratory)\n")
print(f"  outer ROC-AUC : {cv2['mean']:.3f} +/- {cv2['sd']:.3f}")
print(f"\n  Against the 5-feature model: {cv2['mean'] - cv['mean']:+.3f} ROC-AUC, with "
      f"{cv2['sd'] / cv['sd']:.1f}x its fold-to-fold SD, at EPV "
      f"{c['primary_am_positions'] / len(sel['secondary']):.1f}. Exploratory only.")

# %% [markdown]
# ### 5.2 Coefficients and their intervals
#
# 1,000 bootstrap resamples of residue positions, with C re-selected inside each.

# %%
boot = core.bootstrap_coefficients(sel_cohort, sel["primary"])
print(f"  resamples used: {boot.attrs['n_success']:,} of {core.N_BOOT:,}")

EXPECTED = {"DDmut_score": (-1, "destabilisation -> AM-direction"),
            "Consurf_score": (+1, "conservation -> ESM-direction"),
            "MTR_score": (+1, "constraint -> ESM-direction"),
            "HH:1.50": (+1, "burial -> AM-direction"),
            "Envision_deltaPI": (None, "no valid prediction (see methods)")}
# The signs here and the declared ones in the core must be the same predictions.
assert {f: s for f, (s, _) in EXPECTED.items() if s is not None} == core.PREDICTED_SIGN

VERDICT = core.verdicts(boot)      # one verdict rule, kept in the core
rows = []
for f, r in boot.iterrows():
    rows.append({"feature": f, "beta": round(r["mean"], 3),
                 "95% CI": f"[{r['CI_2.5%']:.3f}, {r['CI_97.5%']:.3f}]",
                 "sign stab.": round(r["sign_stability"], 3),
                 "expected": {1: "+", -1: "-", None: "?"}[EXPECTED[f][0]],
                 "verdict": VERDICT[f]})
print(pd.DataFrame(rows).to_string(index=False))
for label, key in [("Confirmed (interval excludes zero on the predicted side)", "CONFIRMED"),
                   ("Contradicted (interval excludes zero on the other side)", "CONTRADICTED"),
                   ("Not confirmed (interval spans zero)", "not confirmed")]:
    print(f"\n  {label}: {', '.join(f for f, v in VERDICT.items() if v == key) or 'none'}")

# %% [markdown]
# ### 5.3 Permutation null
#
# This tests the procedure itself. Feature selection ran once, outside the cross-validation
# loop. It never saw the outcome, so any leakage is bounded, but it isn't provably zero. So we
# measure it instead: shuffle the labels at position level and rerun everything.

# %%
perm = core.permutation_null(sel_cohort, sel["primary"])
z = (perm["observed"] - perm["null_mean"]) / perm["null_sd"]
print(f"{perm['n_perm']} position-level label shuffles, C fixed at {core.PERM_C}\n")
print(f"  observed ROC-AUC     : {perm['observed']:.3f}")
print(f"  null mean +/- SD     : {perm['null_mean']:.3f} +/- {perm['null_sd']:.3f}")
print(f"  null maximum         : {perm['null_max']:.3f}")
print(f"  nulls >= observed    : {perm['n_exceed']} of {perm['n_perm']}")
# With n shuffles the smallest attainable p is 1/(n+1). When no shuffle reaches the observed
# value the result sits at that floor, so the p is a bound and reporting it as a point
# estimate overstates the resolution.
_floor = 1 / (perm["n_perm"] + 1)
print("  permutation p-value  : " + (
    f"< {_floor:.4f}  (floor of {perm['n_perm']} shuffles; none reached the observed value)"
    if perm["n_exceed"] == 0 else f"{perm['p_value']:.4f}"))
_centre = ("chance" if abs(perm["null_mean"] - 0.5) <= 0.02
           else "not 0.5, so the procedure itself is not neutral")
_beaten = ("exceeds every shuffle" if perm["n_exceed"] == 0
           else f"is matched or exceeded by {perm['n_exceed']} of {perm['n_perm']} shuffles")
print(f"""
  The null centres on {perm['null_mean']:.3f}: {_centre}. That is the critical check: a null
  above 0.5 would indicate the procedure manufactures signal. The observed value sits
  {z:.1f} SD above the null mean and {_beaten}.
""")

# %% [markdown]
# ### 5.4 Held-out performance beyond ROC-AUC
#
# Every variant gets one held-out probability, from the fold model that never saw its position.
# A variant is called AlphaMissense-only when that probability is at least `HELDOUT_THRESHOLD`
# (0.5). With balanced class weights this is the sign of the class-balanced log-odds, not a
# calibrated probability. The threshold metrics use confusion counts pooled over the five test
# folds. ROC-AUC and average precision are the mean ± SD over folds, because each fold model
# chose its own `C`. Intervals resample positions of the held-out predictions without refitting,
# so they cover test-set sampling only. Precision, F1 and average precision depend on how rare
# AlphaMissense-only variants are, so their chance level is the prevalence.

# %%
held = core.heldout_metrics(sel_cohort, cv)
k = held["counts"]
print(f"Held-out calls at probability >= {held['threshold']}, pooled over {core.N_OUTER} test folds\n")
print("                      called AM-only   called ESM-only")
print(f"  AM-direction        {k['TP']:>10}        {k['FN']:>10}")
print(f"  ESM-direction       {k['FP']:>10}        {k['TN']:>10}\n")
print(held["table"].round(3).to_string())
print(f"""
  ROC-AUC            {held['roc_auc_mean']:.3f} +/- {held['roc_auc_sd']:.3f}   (chance 0.5)
  average precision  {held['pr_auc_mean']:.3f} +/- {held['pr_auc_sd']:.3f}   (chance = prevalence, {held['prevalence']:.3f})""")

# %% [markdown]
# ### 5.5 SHAP values on held-out variants
#
# SHAP values from the five fold models, each on its own test variants, with its training fold
# as background. For a linear model a SHAP value is the coefficient times the standardised
# feature value, so it is computed directly and checked against `shap.LinearExplainer`. It
# restates the fitted model and adds no evidence beyond the coefficients. Each row carries its
# bootstrap verdict from §5.2, and no direction is claimed for a feature whose interval spans
# zero. `DDmut_score`, `Consurf_score` and `MTR_score` are flipped for display, so red means
# more destabilising, more conserved and more constrained. The whole-cohort fit is not used.

# %%
shap_res = core.shap_heldout(sel_cohort, sel["primary"], cv)
print(f"Largest difference from shap.LinearExplainer: "
      f"{core.shap_check(sel_cohort, sel['primary'], cv):.1e}\n")
print("Mean |SHAP| (log-odds), held-out variants:")
print(shap_res["mean_abs"].sort_values(ascending=False).round(3).to_string())
fig_s, path_s = core.shap_beeswarm(
    shap_res, VERDICT, "Held-out SHAP values, five fold models",
    Path("figures") / "shap_heldout.png")
display(fig_s)
plt.close(fig_s)
print(f"  wrote {path_s}")

# %% [markdown]
# At 0.5 the fold models find 27 of the 40 AM-direction variants (sensitivity 0.68) and leave 143
# of the 197 ESM-direction variants alone (specificity 0.73). Balanced accuracy (0.70) and MCC
# (0.32) have intervals clear of chance. Precision is low, 0.33: two in three AM-direction calls
# are wrong. That is expected when one variant in six is AM-direction, and it is still twice the
# prevalence. Average precision, 0.48 ± 0.16 against 0.17, says the same in ranking terms.
#
# In the SHAP plot `DDmut_score` dominates, with a mean |SHAP| of 0.63 log-odds against 0.18 for
# the next feature. More destabilising variants are pushed towards the AlphaMissense direction,
# which is the confirmed prediction. The other four rows carry no confirmed direction and none is
# read from them.

# %% [markdown]
# ## 6. Robustness
#
# Each subsection tests whether a specific result survives a change of specification. They are
# all exploratory, since none was pre-registered as a confirmatory test.

# %%
WITH_GNOMAD = cohorts["with_gnomad"]

# --- 6.1 gnomAD inclusion -------------------------------------------------------------
boot_g = core.bootstrap_coefficients(WITH_GNOMAD, sel["primary"])
cv_g = core.nested_cv(WITH_GNOMAD, sel["primary"])

cmp_g = pd.DataFrame({
    "beta (no gnomAD)": boot["mean"].round(3),
    "beta (with gnomAD)": boot_g["mean"].round(3),
    "sig (no gnomAD)": boot["excludes_0"],
    "sig (with gnomAD)": boot_g["excludes_0"],
})
cmp_g["SIGN FLIP"] = np.sign(cmp_g["beta (no gnomAD)"]) != np.sign(cmp_g["beta (with gnomAD)"])
print("6.1 gnomAD inclusion: identical specification, both arms\n")
print(cmp_g.to_string())
print(f"\n  AUC: {cv['mean']:.3f} without gnomAD, {cv_g['mean']:.3f} with.")

# %% [markdown]
# **Figure 1.** The same comparison as a forest plot. Points are bootstrap means, bars 95%
# intervals, the dashed line zero. Colour is the verdict against the pre-registered prediction:
# green confirms, red contradicts, grey means the interval spans zero or no prediction was made.

# %%
fig1, path1 = core.forest_plot(
    {"PRIMARY (5 features, no gnomAD)": boot, "PRIMARY features, with gnomAD": boot_g},
    {f: v[0] for f, v in EXPECTED.items()},
    "Bootstrapped coefficients, 1,000 position-level resamples\n"
    "green = confirms prediction \u00b7 red = contradicts \u00b7 grey = CI spans 0 or no prediction",
    Path("figures") / "forest_primary_gnomad.png")
display(fig1)
plt.close(fig1)
print(f"  wrote {path1}")

_rates = cohorts["merged"].groupby("Source")["am_pathogenic"].mean()
_flips = list(cmp_g.index[cmp_g["SIGN FLIP"]])
print(f"  Sign flips: {len(_flips)}{' (' + ', '.join(_flips) + ')' if _flips else ''}")
_flip_line = ("No coefficient changes sign between the two arms." if not _flips else
              "Those coefficients change sign between the arms, so the feature-direction\n"
              "  relationship is not the same in both.")
print(f"""
  gnomAD inclusion changes WHICH variants become discordant: AlphaMissense calls
  {_rates['gnomAD']:.1%} of gnomAD variants pathogenic against {_rates['LOVD']:.1%} of LOVD variants.
  {_flip_line}
""")

# %%
# --- 6.2 the conservation result ------------------------------------------------------
print("6.2 Is the conservation result a specification artefact?\n")

CHECKS = {
    "full primary (reference)": sel["primary"],
    "ConSurf removed": [f for f in sel["primary"] if f != "Consurf_score"],
    "minimal: DDmut + HH + ConSurf": ["DDmut_score", "HH:1.50", "Consurf_score"],
    "MTR removed (pre-registered)": [f for f in sel["primary"] if f != "MTR_score"],
}
results = {k: core.bootstrap_coefficients(WITH_GNOMAD, v, n_boot=core.N_BOOT_ROBUST)
           for k, v in CHECKS.items()}

ref, drop = results["full primary (reference)"], results["ConSurf removed"]
shared = list(drop.index)
print("  Do the structural effects depend on ConSurf?\n")
print(pd.DataFrame({
    "beta (with ConSurf)": ref.loc[shared, "mean"].round(3),
    "beta (removed)": drop.loc[shared, "mean"].round(3),
    "sig (with)": ref.loc[shared, "excludes_0"],
    "sig (removed)": drop.loc[shared, "excludes_0"],
}).to_string())

print("\n  Does ConSurf survive in reduced models?\n")
print(pd.DataFrame([{
    "model": k,
    "beta": round(v.loc["Consurf_score", "mean"], 3),
    "95% CI": f"[{v.loc['Consurf_score', 'CI_2.5%']:.3f}, {v.loc['Consurf_score', 'CI_97.5%']:.3f}]",
    "excludes_0": v.loc["Consurf_score", "excludes_0"],
} for k, v in results.items() if "Consurf_score" in v.index]).to_string(index=False))

# %%
# --- 6.3 alternative encodings of conservation ----------------------------------------
SENS = WITH_GNOMAD.copy()
SENS["conserved_binary"] = (SENS["Consurf_score"] < 0).astype(float)
SENS["highly_conserved"] = (SENS["Consurf_score"] <= SENS["Consurf_score"].quantile(0.25)).astype(float)

ENCODINGS = {
    "Consurf_score (continuous, -ve = conserved)": ("Consurf_score", "negative"),
    "conserved indicator (Consurf < 0)": ("conserved_binary", "positive"),
    "highly conserved (bottom quartile)": ("highly_conserved", "positive"),
    "Demask_entropy (independent tool)": ("Demask_entropy", "?"),
    "Envision_delta_PSIC": ("Envision_delta_PSIC", "?"),
}
enc_rows = []
for label, (col, direction) in ENCODINGS.items():
    out = core.bootstrap_coefficients(SENS, ["DDmut_score", "HH:1.50", col],
                                      n_boot=core.N_BOOT_ROBUST)
    r = out.loc[col]
    enc_rows.append({"encoding": label, "beta": round(r["mean"], 3),
                     "95% CI": f"[{r['CI_2.5%']:.3f}, {r['CI_97.5%']:.3f}]",
                     "excludes_0": r["excludes_0"],
                     "consistent?": "n/a" if direction == "?" else
                                    ("yes" if (r["mean"] < 0) == (direction == "negative") else "no")})

print("6.3 Alternative encodings of conservation\n")
enc = pd.DataFrame(enc_rows)
print(enc.to_string(index=False))
# "consistent?" asks whether an encoding points the same way as the continuous score once its
# orientation is accounted for: conserved = negative ConSurf, but = 1 on the indicators.
_judged = enc[enc["consistent?"] != "n/a"]
_agree = _judged["consistent?"].nunique() == 1
print(f"""
  Validity check: because negative ConSurf means conserved, a conserved INDICATOR must carry
  the opposite sign to the continuous score for the same underlying claim. Across the
  {len(_judged)} ConSurf encodings they {'do: all point the same way' if _agree else 'do NOT all point the same way'}.
  {int(enc['excludes_0'].sum())} of {len(enc)} encodings have an interval excluding zero. In the primary arm,
  Consurf_score is {VERDICT['Consurf_score']}.
""")

# %%
# --- 6.4 signed vs absolute delta-pI --------------------------------------------------
SENS2 = sel_cohort.copy()
SENS2["abs_deltaPI"] = SENS2["Envision_deltaPI"].abs()
BASE = ["DDmut_score", "Consurf_score", "MTR_score", "HH:1.50"]
joint = core.bootstrap_coefficients(SENS2, BASE + ["Envision_deltaPI", "abs_deltaPI"],
                                    n_boot=core.N_BOOT_ROBUST)

print("6.4 Signed versus absolute delta-pI: both terms fitted jointly\n")
print(joint.loc[["Envision_deltaPI", "abs_deltaPI"]].round(3).to_string())
_signed, _absolute = (bool(joint.loc[k, "excludes_0"]) for k in ("Envision_deltaPI", "abs_deltaPI"))
_reading = {
    (True, False): "only the signed term's interval excludes zero: the association is with the\n"
                   "  DIRECTION of the isoelectric-point shift, not its magnitude.",
    (False, True): "only the absolute term's interval excludes zero: the association is with the\n"
                   "  MAGNITUDE of the isoelectric-point shift, not its direction.",
    (True, True): "both intervals exclude zero: direction and magnitude each carry signal.",
    (False, False): "neither interval excludes zero, so this cohort cannot say whether the\n"
                    "  isoelectric-point shift matters by direction or by magnitude.",
}[(_signed, _absolute)]
print(f"""
  Fitted jointly, {_reading}

  A separate-models comparison does not identify this, and an earlier argument from the low
  correlation between the two encodings was withdrawn: corr(x, |x|) is near zero by algebra
  for any near-symmetric variable.
""")

# %%
# --- 6.5 ablation ---------------------------------------------------------------------
# Declared with its rule in the amendment of 2026-09-28. The reduced models are tested on the
# primary model's own five folds, so each feature's change is a paired, per-fold comparison.
abl = core.ablation(sel_cohort, sel["primary"], cv)
print("6.5 Ablation: leave one feature out, same five outer folds as the primary model\n")
print(abl[["AUC", "delta_AUC", "delta_SD", "folds_lower", "delta_AP", "verdict"]]
      .sort_values("delta_AUC").round(4).to_string())
print("\n  C chosen by each reduced model, fold by fold:")
for f, r in abl.iterrows():
    print(f"    without {f:<18} {r['chosen_C']}")
_costs = list(abl.index[abl["verdict"] == "costs discrimination"])
print(f"""
  Rule, declared before the per-fold changes were looked at: removal costs discrimination if the
  mean change is -0.02 or lower and the change is below zero in at least 4 of the 5 folds.
  Costs discrimination: {', '.join(_costs) or 'none'}. The SD is descriptive; the five training
  sets overlap, so it is not the basis of a test.
""")

# %% [markdown]
# Only `DDmut_score` costs discrimination under the declared rule. Removing it lowers ROC-AUC by
# 0.181 on average, and in all five folds. Without `HH:1.50` or `MTR_score` the ROC-AUC is lower
# in four and three folds, but by only 0.002 and 0.003 on average, well inside the fold-to-fold
# spread, so neither shows a detectable contribution. Removing `Consurf_score` or
# `Envision_deltaPI` raises ROC-AUC slightly. Ablation measures what each chosen feature adds;
# none of the features was chosen by it.

# %% [markdown]
# ### 6.6 Circularity: is the confirmed result a property of the variants or of AlphaMissense?
#
# The outcome is partly defined by AlphaMissense, and the confirmed feature, like burial, is
# structure-derived while AlphaMissense conditions on predicted structure. The confirmed result
# may therefore restate the predictor's architecture.
#
# The direction of disagreement can only be driven by features that move the two predictors
# **differently**. A feature explaining both equally contributes nothing directional, however
# strongly it correlates with either. So the diagnostic quantity is the asymmetry
#
# $$\text{asymmetry} = R^2(\text{AlphaMissense} \sim X) - R^2(\text{ESM1b} \sim X)$$
#
# with both scores oriented so that higher means more pathogenic. It is computed on every
# dual-scored variant with complete features, including the concordant ones, so it is not
# conditioned on the outcome being modelled. Positions are resampled as elsewhere.

# %%
circ = core.circularity_asymmetry(cohorts["merged"], sel["primary"])
print(f"{circ.attrs['n_variants']:,} dual-scored variants at "
      f"{circ.attrs['n_positions']:,} positions, {core.N_BOOT:,} position-level resamples\n")
show = circ.copy()
show["main_model"] = [VERDICT.get(i, "") for i in show.index]      # VERDICT from §5.2
print(show.round(4).to_string())

_judged = [f for f in sel["primary"] if VERDICT[f] != "no prediction"]
_mismatch = [f for f in _judged if (VERDICT[f] == "CONFIRMED") != bool(circ.loc[f, "excludes_0"])]
if _mismatch:
    _match_line = "Confirmation and asymmetry do not line up exactly. Out of step: " + "; ".join(
        f"{f} ({VERDICT[f]}; asymmetry interval "
        f"{'excludes' if circ.loc[f, 'excludes_0'] else 'spans'} zero)" for f in _mismatch) + "."
else:
    _match_line = ("Every feature the model confirmed has an asymmetry interval excluding zero, and\n"
                   "  every feature it did not confirm has one spanning zero: the correspondence is exact.")
_pair, _cs, _mtr = (circ.loc[k] for k in ("structural_pair", "Consurf_score", "MTR_score"))
_largest = circ.loc[sel["primary"], ["r2_am", "r2_esm"]].min(axis=1).idxmax() == "Consurf_score"
_cs_line = (f"Consurf_score explains {_cs['r2_am']:.0%} of AlphaMissense's variance and "
            f"{_cs['r2_esm']:.0%} of ESM1b's{', the largest single-feature R^2 here,' if _largest else ''}"
            + (" and its asymmetry interval spans zero, so it contributes nothing to direction.\n"
               "  A model quietly measuring pathogenicity rather than disagreement would be dominated by it."
               if not _cs["excludes_0"] else
               f" and its asymmetry interval excludes zero ({_cs['asymmetry']:+.3f}): conservation\n"
               "  does move the two tools differently."))
_mtr_line = (f"MTR_score, proposed as a route by which population signal could re-enter, explains\n"
             f"  {_mtr['r2_am']:.1%} of AlphaMissense and {_mtr['r2_esm']:.1%} of ESM1b"
             + (": that path is empirically absent." if max(_mtr["r2_am"], _mtr["r2_esm"]) < 0.01 else "."))
print(f"""
  {_match_line}

  The structural pair explains AlphaMissense's own scores {_pair['asymmetry']:.3f}
  [{_pair['CI_2.5%']:.3f}, {_pair['CI_97.5%']:.3f}] better than ESM1b's (R^2 {_pair['r2_am']:.3f} against {_pair['r2_esm']:.3f}).
  AlphaMissense conditions on predicted structure and ESM1b is sequence-only, so structural
  features sit exactly where that architectural difference lives. This does not distinguish
  the two readings below, and no ABCA4 ground truth exists to arbitrate:

    architectural - structural features track AlphaMissense's inputs, so a structural finding
                    restates its design;
    biological    - structure really does drive pathogenicity, AlphaMissense captures it, and
                    ESM1b has a sequence-only blind spot the finding identifies.

  {_cs_line}
  {_mtr_line}
""")

# %% [markdown]
# ### 6.7 Pre-registered sensitivity: the ESM1b threshold
#
# Declared in the analysis plan and not run until after the primary analysis was complete.
# Its design (grid, exclusions, fixed specification and decision rule) was committed to
# version control before it ran, so for this analysis there is a record showing the design
# came before the result.
#
# The published cutoff of −7.5 is the intersection of the pathogenic and benign ESM1b score
# distributions on a cross-gene benchmark; the same criterion applied to ABCA4 alone gives
# −8.5. The grid spans both, and the feature set is held fixed. **Decision rule, declared
# before running:** every sign the primary confirms holds, with its interval excluding zero, at
# all five thresholds. Re-run unchanged on the redefined cohort; the signs under test are read
# from the primary's verdicts rather than carried over from the superseded cohort.

# %%
import sensitivity_esm_threshold
sensitivity_esm_threshold.report()

# %% [markdown]
# The rule is met. `DDmut_score` holds, with its interval excluding zero, at all five thresholds
# (bootstrap means −0.582 to −0.699). Cross-validated discrimination is 0.768 at −7.0, 0.753 at
# the published threshold and lower at the stricter cutoffs (0.688 to 0.719). Burial's interval
# excludes zero only at −9.0; the primary did not confirm it, and a sensitivity cannot promote a
# feature, so that is descriptive only. At every threshold the outcome-blind selection would have
# chosen the same feature set (`same_features` in part 1).
#
# The design recorded a confound: moving the cutoff selects on features that track the ESM1b
# score. It is small here. Across the grid the cohort moves at most 0.13 SD along any feature
# (part 4), which is what makes the result interpretable.
#
# So the confirmed finding holds across this range of thresholds. That does not make it
# independent of the threshold.

# %% [markdown]
# ### 6.8 Pre-registered sensitivity: the group-5 representative
#
# `Envision_deltavolume` is the first preference for mechanism group 5 and was displaced only
# by falling marginally above the VIF cutoff. Here it is substituted back in. Group 5 has no
# valid predicted sign, so this tests nothing about group 5 itself: it asks whether the other
# four coefficients depend on which physicochemical column sits beside them. **Decision rule,
# declared before running:** every sign the primary confirms holds, interval excluding zero,
# under the substitution.

# %%
import sensitivity_envision_substitution
sensitivity_envision_substitution.report()

# %% [markdown]
# The rule is met. With `Envision_deltavolume` in the group-5 slot, `DDmut_score` is
# −0.801 [−1.720, −0.105] against −0.667, the other shared coefficients move by 0.078 or less, and
# discrimination is 0.770 against 0.753. Neither group-5 column's interval excludes zero, so the
# marginal VIF call that put `Envision_deltaPI` in the slot does not determine the result.

# %% [markdown]
# ### 6.9 Pre-registered sensitivities: stronger shrinkage and a Firth fit
#
# Declared with the cohort redefinition and committed before any model was fitted to the
# redefined cohort. At EPV 5.6, small-sample distortion is the obvious threat to the confirmed
# signs, and cutting the feature budget would have dropped a feature because of what it had
# shown. These two analyses address the threat without dropping anything:
#
# - **Sensitivity 3** restricts `C` to `C_GRID_SHRINK` (0.001–0.03), so no resample can choose
#   weaker shrinkage than the analysis has previously relied on.
# - **Sensitivity 4** refits with Firth's penalised likelihood (a Jeffreys prior), unweighted. It
#   removes the first-order small-sample bias of maximum likelihood and has no `C` to choose.
#
# Both refit the primary's 1,000 position resamples, so any difference comes from the estimator
# rather than the draws. **Decision rule, declared before running**, for each feature the primary
# confirms: it *survives* if its sign holds and its interval excludes zero under both; it is
# *attenuated* if the sign holds but either interval spans zero; it is *reversed* if either
# estimate changes sign. A sensitivity cannot promote a feature the primary did not confirm.

# %%
import sensitivity_small_sample
sensitivity_small_sample.report()

# %% [markdown]
# The rule is met. The one confirmed finding, `DDmut_score`, survives both small-sample
# sensitivities, its sign holding and its interval excluding zero under each. Restricted to strong
# shrinkage the coefficient shrinks, as it must (−0.387 [−0.823, −0.041]). Under the Firth fit it
# is larger and its interval lies further from zero (−1.155 [−1.734, −0.600]). No other feature's
# interval excludes zero under either. Discrimination is 0.760 under the restricted grid and 0.764
# under Firth, against 0.753, and every resample converged.
#
# Two things to disclose. First, the whole-cohort grid search chooses `C` = 0.1 on this cohort
# (on the band-excluded cohort it chose 0.003, the bottom of the grid), and the outer folds chose
# values from 0.003 to 10. Every verdict rests on the bootstrap, which re-selects `C` inside each
# resample, and any coefficient size quoted is the bootstrap mean. Second, `Envision_deltaPI`,
# which carries no prediction, changes sign between fits; all its intervals span zero.

# %% [markdown]
# ### 6.10 Exploratory: the spatial distribution of discordance
#
# This analysis is post hoc. It was run after the confirmatory analysis was locked and was not
# pre-registered. It stays out of the confirmatory model, because adding a term after seeing
# this is what pre-registration exists to prevent. At the supervisor's request (2026-09-28) it is
# also added as a sixth feature in a separate, exploratory model, with the design committed
# before it ran. That model gets no verdict and no p-value.
#
# Domain boundaries from UniProt P78363 and per-residue confidence from AlphaFold, both cached
# in `external/` with URL, access date and SHA-256 recorded in `external/provenance.json`.
# Computed by `exploratory_ecd1.py` rather than transcribed.

# %%
import exploratory_ecd1 as ecd1
ecd1.report()

# %% [markdown]
# 23 of the 28 AM-direction positions (82%) lie in ECD1: 44.2% of ECD1 positions against 3.6%
# elsewhere (odds ratio 21.1, Fisher p = 5.5 × 10⁻¹¹). The effect is specific to ECD1 rather than
# to extracellular topology: ECD2, the other large lumenal domain, has an AM-direction variant at
# 2 of its 27 positions (7.4%; ECD1 against ECD2, odds ratio 9.9, p = 0.0008). On the
# band-excluded cohort the shares were 60.5% and 6.9%. The positions added with the band are all
# ESM-direction, which dilutes both.
#
# Added as a sixth feature, ECD1 raises held-out ROC-AUC from 0.753 to 0.908 (paired change
# +0.155 ± 0.066 over the same five folds). That is an upper bound, because ECD1 was chosen after
# seeing every fold's labels. Choosing the region again inside each fold, from training positions
# only, picks ECD1 in all five folds, so the fairer estimate is the same number here. That shows
# ECD1 stands out in any four-fifths of the data. It cannot undo the fact that the region was
# first noticed in these outcomes. The ECD1 coefficient is +1.79 [+1.25, +2.51] under Firth and
# +1.18 [+0.19, +2.47] under L2, both clear of zero.
#
# AlphaFold confidence does not account for it. ECD1 is modestly less confident than ECD2 and the
# nucleotide-binding domains (mean pLDDT 74.3 against 79.2 to 83.4), but adding residue pLDDT to
# the Firth fit moves the ECD1 coefficient only from +1.65 to +1.51. The five-feature model
# ranks variants less well inside ECD1 (ROC-AUC 0.700) than outside it (0.782, on only 5
# AM-direction variants).
#
# Two non-exclusive mechanisms are consistent with it. AlphaMissense crops by 3D distance and
# ESM1b cannot span the sequence separation, which predicts AM-direction enrichment wherever
# function depends on long-range contacts. Separately, if ECD1 is less conserved than the rest of
# the protein (not measured here), ESM1b relaxing there is near-tautological given its
# correlation with ConSurf, but AlphaMissense not relaxing there is not.
#
# This inherits the ambiguity of §6.6 and does not resolve it. Whether AlphaMissense is
# detecting structure a sequence-only model cannot see, or reflecting its own structural
# inputs, is not separable without experimental ground truth for ABCA4.

# %% [markdown]
# ### 6.11 Every selected feature against each tool's score
#
# Requested by the supervisor, and extended by the amendment of 2026-09-28 to every feature the
# selection chooses: the five primary features and the three secondary representatives. Spearman
# ρ with AlphaMissense's score, and with ESM1b's score negated so that higher means more
# pathogenic for both. Computed on the whole analysis cohort,
# not on the discordant variants, where AlphaMissense ≥ 0.564 defines the outcome and the
# correlation would restate it. The non-gnomAD subset is the sensitivity. This is descriptive. It
# can show that AlphaMissense's scores track a feature more closely than ESM1b's do. It cannot
# show that AlphaMissense uses structure.

# %%
corr = core.score_correlations(cohorts["merged"])
corr_ng = core.score_correlations(cohorts["merged"][~cohorts["merged"]["is_gnomad"]])
for label, table in (("Analysis cohort", corr), ("Without gnomAD (sensitivity)", corr_ng)):
    print(f"{label}: {table.attrs['n_variants']:,} variants at {table.attrs['n_positions']:,} "
          f"positions, {core.N_BOOT:,} position resamples\n")
    print(table.round(3).to_string(), "\n")
print("  d_Hbond takes few distinct values and is zero for most variants, so its rho rests on "
      "large blocks of ties.")

# %% [markdown]
# Two supplements follow, with point values only. The first covers every feature that survives
# the VIF step, grouped by mechanism, with the eight representatives marked. The second covers
# the three graph-based signature families (HH, PP and HP) at every distance cutoff. Neither
# carries intervals or claims.

# %%
supp = core.correlation_supplements(cohorts["merged"], sel_cohort)
print(f"{len(supp['survivors'])} features survive VIF (* = representative in the model)\n")
_s = supp["survivors"].assign(feature=lambda d: d["feature"] + np.where(d["representative"], " *", ""))
print(_s[["mechanism", "feature", "rho_am", "rho_esm", "difference"]].round(3).to_string(index=False))
fig_g, path_g = core.graph_signature_plot(supp["graph"], Path("figures") / "graph_signatures.png")
display(fig_g)
plt.close(fig_g)
print(f"  wrote {path_g}")

# %% [markdown]
# Six of the eight features correlate with both tools' scores. `MTR_score` (ρ +0.04 with
# AlphaMissense, 0.00 with ESM1b) and `Envision_deltaPI` (+0.03 and −0.05) barely correlate with
# either. The negative sign expected for `MTR_score` from its convention is not seen. Both stay in
# the model, because selection never looks at how features relate to the two scores; those scores
# define the outcome, so choosing features by them would build the outcome into the choice.
#
# The difference between the tools is clear of zero for five features: `DDmut_score` (−0.090),
# `Consurf_score` (−0.057), `HH:1.50` (+0.057), `Envision_deltaPI` (+0.072) and `MTR_score`
# (+0.040). For the first three the feature tracks AlphaMissense's score more closely than
# ESM1b's, as expected for `DDmut_score` and `HH:1.50`. `d_Hbond`, `IUPRED_score` and
# `Demask_matrix` track the two scores about equally. Without gnomAD, the differences for
# `DDmut_score`, `Consurf_score` and `Envision_deltaPI` hold, `IUPRED_score`'s clears zero
# (+0.080) and `HH:1.50`'s no longer does. This is the pattern of the R² asymmetry in §6.6,
# measured by rank and extended to every selected feature.
#
# In the supplements, 14 of the 50 VIF survivors differ between the tools by more than 0.05 in ρ.
# All 66 graph signatures correlate positively with both scores and more strongly with
# AlphaMissense's at every cutoff (difference 0.04 to 0.10). The HH series rises from 0.39 at
# 1.5 Å to 0.54 at 12 Å, so `HH:1.50`, the one in the model, is the weakest of its family; PP sits
# near 0.58 at every cutoff and HP peaks at 6 Å (0.60). The request named 23 cutoffs and 69
# columns; the file holds 22 cutoffs, 1.5 to 12 Å in 0.5 Å steps, and all 66 columns are shown.

# %% [markdown]
# ### 6.12 Neighbouring residues
#
# Declared in the amendment of 2026-09-28. Cross-validation groups by exact position, so
# residues a few apart can sit on opposite sides of a split, and some features are shared over a
# neighbourhood. Here positions are grouped into blocks of `NEIGHBOUR_BLOCK` (31) residues in
# both loops, at every one of the 31 possible block starts, and the ROC-AUC is averaged.
# Descriptive: the folds differ from the primary's, so the comparison is not paired.

# %%
block_res = core.block_cv(sel_cohort, sel["primary"])
_gap = cv["mean"] - block_res["mean"]
print(f"Grouped by position (primary): ROC-AUC {cv['mean']:.3f}")
print(f"Grouped by {core.NEIGHBOUR_BLOCK}-residue blocks  : mean {block_res['mean']:.3f} over "
      f"{core.NEIGHBOUR_BLOCK} offsets (range {block_res['min']:.3f} to {block_res['max']:.3f})")
print(f"\n  Lower by {_gap:.3f}. Rule: more than 0.05 lower means neighbouring residues may "
      f"inflate the headline.\n  " + ("That is the case here." if _gap > 0.05 else
                                       "That is not the case here."))

# %% [markdown]
# Grouping by 31-residue blocks lowers ROC-AUC to 0.719 on average over the 31 block starts
# (0.671 to 0.762), 0.033 below the headline. That is inside the 0.05 margin set beforehand, so
# the check finds no material inflation from neighbouring residues. Block folds also hold out
# whole regions, including the ECD1 clusters, so part of the fall may come from carrying the
# model across regions rather than from neighbours.

# %% [markdown]
# ### 6.13 Comparison with the band-excluded cohort
#
# Before 2026-09-28 the cohort left out AlphaMissense's ambiguous band. It is kept as a declared
# comparison, and `test_equivalence.py` holds its results to a frozen reference. It is a subset of
# the primary with the same 28 AlphaMissense-only positions, so the comparison shows what the
# added ESM-direction variants change. It is not an independent check.

# %%
excl = cohorts["selection_band_excluded"]
cv_x = core.nested_cv(excl, sel["primary"])
boot_x = core.bootstrap_coefficients(excl, sel["primary"])
VERDICT_X = core.verdicts(boot_x)
print(f"Band retained (primary): n = {len(sel_cohort)}, ROC-AUC {cv['mean']:.3f} +/- {cv['sd']:.3f}")
print(f"Band excluded          : n = {len(excl)}, ROC-AUC {cv_x['mean']:.3f} +/- {cv_x['sd']:.3f}\n")
_ci = lambda b: [f"[{lo:.3f}, {hi:.3f}]" for lo, hi in zip(b["CI_2.5%"], b["CI_97.5%"])]  # noqa: E731
print(pd.DataFrame({
    "beta (retained)": boot["mean"].round(3), "95% CI (retained)": _ci(boot),
    "verdict (retained)": pd.Series(VERDICT),
    "beta (excluded)": boot_x["mean"].round(3), "95% CI (excluded)": _ci(boot_x),
    "verdict (excluded)": pd.Series(VERDICT_X),
}).to_string())

# %% [markdown]
# Keeping the band lowers ROC-AUC from 0.821 to 0.753 and moves every coefficient towards zero
# (`DDmut_score` −1.021 to −0.667). That was expected before fitting: the added variants all score
# below 0.564, and the structural features track the AlphaMissense score. The verdicts are the
# same in both cohorts, with `DDmut_score` confirmed and the rest not.

# %% [markdown]
# ## 7. Limitations
#
# 1. The pre-registration is not independently verifiable (see the summary). This is the most
#    damaging criticism available against the work and cannot be repaired retroactively.
# 2. Circularity, quantified in §6.6. The confirmed feature explains AlphaMissense's own
#    scores better than ESM1b's (`DDmut_score` asymmetry 0.088 [0.055, 0.124]), as does burial,
#    which is not confirmed (0.027 [0.005, 0.050]); the structural pair does so by 0.099
#    [0.068, 0.132] in R². AlphaMissense conditions on predicted structure; ESM1b does not.
#    Whether this reflects the predictor's architecture or a genuine sequence-only blind spot
#    cannot be separated without experimental ground truth. Two checks limit the damage:
#    conservation explains 35% of both tools' variance while contributing nothing directional,
#    so the model is not measuring pathogenicity in disguise; and `MTR_score` carries no
#    detectable population signal from either tool.
# 3. The minority class is small: 40 variants at 28 positions, so five features at EPV 5.6, below
#    the ten this plan cited before the counts were known; the budget was kept rather than cut
#    (§1.3). The confirmed direction survives every sensitivity in §6.7–6.9; its size does not
#    hold still. `DDmut_score`'s interval spans −1.66 to −0.11, and its estimate moves from −0.39
#    under stronger shrinkage to −1.16 under the Firth fit (§6.9). Burial, confirmed on the
#    cohort used before 2026-09-24, is not confirmed here.
# 4. The cohort was changed after results on the earlier one had been presented. Keeping the
#    ambiguous band was the supervisor's instruction, not a response to any result, and the
#    earlier cohort is reported beside it (§6.13), but the change came after results were seen.
# 5. There is no experimental ground truth for ABCA4, so the tools' disagreements cannot be settled.
# 6. The labels shape the cohort. Since 2026-09-24 every cohort is restricted to labelled
#    variants, and without gnomAD the primary cohort is almost entirely labelled pathogenic
#    (228 of 237, §3). The outcome still does not use the labels, but in this cohort the direction of
#    disagreement nearly coincides with which tool called a labelled-pathogenic variant benign.
#    Benign labels are ~97% gnomAD-derived, so frequency-based rather than independently
#    curated, which prevents any verdict on which predictor is better.
# 7. This is a single protein. ABCA4 is unusually long and highly structured, and generalisation is
#    untested. The ECD1 result in §6.10 is a fact about ABCA4, not a claim about the predictors
#    in general.
# 8. Feature provenance is unconfirmed. The tools that generated the biophysical columns are
#    inferred from the column names, so they are not cited as sources.
# 9. There is no proteome-wide ESM1b baseline. ESM1b calls 61.3% of possible ABCA4 substitutions
#    pathogenic, which appears high, but there is no comparator. AlphaMissense's own figures
#    (43.0% on ABCA4 against ~32% genome-wide) indicate genuine constraint in this protein, so
#    the elevation is not purely an artefact. Still, constraint and windowing cannot be separated
#    without that baseline.
# 10. Neighbouring residues are not independent. Cross-validation and the bootstrap group by exact
#    position. Grouping cross-validation by 31-residue blocks lowered ROC-AUC by 0.033 (§6.12),
#    inside the margin set beforehand, so no material inflation was found; the bootstrap
#    intervals still treat positions as independent.

# %% [markdown]
# ## 8. Reproducibility fingerprint
#
# Emitted in machine-readable form so `test_equivalence.py --notebooks` can verify that this
# notebook and the two teaching editions produce identical headline numbers.

# %%
# The point-estimate fit is not reported elsewhere in this edition, but its C and coefficients
# are fingerprint fields; omitting them left them unchecked by --notebooks.
_, final_C, final_coefs = core.fit_final(sel_cohort, sel["primary"])
fingerprint = {
    "counts": dict(c),
    "features_primary": list(sel["primary"]),
    "features_secondary": list(sel["secondary"]),
    "n_eligible": sel["eligible"],
    "n_after_vif": sel["after_vif"],
    "primary_auc_mean": round(cv["mean"], 6),
    "primary_auc_sd": round(cv["sd"], 6),
    "final_C": final_C,
    "final_coefficients": {k: round(float(v), 6) for k, v in final_coefs.items()},
    "bootstrap_mean": {k: round(float(v), 6) for k, v in boot["mean"].items()},
    "bootstrap_excludes_0": {k: bool(v) for k, v in boot["excludes_0"].items()},
    "permutation_observed": round(perm["observed"], 6),
    "permutation_null_mean": round(perm["null_mean"], 6),
    "permutation_p": round(perm["p_value"], 6),
    "circularity_asymmetry": {k: round(float(v), 6) for k, v in circ["asymmetry"].items()},
    "circularity_excludes_0": {k: bool(v) for k, v in circ["excludes_0"].items()},
    **core.revision_fields(cohorts, sel["primary"], cv, abl=abl, block=block_res),
    "score_correlation_ci": {
        f"{f}.{stat}": [round(float(r["CI_2.5%"]), 6), round(float(r["CI_97.5%"]), 6)]
        for (f, stat), r in corr.iterrows()},
}
print("FINGERPRINT_JSON:")
print(json.dumps(fingerprint, indent=2, sort_keys=True))
