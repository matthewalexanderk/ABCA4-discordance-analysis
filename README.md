# Modelling the direction of AlphaMissense/ESM1b disagreement in ABCA4

AlphaMissense and ESM1b are two computational predictors of whether a missense variant causes
disease. On **ABCA4**, the gene behind Stargardt disease, they disagree about **28% of
variants** at their published thresholds.

This project asks **which biophysical properties predict the direction of that disagreement**:
whether AlphaMissense calls a variant pathogenic and ESM1b does not, or the reverse.

> **The response variable is the direction of disagreement, not pathogenicity.** This analysis
> does not predict whether variants cause disease, and it cannot determine which predictor is
> correct, because there is no experimental ground truth for ABCA4.

---

## Headline result

| | |
|---|---|
| Discordant variants (post-exclusion) | **740** of 2,648 (27.9%) |
| Primary modelling cohort | **237** (without gnomAD, ambiguous band kept; 40 AM-direction at 28 positions) |
| Cross-validated ROC-AUC | **0.753 ± 0.106** |
| Held-out calls at 0.5 | balanced accuracy 0.70, MCC 0.32, average precision 0.48 against a prevalence of 0.17 |
| Ablation | removing `DDmut_score` lowers ROC-AUC by 0.18, in all five folds; no other feature makes a detectable contribution |
| Permutation null | 0.509 ± 0.096, **p < 0.005** (0 of 200 shuffles reached the observed value, so this is the resolution floor) |

**Confirmed** (predicted in advance, interval excludes zero): destabilising variants favour the
AlphaMissense direction.

**Not confirmed**: burial, which was confirmed on the larger cohort used before 2026-09-24 and
still points the predicted way, but whose interval includes zero; and both evolutionary
predictions. Conservation leans *opposite* to its prediction under every encoding, but no
interval is clear of zero.

**Robustness** (pre-registered): the confirmed sign survives all four sensitivity analyses
(five ESM1b thresholds, a group-5 substitution, stronger shrinkage and a Firth-penalised fit),
though its magnitude moves (publication edition §6.7–6.9). It also holds on the cohort used
before 2026-09-28, which left the ambiguous band out (§6.13).

The cohort was redefined twice on supervisor instruction. On 2026-09-24 Cornelis et al. was
included and VUS were excluded from every cohort. On 2026-09-28 AlphaMissense scores were taken
from DeepMind's proteome-wide release and applied as a strict cutoff, which keeps the ambiguous
band. Five features run at 5.6 events per variable. See [Cohort construction](#cohort-construction).

⚠️ Read the limitations before citing anything. The pre-registration cannot be independently
verified (see below), and the structural result is partly circular. The circularity has been
measured, and the limitation below says by how much.

---

## The three notebooks

This repository contains the **same analysis three times**, for different readers. All three
produce identical numbers, and `test_equivalence.py --notebooks` checks that they do.

| Notebook | For | Assumes |
|---|---|---|
| **`ABCA4_discordance_analysis_PUBLICATION.ipynb`** | examiners and reviewers: methods, results, robustness, limitations | familiarity with the field |
| **`ABCA4_discordance_analysis.ipynb`** | readers with some quantitative background | basic familiarity with statistics |
| **`ABCA4_discordance_analysis_BEGINNER.ipynb`** | readers with **no** background at all | nothing: no Python, statistics or biology |

The **publication edition** is the formal record, and the only one that runs the four
pre-registered sensitivity analyses live (§6.7–6.9); the teaching editions describe them and
point there rather than repeating their numbers. The **beginner edition** translates every code
block into plain English, works the regression arithmetic by hand for one variant, and explains
concepts with physical analogies. **No result, caveat or limitation is softened.** Only the
route to understanding them differs.

All three import their analysis code from `abca4_core.py`, so the arithmetic exists in exactly
one place. Each `.ipynb` is generated from the corresponding `.py` file using
[jupytext](https://jupytext.readthedocs.io/). **The `.py` files are the source of truth.**

---

## Running it

```bash
# 1. Environment  (Python 3.12 required)
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m ipykernel install --user --name abca4 --display-name "Python (abca4)"

# 2. Run the analysis  (~30 minutes: 1,000-resample bootstraps and a permutation null)
python analysis.py

# 3. Or regenerate and execute the notebook  (~30 min each; the publication edition ~50,
#    because it also runs the four sensitivity analyses)
jupytext --to notebook --set-kernel abca4 -o ABCA4_discordance_analysis.ipynb analysis.py
jupyter nbconvert --to notebook --execute --inplace \
    --ExecutePreprocessor.kernel_name=abca4 ABCA4_discordance_analysis.ipynb
```

Run cells top to bottom. Several depend on objects created earlier, and executing them out of
order will fail or, worse, silently use stale values.

`RANDOM_STATE = 42` is fixed throughout. On the recorded platform the numbers reproduce bit for
bit, and cross-platform reproduction has been **measured rather than assumed**: continuous
integration runs the same check on Linux with OpenBLAS, against a reference recorded on macOS
with Accelerate.

The result of that comparison:

| | |
|---|---|
| Cohort counts, selected features, `final_C`, final coefficients | identical |
| Cross-validated ROC-AUC, mean and SD | identical |
| Permutation null: observed, null mean, p-value | identical |
| `bootstrap_excludes_0`, every confidence-interval verdict | identical |
| `bootstrap_mean`, five coefficients | agree to `1.9e-4` |

Only the bootstrap means move, and only in the fourth decimal place. They are the one quantity
that aggregates 1,000 independently refitted models, each choosing its own `C` by an inner
search scored on ROC-AUC. On the redefined cohort that search often finds exact ties between `C`
values, because ROC-AUC depends only on rankings and the inner folds are small; a rounding
difference between platforms can break a tie the other way, so a few resamples refit with a
different `C`. Nothing deterministic drifts at all, and **no interpretation changes**. (On the
superseded cohort, where ties were rare, the drift was `1.2e-5`.)

`test_equivalence.py` therefore compares to `1e-6` everywhere, with `1e-3` for `bootstrap_mean`
alone. That is about five times the observed drift, and far below anything that would change a
verdict or the second decimal of a coefficient. Each notebook prints its own environment record
and SHA-256 checksums of all three input files at the top, so a mismatch shows up instead of
passing silently.

---

## What is in this repository

```
abca4_core.py                            <- every analytical function and constant; all editions import it
analysis_publication.py                  <- source of truth, publication edition
analysis.py                              <- source of truth, standard edition
analysis_beginner.py                     <- source of truth, beginner edition
ABCA4_discordance_analysis_PUBLICATION.ipynb  <- generated, with outputs
ABCA4_discordance_analysis.ipynb
ABCA4_discordance_analysis_BEGINNER.ipynb

test_equivalence.py                      <- acceptance gate: exits non-zero if a locked result moves
reference_fingerprint.json               <- the locked headline results it checks against
requirements.txt, requirements-lock.txt  <- direct pins; full freeze (CI installs the lock)

analysis_plan.md                         <- pre-registered plan, decisions, corrections
literature/research_notes.md             <- literature review, topics 1-7, with verification status
supervisor_report.html                   <- standalone summary

ABCA4_mutations_annotated_with_features.csv   <- 3,915 variants x 137 biophysical features
ESM1b-P78363.csv                              <- 45,460 ESM1b scores
AlphaMissense_aa_substitutions_P78363.tsv     <- 43,187 AlphaMissense scores, the ABCA4 rows of
                                                 DeepMind's proteome-wide release

export_for_llms.py                       <- builds md / docx / pdf copies of the notebooks
extract_alphamissense.py                 <- cuts the ABCA4 rows out of the 6.3 GB AlphaMissense file
fetch_external.py                        <- caches + checksums UniProt and AlphaFold data
sensitivity_esm_threshold.py             <- pre-registered sensitivity: varying the ESM1b cutoff
sensitivity_envision_substitution.py     <- pre-registered sensitivity: swapping the group-5 feature
sensitivity_small_sample.py              <- pre-registered sensitivities: restricted C grid, Firth fit
sensitivity_permutation_strata.py        <- stratified permutation null, beside the primary null
check_voice.py                           <- flags machine-sounding patterns in the notebook prose
exploratory_ecd1.py                      <- reproduces the post-hoc ECD1 findings
external/                                <- cached external reference data + provenance.json

figures/                                 <- generated plots
scripts/                                 <- exploratory scripts predating analysis.py
```

### Readable copies of the notebooks

`exports/` is **not tracked**, because everything in it is derived: the prose comes from the
`.py` sources and the numbers from the executed `.ipynb`, both of which are in the
repository. Committing a third copy would mean three representations that can disagree with
each other, and nothing checking them. Rebuild it in about four minutes:

```bash
python export_for_llms.py
```

That writes markdown, Word and PDF versions of all three notebooks, plus this README, the
analysis plan and the research notes, eighteen files in all. Figure images are replaced by text
descriptions carrying the real confidence intervals, since neither markdown nor PDF upload
carries a PNG usefully.

| Format | For |
|---|---|
| `.md` | NotebookLM (upload as separate sources so citations identify the document) |
| `.docx` / `.pdf` | Elsevier LeapSpace, or reading away from a machine |

Nothing checks that `exports/` matches the notebooks. Regenerate it after any change to a
notebook, or you will be reading an older analysis that looks current.

### External reference data

Two sources sit outside the three tracked data files and are pinned the same way:

| File | Source | Used for |
|---|---|---|
| `external/uniprot_P78363.json` | UniProt REST API | ECD1/ECD2/NBD domain boundaries |
| `external/AF-P78363-F1-model_v6.pdb` | AlphaFold DB | per-residue pLDDT (B-factor of the Cα atoms) |

`external/provenance.json` records the URL, access date, byte count and SHA-256 of each.
Version pinning has already mattered here. AlphaFold DB has moved from `model_v4`, which now
returns a 404, to `model_v6`, so the file name alone would not have been stable.

```bash
python fetch_external.py            # fetch what is missing, record provenance
python fetch_external.py --verify   # checksum the cache, exit 1 on any drift
python exploratory_ecd1.py          # regenerate the ECD1 numbers from the cache
```

Read `analysis_plan.md` before the notebooks. It records every methodological decision, why it
was made, and which ones were corrected during the work.

---

## Cohort construction

Every filtering step, with counts. The definition changed on 2026-09-24, on supervisor
instruction: Cornelis et al. is included, as expert-curated classifications, and VUS are removed
from every cohort, because without a reliable label there is no frame of reference for which tool
called a variant correctly. On 2026-09-28 the supervisor asked for AlphaMissense to be used as a
strict cutoff, so its ambiguous band is kept. The earlier definitions (primary cohorts 301 and
131) are kept as records in `analysis_plan.md`, and the 131 is fitted beside the primary in the
publication edition (§6.13).

```
  3,915   variants with biophysical features, all scored by both predictors
     │
     ├─ -455  COSMIC     (somatic cancer mutations - different biology)
     ├─ -812  VUS        (no reliable label to judge either tool against)
     ▼
  2,648   analysis cohort    1,803 benign · 845 pathogenic   (includes 51 Cornelis et al.)
     │
     ├─ apply published thresholds:  AlphaMissense >= 0.564  |  ESM1b <= -7.5
     ▼
    740   DISCORDANT  (1,908 concordant, discarded)
     │          82 AM-direction  ·  658 ESM-direction
     │
     │          263 of these score 0.34-0.564, AlphaMissense's ambiguous band;
     │          kept, as not pathogenic under the strict cutoff
     ▼
    740   with gnomAD         82 AM-direction · 658 ESM-direction   (8.0:1)
     │
     ├─ -503  gnomAD-sourced variants
     ▼
    237   PRIMARY COHORT      40 AM-direction · 197 ESM-direction   (4.9:1)
              at 190 distinct residue positions, 2 of them holding both directions
              28 of those positions carry an AM-direction variant  <- sets the feature budget
              composition: 96.2% pathogenic, 3.8% benign
```

The **28** sets the feature budget. At ten events per variable it would support at most two
features. The model keeps five, at 5.6 events per variable, because cutting down would drop
burial, a feature that had shown an effect, and dropping a feature for what it showed would be
post hoc. The shortfall is a stated limitation, checked by two sensitivities committed before any
model saw the new cohort: a restricted `C` grid (stronger shrinkage) and a Firth-penalised fit.
Cross-validation and bootstrapping group by **residue position**, because most features are
position-level and identical across substitutions at the same residue.

---

## Limitations

All the limitations are set out in Part 6 of each notebook. These two most affect how the
results should be read.

### The pre-registration cannot be independently verified

The plan was written before the first model was fitted, but version control was initialised only
after the first analysis was complete, and the 2026-09-17 sign correction was made after at least
one coefficient had been seen. Every design change from 2026-09-21 onward was committed before it
ran, but no versioned state shows the original predictions predating the results. A reader requiring verifiable
pre-registration should treat the confirmatory results as exploratory.

### The headline result is partly circular, and the notebooks measure how much

`DDmut_score` and `HH:1.50` are structure-derived; AlphaMissense conditions on structure. So
"destabilisation drives the AlphaMissense direction" may partly restate the predictor's
architecture rather than reveal a property of the variants.

The diagnostic asks how much better each feature explains one tool's scores than the other's,
as `R²(AlphaMissense ~ X) − R²(ESM1b ~ X)`, across all 2,648 dual-scored variants in the analysis
cohort, with 1,000 position-level resamples. Only features that move the two predictors
*differently* can predict which way they disagree.

| feature | asymmetry | 95% CI | main-model verdict |
|---|---|---|---|
| `DDmut_score` | **+0.088** | [+0.055, +0.124] | confirmed |
| `HH:1.50` | **+0.027** | [+0.005, +0.050] | not confirmed |
| `Consurf_score` | −0.001 | [−0.030, +0.028] | not confirmed |
| `MTR_score` | +0.001 | [−0.002, +0.006] | not confirmed |
| `Envision_deltaPI` | −0.004 | [−0.012, +0.004] | no prediction |

Both structural features have an asymmetry interval excluding zero, including burial, which the
model no longer confirms; the others span zero. The structural pair explains AlphaMissense's own
scores 0.099 [0.068, 0.132] better than ESM1b's, so the confirmed result sits exactly where the
architectural difference between the two tools lives. An architectural reading fits, and so
does a biological one in which ESM1b, being sequence-only, has a real structural blind spot. No
ABCA4 ground truth exists to separate them.

Two findings limit the damage. `Consurf_score` explains **35% of both tools' variance**, the
largest single R² in the diagnostic, and **contributes nothing to direction**. A model quietly
measuring pathogenicity rather than disagreement would be dominated by it; this one is not,
which is direct evidence the response variable behaves as specified. And `MTR_score`, proposed
as a route for population signal to re-enter, explains 0.2% of AlphaMissense and 0.1% of ESM1b.

### Other limitations

- The minority class is small: 40 variants at 28 positions, so five features run at 5.6 events
  per variable.
- The cohort is defined by clinical labels, and 96% of it is labelled pathogenic.
- The cohort was changed on 2026-09-28, after results on the earlier one had been presented. The
  earlier cohort is reported beside it.
- There is no experimental ground truth for ABCA4.
- About 97% of the benign labels come from gnomAD.
- Everything rests on a single protein.
- Where the feature-generation pipeline came from is still unconfirmed.

---

## Licensing and data provenance

**There is no `LICENSE` file, so default copyright applies and no reuse rights are granted.**
This is deliberate rather than an oversight: the code is straightforward to license, but the data
below is not, and shipping a permissive code licence next to redistribution-restricted data
invites the assumption that the licence covers both. The licence will be added once the data
terms are settled.

**The data files are a separate matter and are not covered by any code licence.** The variant
feature table was curated by the project supervisor and derives from public databases with their
own terms. One of them, **COSMIC**, restricts redistribution. Anyone reusing this repository
should check those terms independently rather than assuming the code licence extends to the data.

`AlphaMissense_aa_substitutions_P78363.tsv` is an extract of DeepMind's AlphaMissense release
(Cheng et al. 2023; Zenodo, doi:10.5281/zenodo.8208688), which is licensed CC BY-NC-SA 4.0. Its copyright and licence lines are kept at
the top of the file, as the licence requires.

---

## Citing

The analysis is unpublished. If you refer to it, cite this repository and note that the
confirmatory framing carries the pre-registration caveat above.
