# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

A masters research analysis modelling the **direction** of disagreement between two variant-effect
predictors, AlphaMissense and ESM1b, on ABCA4 missense variants: among variants where exactly one
tool calls "pathogenic", which biophysical features predict *which* tool did. The response variable
is direction of disagreement, **not pathogenicity** — the analysis cannot say which tool is right.
`analysis_plan.md` is the pre-registered plan and the record of every decision and correction.

## Environment

Python 3.12 (`.python-version`). The README documents a `.venv`; this machine uses
`~/.venvs/abca4`. The Jupyter kernel is named `abca4`. `requirements.txt` pins direct dependencies;
`requirements-lock.txt` is the full freeze and is what CI installs.

## Commands

There is no unit-test suite. The acceptance gate is `test_equivalence.py`, which exits non-zero on
any mismatch:

```bash
python test_equivalence.py                 # fast: structural fingerprint + parameter and prose checks, ~1 min
python test_equivalence.py --full          # adds bootstrap, permutation, circularity and the frozen
                                           # band-excluded arm, ~7 min (what CI runs)
python test_equivalence.py --notebooks     # also compares the fingerprints emitted by all three executed notebooks
python test_equivalence.py --update --full # rewrite reference_fingerprint.json — only for an INTENDED change,
                                           # committed together with the change that caused it;
                                           # --update refuses to run without --full
```

Regenerate one notebook from its source, then execute it:

```bash
jupytext --to notebook --set-kernel abca4 -o ABCA4_discordance_analysis_PUBLICATION.ipynb analysis_publication.py
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=10800 \
    --ExecutePreprocessor.kernel_name=abca4 ABCA4_discordance_analysis_PUBLICATION.ipynb
```

Each notebook takes roughly 30–50 minutes (1,000-resample bootstraps that re-select `C` inside every
resample). Run the three **sequentially**: all of them write `figures/forest_primary_gnomad.png` and
`figures/shap_heldout.png`.
Do not edit a `.py` while a regeneration loop is running — jupytext reads each source only when that
notebook's turn comes, so a mid-run edit silently lands in some editions and not others.

Standalone analyses (each exposes `report()` and also runs as a script):

```bash
python sensitivity_esm_threshold.py          # pre-registered sensitivity 1, ~15 min
python sensitivity_envision_substitution.py  # pre-registered sensitivity 2, ~5 min
python sensitivity_small_sample.py           # pre-registered sensitivities 3 and 4 (restricted C, Firth), ~4 min
python sensitivity_permutation_strata.py     # stratified permutation null, beside the primary null, ~15 s
python exploratory_ecd1.py                   # post-hoc ECD1 findings; needs external/ populated
python fetch_external.py [--verify]          # cache + checksum UniProt and AlphaFold data into external/
python extract_alphamissense.py SRC.tsv      # re-cut the tracked AlphaMissense extract from DeepMind's 6.3 GB release
python export_for_llms.py                    # exports/ as md, docx, pdf (needs pandoc; PDF via headless Chrome)
python slides/build_deck.py TEMPLATE OUT     # presentation deck; numbers are transcribed, see its header
```

## Architecture

**`abca4_core.py` is the single implementation** of every analytical step and holds every
constant. Three notebook editions import from it and differ only in narration:
`analysis_publication.py`, `analysis.py` (teaching) and `analysis_beginner.py`. The teaching
editions keep thin wrapper functions that delegate to the core so their call sites stay readable.
**The `.py` files are the source of truth** (jupytext percent format); the `.ipynb` files are
generated, so anything edited directly in a notebook is lost on regeneration.

All three editions run the exploratory ECD1 analysis live (`exploratory_ecd1.report()`). The four
pre-registered sensitivity analyses run live only in the publication edition (§6.7–6.9); the
teaching editions describe them and point there rather than repeating their numbers.

Pipeline: `load_inputs` → `build_cohorts` merges the three tracked data files on the variant key,
drops variants missing either score, excludes COSMIC rows, then removes VUS → a dict of cohorts
(`merged`, `labelled`, `discordant`, `with_gnomad`, `selection`), every one of them VUS-free.
`selection` is the primary cohort: discordant variants, gnomAD excluded. Since the supervisor's
revisions of 2026-09-28 AlphaMissense is a strict call at 0.564, so its ambiguous band
(0.34–0.564) is kept; the cohort holds 237 variants with 28 AM-direction positions, and the
five-feature budget runs at EPV 5.6 by decision (`sensitivity_small_sample.py`, restricted C grid
and Firth fit, is the pre-registered check). The earlier band-excluded arms are returned as
`selection_band_excluded` and `with_gnomad_band_excluded` (131 and 477), held to the frozen
`reference_fingerprint_band_excluded.json`. `analysis_plan.md`, "Cohort redefinition" and
"Supervisor revisions", has the record. AlphaMissense scores come from
`AlphaMissense_aa_substitutions_P78363.tsv`, the ABCA4 rows of DeepMind's proteome-wide release
cut by `extract_alphamissense.py`; the loader keeps only the key and score columns.
`select_features` is **outcome-blind** — drop |r| ≥ 0.99, iteratively drop VIF > 5, take one
representative per mechanism group from a fixed `PREFERENCE` order, cut to a budget of 5 — then
nested CV (which also keeps out-of-fold predictions for `heldout_metrics` and `shap_heldout`),
bootstrap, permutation null, the circularity diagnostic and `score_correlations` (all eight
selected features). `ablation` is a declared analysis: leave-one-out on the primary model's own
folds, with a per-fold rule; it measures features and never chooses them. `block_cv` repeats the
nested CV grouped by 31-residue blocks at every block offset, as a descriptive check on
neighbouring residues. Ablation and the block check run for the primary arm only.

**Residue positions, not variants, are the independent unit.** CV uses `StratifiedGroupKFold`
grouped by position, the bootstrap resamples positions, and events-per-variable is counted in
positions. Outcome coding is 1 = AM-direction, so a positive coefficient pushes toward AlphaMissense.

## The verification layer — files that must change together

- `reference_fingerprint.json` locks the headline numbers (plus a `_provenance` block).
  `reference_fingerprint_band_excluded.json` is the frozen comparison arm; `--update` never
  writes it. Tolerance is
  `1e-6`, except `1e-3` for `bootstrap_mean`. `FULL_ONLY_FIELDS` in the core names the fields a fast
  run omits; an assertion keeps it in sync with `results_fingerprint()`.
- `analysis_plan.md` ends with a machine-readable **`## Declared parameters`** YAML block. The gate
  fails if a core constant differs from its declaration, or if an uppercase core constant is not
  declared. **Changing a constant means changing both files.** Declarations must be values, never
  "unchanged" or "as before".
- `figures/figure_descriptions.json` contains hardcoded bootstrap means and verdicts; the gate checks
  them against the fingerprint.
- Every notebook prints a `FINGERPRINT_JSON` block, which `--notebooks` compares.
- `external/provenance.json` records URL, access date and SHA-256 for the UniProt and AlphaFold files.

Reproduction is **not bit-identical across platforms**: Linux/OpenBLAS and macOS/Accelerate agree on
every deterministic field and every confidence-interval verdict, but bootstrap means differ by up to
1.9e-4 (tied `C` choices in the inner search break differently; see `test_equivalence.py`). Do not
describe it as bit-perfect.

## Constraints that are easy to break

- **The dataset is fixed**, curated by the supervisor. Do not add, remove, reweight or re-derive
  variants, or substitute another data source.
- **Thresholds are published cutoffs, not tuning parameters**: AlphaMissense ≥ 0.564, ESM1b ≤ −7.5.
- **The exclusion lists match literal strings.** `EXCLUDED_SOURCES = ["COSMIC"]` and
  `EXCLUDED_SIGNIFICANCE = ["VUS"]` compare exactly against the `Source` and `Significance`
  columns, so a respelt value silently stops a filter. Cornelis et al. is `"Cornelis et al., 2022"`
  in the data (the paper is 2023); it was excluded until 2026-09-24 and is now included.
- **Verdicts are computed, never typed.** `PREDICTED_SIGN` holds the sign-corrected predictions and
  is declared in the plan; `core.verdicts()` turns a bootstrap summary into CONFIRMED / not
  confirmed / CONTRADICTED. Hard-coded verdicts went stale when the cohort changed.
- **`LogisticRegression` uses `l1_ratio=0`.** `penalty="l2"` was removed in scikit-learn 1.10.
- **Superseded records are kept on purpose.** The pre-registered feature table with its TBDs, and a
  wrong sign table in `literature/research_notes.md` marked SUPERSEDED, are preserved with corrections
  beside them. Do not tidy them into agreement.
- **New analyses:** write the design and a decision rule into `analysis_plan.md` and commit it
  *before* running, so the design demonstrably predates the result.
- **Numbers written into prose drift from computed values** — the most frequent error in this repo.
  Prefer computing in the notebook to transcribing; any number that must appear in prose should be
  checked against the fingerprint or executed output.
- The publication edition suppresses only `ConvergenceWarning`. A blanket `ignore` once hid a flood
  of warnings that produced a 97.9 MB notebook.
- `derived/` (written only by `scripts/01_descriptive.py`) and `exports/` are gitignored and regenerable.
- Prose uses British spelling; comments explain *why*. The teaching editions assume no coding,
  statistics or biology background — keep that register when editing their narration.
