# Modelling the direction of AlphaMissense/ESM1b disagreement in ABCA4

AlphaMissense and ESM1b are two computational predictors of whether a missense variant causes
disease. On **ABCA4** — the gene behind Stargardt disease — they disagree about **28% of
variants** at their published thresholds.

This project asks **which biophysical properties predict the direction of that disagreement**:
whether AlphaMissense calls a variant pathogenic and ESM1b does not, or the reverse.

> **The response variable is the direction of disagreement, not pathogenicity.** This analysis
> does not predict whether variants cause disease, and it cannot determine which predictor is
> correct — there is no experimental ground truth for ABCA4.

---

## Headline result

| | |
|---|---|
| Discordant variants (post-exclusion) | **958** of 3,405 (28.1%) |
| Primary modelling cohort | **301** (without gnomAD, ambiguous band excluded) |
| Cross-validated ROC-AUC | **0.833 ± 0.025** |
| Permutation null | 0.498 ± 0.075, **p < 0.005** (0 of 200 shuffles reached the observed value, so this is the resolution floor) |

**Confirmed** (predicted in advance, interval excludes zero): destabilising variants and buried
positions favour the AlphaMissense direction.

**Not confirmed**: both evolutionary predictions. Conservation shows small, specification-dependent
evidence of running *opposite* to prediction — reported as exploratory.

⚠️ **Read the limitations before citing anything.** The pre-registration cannot be independently
verified (see below), and the structural result is partly circular — measured, not merely
suspected: see the limitation below for how much.

---

## The three notebooks

This repository contains the **same analysis three times**, for different readers. All three
produce identical numbers, and `test_equivalence.py --notebooks` checks that they do.

| Notebook | For | Assumes |
|---|---|---|
| **`ABCA4_discordance_analysis_PUBLICATION.ipynb`** | examiners and reviewers — methods, results, robustness, limitations | familiarity with the field |
| **`ABCA4_discordance_analysis.ipynb`** | readers with some quantitative background | basic familiarity with statistics |
| **`ABCA4_discordance_analysis_BEGINNER.ipynb`** | readers with **no** background at all | nothing — no Python, statistics or biology |

The **publication edition** is the formal record, and the only one that runs the two
pre-registered sensitivity analyses live (§6.7–6.8); the teaching editions describe them and
point there rather than repeating their numbers. The **beginner edition** translates every code
block into plain English, works the regression arithmetic by hand for one variant, and explains
concepts with physical analogies. **No result, caveat or limitation is softened** — only the
path to understanding them differs.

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

# 3. Or regenerate and execute the notebook  (~30 min each; the publication edition ~40,
#    because it also runs the two sensitivity analyses)
jupytext --to notebook --set-kernel abca4 -o ABCA4_discordance_analysis.ipynb analysis.py
jupyter nbconvert --to notebook --execute --inplace \
    --ExecutePreprocessor.kernel_name=abca4 ABCA4_discordance_analysis.ipynb
```

**Run cells top to bottom.** Several depend on objects created earlier; executing out of order
will fail or, worse, silently use stale values.

`RANDOM_STATE = 42` is fixed throughout. On the recorded platform the numbers reproduce bit for
bit, and cross-platform reproduction has been **measured rather than assumed**: continuous
integration runs the same check on Linux with OpenBLAS, against a reference recorded on macOS
with Accelerate.

The result of that comparison:

| | |
|---|---|
| Cohort counts, selected features, `final_C`, final coefficients | identical |
| Cross-validated ROC-AUC, mean and SD | identical |
| Permutation null — observed, null mean, p-value | identical |
| `bootstrap_excludes_0` — every confidence-interval verdict | identical |
| `bootstrap_mean` — five coefficients | agree to `1.2e-5` |

Only the bootstrap means move, and only in the fifth decimal place. They are the one quantity
that aggregates 1,000 independently refitted models, so `lbfgs` converging fractionally
differently under another BLAS accumulates there; nothing deterministic drifts at all. Against
coefficients of order 0.2–0.8 that is about one part in 10⁵, and **no interpretation changes**.

`test_equivalence.py` therefore compares to `1e-6` everywhere, with `1e-4` for `bootstrap_mean`
alone — roughly eight times the observed drift, still tight enough to catch anything that would
move a third decimal place. Each notebook prints its own environment record and SHA-256 checksums of all three input
files at the top, so a mismatch is detectable rather than silent.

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
AlphaMissense-Search-P78363.tsv               <- 43,168 AlphaMissense scores

export_for_llms.py                       <- builds md / docx / pdf copies of the notebooks
fetch_external.py                        <- caches + checksums UniProt and AlphaFold data
sensitivity_esm_threshold.py             <- pre-registered sensitivity: varying the ESM1b cutoff
sensitivity_envision_substitution.py     <- pre-registered sensitivity: swapping the group-5 feature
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
analysis plan and the research notes — eighteen files. Figure images are replaced by text
descriptions carrying the real confidence intervals, since neither markdown nor PDF upload
carries a PNG usefully.

| Format | For |
|---|---|
| `.md` | NotebookLM — upload as separate sources so citations identify the document |
| `.docx` / `.pdf` | Elsevier LeapSpace, or reading away from a machine |

**Nothing verifies that `exports/` matches the notebooks.** Regenerate after any change to a
notebook, or you will be reading an older analysis that looks current.

### External reference data

Two sources sit outside the three tracked data files and are pinned the same way:

| File | Source | Used for |
|---|---|---|
| `external/uniprot_P78363.json` | UniProt REST API | ECD1/ECD2/NBD domain boundaries |
| `external/AF-P78363-F1-model_v6.pdb` | AlphaFold DB | per-residue pLDDT (B-factor of the Cα atoms) |

`external/provenance.json` records the URL, access date, byte count and SHA-256 of each.
Version pinning is not hypothetical here — AlphaFold DB has already moved from `model_v4`,
which now returns a 404, to `model_v6`, so the file name alone would not have been stable.

```bash
python fetch_external.py            # fetch what is missing, record provenance
python fetch_external.py --verify   # checksum the cache, exit 1 on any drift
python exploratory_ecd1.py          # regenerate the ECD1 numbers from the cache
```

**Read `analysis_plan.md` before the notebooks.** It records every methodological decision, why it
was made, and — importantly — the ones that were corrected during the work.

---

## Cohort construction

Every filtering step, with counts:

```
  3,915   variants with biophysical features
     │
     ├─  -4   no AlphaMissense score (position 1; AlphaMissense starts at position 2)
     ▼
  3,911   scored by both predictors
     │
     ├─ -455  COSMIC     (somatic cancer mutations - different biology)
     ├─  -51  Cornelis   (re-classified under a different framework)
     ▼
  3,405   analysis cohort
     │
     ├─ apply published thresholds:  AlphaMissense >= 0.564  |  ESM1b <= -7.5
     ▼
    958   DISCORDANT  (2,447 concordant, discarded)
     │         106 AM-direction  ·  852 ESM-direction
     │
     ├─ -311  AlphaMissense ambiguous band (0.34-0.564), which its authors
     │        state is poorly calibrated
     ▼
    647   with gnomAD        106 AM-direction · 541 ESM-direction   (5.1:1)
     │
     ├─ -346  gnomAD-sourced variants
     ▼
    301   PRIMARY COHORT      64 AM-direction · 237 ESM-direction   (3.7:1)
              at 262 distinct residue positions
              52 of those positions carry an AM-direction variant  <- sets the feature budget
              composition: 56.8% VUS, 41.5% pathogenic, 1.7% benign
```

The **52** is why the model uses only five features: at ten events per variable, 52 independent
minority-class units supports five. Cross-validation and bootstrapping group by **residue
position**, because most features are position-level and identical across substitutions at the
same residue.

---

## Limitations

Stated fully in Part 6 of either notebook. The two that most affect how the results should be
read:

**The pre-registration cannot be independently verified.** The plan was fixed before any model was
fitted, but version control was initialised only after the analysis was complete, so no versioned
state exists in which the plan predates the results. A reader requiring verifiable
pre-registration should treat the confirmatory results as exploratory.

**The headline result is partly circular, and the notebooks measure how much.**
`DDmut_score` and `HH:1.50` are structure-derived; AlphaMissense conditions on structure. So
"destabilisation drives the AlphaMissense direction" may partly restate the predictor's
architecture rather than reveal a property of the variants.

The diagnostic asks how much better each feature explains one tool's scores than the other's —
`R²(AlphaMissense ~ X) − R²(ESM1b ~ X)` — across all 3,405 dual-scored variants, with 1,000
position-level resamples. Only features that move the two predictors *differently* can predict
which way they disagree.

| feature | asymmetry | 95% CI | main-model verdict |
|---|---|---|---|
| `DDmut_score` | **+0.083** | [+0.054, +0.114] | confirmed |
| `HH:1.50` | **+0.029** | [+0.006, +0.051] | confirmed |
| `Consurf_score` | +0.003 | [−0.022, +0.028] | not confirmed |
| `MTR_score` | +0.002 | [−0.001, +0.005] | not confirmed |
| `Envision_deltaPI` | −0.004 | [−0.012, +0.004] | no prediction |

Every confirmed feature has an interval excluding zero; every unconfirmed one spans it. The
structural pair explains AlphaMissense's own scores 0.094 [0.063, 0.125] better than ESM1b's,
so the confirmed result sits exactly where the architectural difference between the two tools
lives. An architectural reading and a biological one — that ESM1b, being sequence-only, has a
real structural blind spot — both fit, and no ABCA4 ground truth exists to separate them.

Two findings limit the damage. **`Consurf_score` explains 34% of both tools' variance** — the
largest single R² in the diagnostic — **and contributes nothing directional.** A model quietly
measuring pathogenicity rather than disagreement would be dominated by it; this one is not,
which is direct evidence the response variable behaves as specified. And `MTR_score`, proposed
as a route for population signal to re-enter, explains 0.2% of AlphaMissense and 0.0% of ESM1b.

Also: small minority class (n=64), no experimental ground truth for ABCA4, benign labels ~97%
gnomAD-derived, a single protein, and unconfirmed provenance for the feature-generation pipeline.

---

## Licensing and data provenance

**There is no `LICENSE` file, so default copyright applies and no reuse rights are granted.**
This is deliberate rather than an oversight: the code is straightforward to license, but the data
below is not, and shipping a permissive code licence next to redistribution-restricted data
invites the assumption that the licence covers both. The licence will be added once the data
terms are settled.

**The data files are a separate matter and are not covered by any code licence.** The variant
feature table was curated by the project supervisor and derives from public databases with their
own terms — notably **COSMIC**, which restricts redistribution. Anyone reusing this repository
should check those terms independently rather than assuming the code licence extends to the data.

---

## Citing

The analysis is unpublished. If you refer to it, cite this repository and note that the
confirmatory framing carries the pre-registration caveat above.
