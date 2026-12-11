# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # ABCA4 missense variants: what goes with which tool's pathogenic call
#
# This notebook develops and internally validates two classification
# models of labelled ABCA4 missense variants: one for agreement between
# AlphaMissense and ESM1b (both call pathogenic versus neither) and one
# for the direction of disagreement (AlphaMissense only versus ESM1b
# only).
#
# **Reporting.** The analysis is reported against two guidelines: DOME
# (Walsh et al., Nat Methods 2021), for supervised machine learning in
# biology, and TRIPOD+AI (Collins et al., BMJ 2024), for studies that
# develop or evaluate prediction models. TRIPOD+AI was written for
# clinical prediction models. This study models the agreement between
# two variant-effect tools, so some items are stated as not relevant,
# each with its reason. The item lists were checked against the local
# copies of both papers (`docs/claims_register.csv`, C79 for the
# TRIPOD+AI item numbers and C80 for the DOME questions).
#
# **Status.** The analysis is exploratory. It is neither pre-registered
# nor confirmatory, and it cannot say which tool is correct. The
# reference labels are taken as supplied and are not verified.
#
# **How to read it.** Numbers in the text are computed from the tables
# in `results/`, never typed. By default the notebook reads the
# committed tables and recomputes the cheap descriptive ones; set
# `RECOMPUTE_MODELS = True` to rerun every model (a complete run took
# about an hour on the development machine).

# %%
# Standard-library helpers for paths, hashing and sub-processes.
import hashlib
import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

# Numerical and tabular libraries used throughout.
import numpy as np
import pandas as pd
import sklearn

# Display helpers for tables, images and formatted text.
from IPython.display import Image, Markdown, display

# Repository root: the nearest parent folder that holds pyproject.toml.
ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents]
            if (p / "pyproject.toml").exists())

# Make the package importable without installing it.
sys.path.insert(0, str(ROOT / "src"))

# Package modules (imported after the path edit).
from abca4_discordance import baseline as B  # noqa: E402
from abca4_discordance import cohort as C  # noqa: E402
from abca4_discordance import describe as D  # noqa: E402
from abca4_discordance import pipeline as P  # noqa: E402

# Folders with committed results and figures.
RES = ROOT / "results"
FIG = RES / "figures"
# Set True to rerun all models through run_all.sh (about one hour).
RECOMPUTE_MODELS = False
# Show three decimals and wide tables.
pd.set_option("display.float_format", "{:.3f}".format,
              "display.width", 160, "display.max_columns", 30)
# Record the library versions that matter for the numbers.
print("python", sys.version.split()[0], "| numpy", np.__version__,
      "| pandas", pd.__version__, "| scikit-learn", sklearn.__version__)


# %%
# Optional rerun of every analysis step in the order of run_all.sh.
if RECOMPUTE_MODELS:
    # Run the shell script from the repository root; stop on any error.
    subprocess.run(["bash", "run_all.sh"], cwd=ROOT, check=True,
                   env={"PYTHON": sys.executable, "PATH": "/usr/bin:/bin"})


# %%
# Small helper: show a formatted paragraph (numbers come from
# variables).
def say(text):
    """Display ``text`` as Markdown."""
    # Render the text in the notebook.
    display(Markdown(text))


# %% [markdown]
# ## 1. Data (DOME: data; TRIPOD+AI items 5 to 7)
#
# **Provenance.** The variant table was assembled by the author for this
# project (the code and tables call it the supplied table). Its labels
# come from the sources in its `Source` column; the origin of the
# descriptors is not documented in this repository. The notebook
# identifies the table by its SHA-256 so that a changed copy is
# detected. AlphaMissense and ESM1b scores, the UniProt sequence, the
# domain indicators and the MTR3D-AF2 score come from the sources
# recorded in `data/manifest.csv`.

# %%
# Read the supplied table, both tools' scores and the domain flags.
table, am, esm, flags, descriptors = C.read_inputs(ROOT)
# Fingerprints of the main inputs, for identification only.
files = {
    "supplied table": ROOT / "inputs"
    / "ABCA4_mutations_annotated_with_features.csv",
    "AlphaMissense (P78363)": ROOT / "data" / "derived"
    / "alphamissense_P78363.tsv",
    "ESM1b recomputed": ROOT / "data" / "derived"
    / "esm1b_recomputed_P78363.csv",
    "domain flags": ROOT / "data" / "derived" / "domain_flags_P78363.csv",
    "MTR3D-AF2": ROOT / "data" / "derived" / "mtr3d_af2_P78363.csv",
}
# SHA-256 of each file.
digest = {k: hashlib.sha256(v.read_bytes()).hexdigest()
          for k, v in files.items()}
display(pd.Series(digest, name="sha256").to_frame())
# The supplied table must match the digest recorded in the manifest.
manifest = pd.read_csv(ROOT / "data" / "manifest.csv").set_index("file")
recorded = manifest.loc[str(files["supplied table"].relative_to(ROOT)),
                        "sha256"]
assert digest["supplied table"] == recorded, "supplied table differs"
# Source of the label of each variant in the supplied table.
display(table["Source"].value_counts().rename("variants").to_frame())

# %% [markdown]
# **Cohort.** COSMIC variants, variants of uncertain significance and
# variants whose label comes from gnomAD are excluded from every model
# and analysis. The table below is recomputed here and compared byte for
# byte with the committed `results/cohort_flow.csv`.

# %%
# Build the discordant cohort and keep its flow table.
cohort = C.build_cohort(table, am, esm, flags, descriptors)
frame, features = cohort.frame, cohort.features
flow = pd.Series(cohort.flow, name="n").to_frame()
# Temporary folder for recomputed tables, so results/ is not modified.
scratch = Path(tempfile.mkdtemp(prefix="abca4_nb_"))


# %%
# Write a table to the scratch folder and compare it with the committed
# one.
def save_and_compare(df, name):
    """Save ``df`` and report whether it equals results/<name>.csv."""
    # Write the recomputed table.
    df.to_csv(scratch / f"{name}.csv")
    # Compare the bytes with the committed table.
    same = ((scratch / f"{name}.csv").read_bytes()
            == (RES / f"{name}.csv").read_bytes())
    # Keep a record for the summary below.
    checks[name] = same
    # Return the table for display.
    return df


# Record of byte-for-byte comparisons.
checks = {}
# Cohort flow.
display(save_and_compare(flow, "cohort_flow"))
# Convenient counts used in the text.
n_lab = int(flow.loc["labelled_after_exclusions", "n"])
n_disc = int(flow.loc["discordant", "n"])
n_am_only = int(flow.loc["am_only", "n"])
n_esm_only = int(flow.loc["esm_only", "n"])
n_pos = int(flow.loc["positions", "n"])
say(f"The labelled cohort has **{n_lab}** variants. The tools disagree on "
    f"**{n_disc}** of them ({n_am_only} AlphaMissense only, {n_esm_only} "
    f"ESM1b only) at {n_pos} residue positions.")

# %% [markdown]
# **Descriptive tables of the discordant variants** (counts only; no
# tests or intervals; variants at one position are not independent).

# %%
# Counts by direction, domain, boundary, positions, labels and sources.
for name, df in [
        ("10b_1_counts", D.counts_by_direction(frame)),
        ("10b_2_domains", D.domain_table(frame)),
        ("10b_3_boundary", D.boundary_table(frame, flags)),
        ("10b_4_positions_with_both_directions", D.both_directions(frame)),
        ("10b_7_label_mix", D.label_mix(frame)),
        ("10b_8_sources", D.source_counts(frame))]:
    # Save, compare and show each table.
    display(save_and_compare(df, name))

# %% [markdown]
# ## 2. Baseline: each tool against the reference labels
#
# This is a different target from the models that follow. Pathogenic is
# the positive class. Sensitivity and specificity depend on the cutoffs
# (AlphaMissense 0.564, ESM1b -7.5), and the labels may overlap with
# data used to develop the tools, so the numbers show agreement with
# reference labels and not independent accuracy.

# %%
# Labelled variants and each tool's score and call.
lab = cohort.labelled
tools = B.labelled_tools(lab)
# Metrics for both tools plus trivial classifiers.
table_b = pd.DataFrame({t: B.tool_metrics(tools["y"], *tools[t])
                        for t in ("AlphaMissense", "ESM1b")}).T
table_b = pd.concat([table_b, B.trivial_rows(tools["y"])])
display(save_and_compare(table_b, "baseline_metrics"))
# Position-clustered bootstrap ranges (seed 42, 1,000 draws).
display(save_and_compare(B.clustered_ranges(lab, n=1000, seed=P.SEED),
                         "baseline_clustered_ranges"))
# AlphaMissense three-way classes and results by label source.
display(save_and_compare(B.am_three_way(lab),
                         "baseline_alphamissense_three_way"))
display(save_and_compare(B.by_source(lab), "baseline_by_source"))

# %%
# All recomputed tables must equal the committed ones byte for byte.
display(pd.Series(checks, name="identical to results/").to_frame())
assert all(checks.values()), checks


# %% [markdown]
# ## 3. Optimization (DOME: optimization; TRIPOD+AI items 9 to 13)
#
# **Features.** 140 candidate features in five families, which include
# seven domain indicators and the MTR3D-AF2 score at 14 angstrom; the
# others are descriptors in the variant table. Neither tool's score is a
# feature. Families are assigned by feature name because the origin of
# the descriptors is not documented.

# %%
# Family table and its sizes.
fam = pd.read_csv(ROOT / "data" / "derived" / "feature_families_P78363.csv")
display(fam["proposed_group"].value_counts().rename("features").to_frame())
n_features = len(fam)

# %% [markdown]
# **Model.** Elastic-net logistic regression (`l1_ratio` 0.5, saga
# solver, balanced class weights). In every training set, outer and
# inner, the pipeline refits: median imputation, removal of constant
# features, removal of one of each pair with absolute correlation of
# 0.90 or more, removal by variance inflation factor above 10, and
# standardisation. The penalty C is chosen from a grid by the
# one-standard-error rule on five inner folds, which picks the sparsest
# model within one standard error of the best inner score.
# Position-grouped outer folds keep the variants of one residue
# together. Neighbouring residues can still sit in training, so the
# estimate describes interpolation within ABCA4 and not performance on
# new regions or genes.

# %%
# Settings shared by every fit.
settings = pd.Series({"seed": P.SEED, "solver tolerance": P.TOL,
                      "maximum iterations": P.MAX_ITER,
                      "parallel jobs": P.N_JOBS, "outer folds": 5,
                      "candidate features": n_features})
display(settings.to_frame("value"))
# Penalty chosen in each outer fold of the two models.
for m in ("concordant", "discordant"):
    # Per-fold table of the model.
    f = pd.read_csv(RES / f"v2_{m}_folds.csv")
    display(f[["fold", "n_test", "n_test_positive", "chosen_C",
               "n_after_vif", "n_nonzero"]].rename_axis(m))

# %% [markdown]
# ## 4. Models and evaluation
#
# DOME: model and evaluation. TRIPOD+AI items 12 and 20 to 23.

# %%
# Summaries of the two models from the committed tables.
rows = {}
for m in ("concordant", "discordant"):
    # One-column summary written by run_concordance_models.py.
    s = pd.read_csv(RES / f"v2_{m}_summary.csv", index_col=0)["value"]
    rows[m] = s[["n", "n_positive", "mean_fold_auc", "sd_fold_auc",
                 "mean_fold_ap", "pooled_auc", "mcc", "sensitivity",
                 "specificity", "min_test_positives"]]
summary = pd.DataFrame(rows).T
display(summary)
# Numbers used in the text.
conc, disc = summary.loc["concordant"], summary.loc["discordant"]
say(f"The concordant model ({int(conc.n)} variants, {int(conc.n_positive)} "
    f"both-call) reaches a mean held-out ROC-AUC of "
    f"**{conc.mean_fold_auc:.3f}** (SD {conc.sd_fold_auc:.3f}). The "
    f"discordant model ({int(disc.n)} variants, {int(disc.n_positive)} "
    f"AlphaMissense-only) reaches **{disc.mean_fold_auc:.3f}** "
    f"(SD {disc.sd_fold_auc:.3f}) with as few as "
    f"{int(disc.min_test_positives)} positives in a test fold, so fold "
    f"estimates are unstable.")

# %%
# Held-out performance per fold, one figure per model.
for name in ("figV2_perf_conc.png", "figV2_perf_disc.png"):
    # Show the committed figure.
    display(Image(filename=str(FIG / name), width=420))

# %% [markdown]
# **Comparators and ablation.** All are descriptive and none was
# promoted after its numbers were seen. The position-only model uses a
# cubic B-spline of residue position and no descriptor.
# Leave-one-family-out arms refit the whole pipeline on the same folds.

# %%
# Position-only and descriptors-plus-position comparators.
display(pd.read_csv(RES / "all_position_runs.csv", index_col=0))
# Single-family runs of the discordant model.
single = {}
for key in ("domain", "conservation", "structurebased"):
    # Mean and SD of the fold AUC for each family alone.
    f = pd.read_csv(RES / f"v2_discordant_only_{key}_folds.csv")
    single[key] = {"mean_fold_auc": f.auc.mean(), "sd_fold_auc": f.auc.std()}
display(pd.DataFrame(single).T)
# Leave-one-family-out change in fold AUC for both models.
ablation = {}
for m in ("concordant", "discordant"):
    # Full model folds.
    full = pd.read_csv(RES / f"v2_{m}_folds.csv")
    for g in ("domain", "conservation", "population", "structurebased",
              "substitution"):
        # Same folds with the family removed.
        arm = pd.read_csv(RES / f"v2_{m}_without_{g}_folds.csv")
        ablation[(m, g)] = (arm.auc - full.auc).mean()
display(pd.Series(ablation, name="mean change in fold AUC").to_frame())

# %%
# Ablation figures of both models.
for name in ("figV2_ablation_conc.png", "figV2_ablation_disc.png"):
    # Show the committed figure.
    display(Image(filename=str(FIG / name), width=460))

# %% [markdown]
# **Explanations.** SHAP values (linear explainer) are computed on each
# fold's held-out variants. They describe the fitted models, not either
# tool. A feature that is large in the discordant model but also tracks
# position (ECD1) is not evidence of a mechanism. The ECD1 pattern was
# examined after the first results were seen and is exploratory.

# %%
# Features with the largest mean absolute SHAP value, with fold counts.
for m in ("concordant", "discordant"):
    # Mean |SHAP| and the number of outer folds selecting each feature.
    sh = pd.read_csv(RES / f"v2_{m}_shap.csv", index_col=0).head(8)
    sel = pd.read_csv(RES / f"v2_{m}_selection.csv", index_col=0)
    display(sh.join(sel["folds_selected"]).rename_axis(m))
# Beeswarm of the discordant model.
display(Image(filename=str(FIG / "figV2_beeswarm_disc.png"), width=620))

# %% [markdown]
# ## 5. Sensitivity analyses (post hoc, descriptive)

# %%
# Position bootstrap of the pooled discordant AUC (two routes).
boot = pd.read_csv(RES / "bootstrap_pooled_auc.csv", index_col=0)["value"]
display(boot.to_frame("value"))
say(f"The pooled out-of-fold AUC is **{boot['pooled_auc']:.3f}**. Resampling "
    f"the {int(boot['n_positions'])} positions gives a 2.5th to 97.5th "
    f"percentile of **{boot['auc_p2.5']:.2f} to {boot['auc_p97.5']:.2f}**. "
    f"Predictions are held fixed, so this describes the fitted fold models "
    f"and is not a confidence interval. `scipy.stats.bootstrap` (percentile "
    f"method) gives {boot['scipy_auc_p2.5']:.2f} to "
    f"{boot['scipy_auc_p97.5']:.2f}.")
# Number of one-tool calls over the cutoff grid.
sweep = pd.read_csv(RES / "cutoff_sweep.csv")
display(sweep)
# Range of one-tool calls per direction within each grid.
for grid, sub_ in sweep.groupby("grid", sort=False):
    one_tool = pd.concat([sub_.n_am_only, sub_.n_esm_only])
    say(f"Over the {grid.replace('_', '-')} grid the number of variants "
        f"called by exactly one tool ranges from "
        f"**{int(one_tool.min())} to {int(one_tool.max())}** per direction.")
# Direction split at the ClinGen Supporting thresholds for both tools.
sup = sweep[(sweep.grid == "calibrated") & (sweep.am_cutoff == 0.792)
            & (sweep.esm_cutoff == -10.7)].iloc[0]
say(f"At the ClinGen Supporting pathogenic thresholds for both tools "
    f"(0.792 and -10.7) the split is **{int(sup.n_am_only)}** "
    f"AlphaMissense only against **{int(sup.n_esm_only)}** ESM1b only, "
    f"against {n_am_only} and {n_esm_only} at the developers' cutoffs. "
    f"The developers' cutoffs lie inside ClinGen's indeterminate band for "
    f"both tools, and the models were refitted at this one pair only.")
# Summary of the refit at that pair (post hoc, exploratory).
cal = pd.read_csv(RES / "cal_refit_summary.csv", index_col=0)
display(cal)
# The three readings fixed in the specification before the refit.
readings = pd.read_csv(RES / "cal_readings.csv")
display(readings)
# Overlap of the two discordant cohorts.
overlap = pd.read_csv(RES / "cal_cohort_overlap.csv", index_col=0)["value"]
say(f"The refit cohort has **{int(overlap['refit_n'])}** variants, "
    f"**{int(overlap['shared'])}** of them among the "
    f"{int(overlap['primary_n'])} primary variants (same direction in "
    f"**{int(overlap['shared_same_direction'])}**). Readings R1 and R2 "
    f"(domain alone and position alone within the fold spread of the "
    f"full model) are met in the primary run and not met in the refit; "
    f"R3 (a larger ECD1 share among AlphaMissense-only variants) is met "
    f"in both. The refit is post hoc and exploratory, and it cannot say "
    f"which tool is correct.")

# %% [markdown]
# ## 6. Reproducibility
#
# The hashes below are recomputed from the files in `results/` and
# compared with `results/output_hashes.csv`.

# %%
# Load the verification script as a module and compare all tables.
spec = importlib.util.spec_from_file_location(
    "verify_outputs", ROOT / "scripts" / "verify_outputs.py")
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)
outcome = verify.compare(RES)
# Report any difference; an empty list means all tables are identical.
display(pd.Series({k: len(v) for k, v in outcome.items()},
                  name="files").to_frame())
assert not (outcome["missing"] or outcome["unlisted"]
            or outcome["different"]), outcome

# %% [markdown]
# ## 7. Selected TRIPOD+AI items
#
# Selected rows from the TRIPOD+AI guidance. **Reported**: addressed in the
# repository. **Not relevant**: the item does not apply to this
# study, with the reason. **Partly reported**: only part of the
# requested information exists. **Not documented**: the information is
# not available in this repository. Item wording is paraphrased.

# %%
# Numbers used in the answers below.
epv = disc.n_positive / n_features
n_conc, n_conc_pos = int(conc.n), int(conc.n_positive)
# Checklist rows: (item, topic, status, answer, where in the
# repository).
R, N, U = "Reported", "Not relevant", "Not documented"
# Items with part of the requested information.
P = "Partly reported"
tripod = [
    ("1", "Title", R, "The first paragraph states development with "
     "internal validation of two models, the target (labelled ABCA4 "
     "missense variants) and the outcomes.", "this notebook"),
    ("2", "Abstract", R, "Given at the top of this notebook; the separate "
     "13-item abstract checklist is not applied.", "this notebook"),
    ("3a", "Background", R, "Two variant-effect tools disagree on labelled "
     "ABCA4 variants; the models ask which features go with which call.",
     "README.md"),
    ("3b", "Target population, intended use", N, "No care pathway or "
     "intended users: the models describe associations and are not for use "
     "on patients.", "README.md"),
    ("3c", "Health inequalities", N, "The units are variants, not people; "
     "no sociodemographic data.", "-"),
    ("4", "Objectives", R, "Two questions, each with its own model; "
     "development with internal validation only.", "README.md"),
    ("5a", "Data sources", R, "Supplied variant table plus AlphaMissense, "
     "ESM1b, UniProt and MTR3D-AF2; representativeness is not established.",
     "data/manifest.csv"),
    ("5b", "Dates", R, "Access times of fetched data are in the manifest; "
     "there is no participant accrual.", "data/manifest.csv"),
    ("6a", "Setting", N, "One gene, one table; no centres.", "-"),
    ("6b", "Eligibility", R, "COSMIC variants, variants of uncertain "
     "significance and gnomAD-labelled variants are excluded.",
     "docs/analysis_spec.md section 3"),
    ("6c", "Treatments", N, "No treatments; variants, not patients.", "-"),
    ("7", "Data preparation", R, "Residues checked against UniProt; "
     "imputation, constant, correlation and VIF filters and scaling are "
     "refitted in each training set. Residues are checked against the "
     "UniProt sequence by a pipeline script.",
     "src/abca4_discordance/nested.py; data_pipeline/crosscheck_sequence.py"),
    ("8a", "Outcome", R, "Concordant: both tools call pathogenic versus "
     "neither. Discordant: AlphaMissense only versus ESM1b only. No time "
     "horizon.", "docs/analysis_spec.md section 1"),
    ("8b", "Outcome assessors", U, "The reference labels come from the "
     "sources in the variant table's Source column; assessor "
     "qualifications are not known. The 51 labels attributed to one "
     "publication have an unconfirmed source.", "README.md"),
    ("8c", "Blinding of outcome", N, "The outcome is computed from scores "
     "with fixed cutoffs; labels were assessed by others.", "-"),
    ("9a", "Choice of predictors", R, "All supplied descriptors, the "
     "domain indicators and MTR3D-AF2; no pre-selection on the outcome.",
     "docs/analysis_spec.md section 5"),
    ("9b", "Predictor definitions", P, "Every feature has a short description "
     "in the family table and the domain and MTR3D-AF2 features have "
     "build scripts; the origin of the 132 supplied descriptors is not "
     "documented, so families are assigned by name.",
     "data/derived/feature_families_P78363.csv"),
    ("9c", "Subjective predictors", U, "Whether any supplied descriptor "
     "involved subjective interpretation is not documented; the domain "
     "indicators and MTR3D-AF2 are computed values.", "-"),
    ("10", "Sample size", R, f"Fixed by the data: {n_conc} concordant "
     f"({n_conc_pos} both-call) and {int(disc.n)} discordant "
     f"({int(disc.n_positive)} AlphaMissense-only) variants. No sample-size "
     f"calculation; {int(disc.n_positive)} events for {n_features} "
     f"candidate features is {epv:.2f} per feature before filtering.",
     "results/v2_*_summary.csv"),
    ("11", "Missing data", R, "No missing values in the descriptors or "
     "flags; the median imputer inside each fold is a safeguard.",
     "docs/claims_register.csv C62"),
    ("12a", "Use of data", R, f"Each model uses its own cohort of the "
     f"{n_lab} labelled variants ({n_conc} concordant, {int(disc.n)} "
     f"discordant); there is no hold-out set. Performance is nested, "
     f"position-grouped cross-validation.", "src/abca4_discordance/nested.py"),
    ("12b", "Predictor handling", R, "Standardisation and the three "
     "filters, refitted per training set.",
     "src/abca4_discordance/filters.py"),
    ("12c", "Model and tuning", R, "Elastic net; C by the "
     "one-standard-error rule on five inner folds (three if five is "
     "infeasible; no fold needed the fallback).",
     "nested.py, splitting.py, selection.py in src/abca4_discordance/"),
    ("12d", "Heterogeneity across clusters", R, "Residue positions are "
     "the clusters: folds are position-grouped, fold-to-fold spread and a "
     "position bootstrap (discordant model only) are reported. "
     "TRIPOD-Cluster is not applied formally.",
     "results/bootstrap_pooled_auc.csv"),
    ("12e", "Performance measures", R, "ROC-AUC, average precision, MCC, "
     "sensitivity and specificity. Calibration is not assessed because "
     "balanced class weights make scores uncalibrated.",
     "evaluate.py, metrics.py in src/abca4_discordance/"),
    ("12f", "Model updating", N, "No separate evaluation data and no "
     "updating.", "-"),
    ("12g", "Computing predictions", R, "Predictions come from the fitted "
     "fold models; out-of-fold scores with a variant identifier are "
     "saved for the discordant model only.",
     "results/discordant_oof_scores.csv"),
    ("13", "Class imbalance", R, "Balanced class weights; no "
     "recalibration.", "src/abca4_discordance/nested.py"),
    ("14", "Fairness", N, "No sociodemographic groups.", "-"),
    ("15", "Model output", R, "A score from the fitted logistic model; a "
     "fixed 0.5 threshold is used only for descriptive threshold metrics "
     "and is not tuned. The call cutoffs (0.564, -7.5) are the "
     "developers' and are not evidence-calibrated.",
     "src/abca4_discordance/evaluate.py"),
    ("16", "Development versus evaluation data", N, "One data set.", "-"),
    ("17", "Ethical approval", U, "The study uses variant-level records, "
     "not individual participants; no approval is documented in this "
     "repository.", "-"),
    ("18a", "Funding", U, "Not documented in this repository.", "-"),
    ("18b", "Conflicts of interest", U, "Not documented in this "
     "repository.", "-"),
    ("18c", "Protocol", R, "A written specification exists but it is not a "
     "registered protocol, and the ECD1 and position comparisons arose "
     "after first results.", "docs/analysis_spec.md"),
    ("18d", "Registration", R, "The study was not registered.", "-"),
    ("18f", "Code sharing", R, "All analysis code is in the repository.",
     "README.md"),
    ("19", "Patient and public involvement", R, "None; no participants.",
     "-"),
    ("20a", "Participant flow", R, "Cohort flow table (section 1).",
     "results/cohort_flow.csv"),
    ("20b", "Characteristics", P, "Label, source and domain counts "
     "(section 1); there are no dates or follow-up, and no missing data.",
     "results/10b_*.csv"),
    ("20c", "Comparison with development data", N, "No separate "
     "evaluation data.", "-"),
    ("21", "Numbers per analysis", R, "Variants and events per model "
     "(section 4); per-fold test sizes and events are in the fold "
     "tables, with five inner folds in each.", "results/v2_*_folds.csv"),
    ("22", "Full model specification", N, "No final model is fitted on all "
     "data and none is meant for deployment; chosen C and non-zero "
     "counts per fold, and mean coefficients across folds, are "
     "tabulated.", "results/v2_*_folds.csv, v2_*_selection.csv"),
    ("23a", "Performance with intervals", P, "Mean and SD across folds; for "
     "the discordant model a position bootstrap range that is not a "
     "confidence interval.",
     "results/bootstrap_pooled_auc.csv"),
    ("23b", "Heterogeneity across clusters", R, "Per-fold results and the "
     "position bootstrap for the discordant model (section 5).",
     "results/v2_*_folds.csv"),
    ("24", "Model updating results", N, "No updating.", "-"),
    ("25", "Interpretation", R, "Associations in fitted models only; the "
     "analysis cannot say which tool is right.", "this notebook"),
    ("26", "Limitations", R, "See section 9.", "this notebook"),
    ("27a", "Poor or missing input data", N, "No clinical use.", "-"),
    ("27b", "User interaction and expertise", N, "No clinical use.", "-"),
    ("27c", "Next steps", R, "An external data set, or laboratory data for "
     "ECD1 variants; neither has been done.", "this notebook"),
]
# Selected checklist rows.
tripod_df = pd.DataFrame(tripod, columns=["item", "topic", "status",
                                          "answer", "where"])
# The selected rows cover 27 main items.
assert len(tripod_df) == 51
assert tripod_df["item"].str.extract(r"^(\d+)")[0].nunique() == 27
# Show the table and the status counts.
display(tripod_df["status"].value_counts().to_frame("items"))
with pd.option_context("display.max_colwidth", 90):
    display(tripod_df)

# %% [markdown]
# ## 8. Selected DOME reporting items
#
# Selected questions from DOME Box 1, answered for this study. Where a
# question repeats per model, the answer covers both models.

# %%
# Rows: (section, question, answer).
dome = [
    ("Data", "Provenance", f"Variant table assembled by the author "
     f"({len(table)} variants) with AlphaMissense, ESM1b, UniProt and "
     f"MTR3D-AF2 values; "
     f"concordant cohort {n_conc} ({n_conc_pos} positive, "
     f"{n_conc - n_conc_pos} negative), discordant cohort {int(disc.n)} "
     f"({int(disc.n_positive)} positive, "
     f"{int(disc.n - disc.n_positive)} negative). Earlier use of the "
     f"table is not documented here."),
    ("Data", "Data splits", "Five outer position-grouped folds; five inner "
     "folds for tuning; no separate validation set. Test-fold sizes and "
     "positive counts are in the fold tables. Feature distributions of "
     "the training and test folds are not compared."),
    ("Data", "Redundancy between data splits", "Variants at one residue "
     "stay together, but neighbouring residues share training data, so the "
     "splits are not independent across residues."),
    ("Optimization", "Algorithm", "Elastic-net logistic regression; a "
     "standard method, not new."),
    ("Optimization", "Meta-predictions", "Some supplied descriptors "
     "(Envision, DeMaSk, DDmut) may themselves be predictors whose "
     "training data overlap with the tools'; this was not checked. "
     "Neither tool's score is an input."),
    ("Optimization", "Data encoding", "Median imputation, constant, "
     "correlation (0.90) and VIF (10) filters, standardisation."),
    ("Optimization", "Parameters", "Chosen C and the number of non-zero "
     "coefficients per fold are in the fold tables; C is chosen by the "
     "one-standard-error rule."),
    ("Optimization", "Features", f"{n_features} candidates; selection by "
     "filters and the L1 penalty, inside training sets only."),
    ("Optimization", "Fitting", f"Candidate features exceed 100 and there "
     f"are {int(disc.n_positive)} discordant events, so overfitting is "
     f"possible and is not ruled out; nested cross-validation estimates "
     f"held-out performance."),
    ("Optimization", "Regularization", "Elastic-net penalty with the "
     "one-standard-error rule; balanced class weights."),
    ("Optimization", "Availability of configuration", "Seed, tolerance and "
     "iteration limit are in src/abca4_discordance/pipeline.py; the C grid "
     "and l1_ratio in nested.py; the filter thresholds in filters.py; "
     "package versions in environment/."),
    ("Model", "Interpretability", "Linear model with SHAP values; "
     "interpretable but the attributions describe the fitted models only."),
    ("Model", "Output", "Binary classification with a score."),
    ("Model", "Execution time", "Not recorded in the repository. One "
     "complete run of run_all.sh took roughly an hour on the development "
     "machine (macOS); prediction time was not measured."),
    ("Evaluation", "Evaluation method", "Nested, position-grouped "
     "cross-validation; no independent data set."),
    ("Evaluation", "Performance measures", "ROC-AUC, average precision, MCC, "
     "sensitivity, specificity; per fold and pooled."),
    ("Evaluation", "Comparison", "Simpler baselines: domain indicators "
     "alone, a position-only spline, single families, and each tool "
     "against the reference labels. No comparison with published methods "
     "on a benchmark."),
    ("Evaluation", "Confidence", "Fold SD and a position bootstrap range "
     "that is not a confidence interval; no significance tests."),
    ("Evaluation", "Availability of evaluation", "Per-fold tables for all "
     "models are in results/; out-of-fold scores are saved for the "
     "discordant model only."),
]
# Section names follow the four DOME headings.
dome_df = pd.DataFrame(dome, columns=["section", "question", "answer"])
# The selected reporting items are listed below.
assert len(dome_df) == 19
# Show the table.
with pd.option_context("display.max_colwidth", 100):
    display(dome_df)

# %% [markdown]
# ## 9. Limitations
#
# - 40 AlphaMissense-only variants at 28 positions and no external test
#   set.
# - The discordant cohort is defined by the developers' cutoffs, which
#   target different operating points and lie inside ClinGen's
#   indeterminate band; the cohort and the direction ratio change
#   strongly with them (section 5).
# - A lower ESM1b call rate in a region produces AlphaMissense-only
#   variants there whether or not AlphaMissense detects anything
#   specific. The data cannot say whether ESM1b under-calls or
#   AlphaMissense over-calls.
# - Only 60 labelled variants are benign, so over-calling cannot be
#   assessed.
# - Feature families are assigned by name, and some descriptors may
#   share
# training data or inputs with the tools.
# - The pooled AUC combines out-of-fold scores of five different fold
#   models,
# whose scores are not on a common scale.
# - Convergence warnings (iteration limit) occur in some inner fits.
# - Associations and SHAP attributions do not establish mechanisms.
