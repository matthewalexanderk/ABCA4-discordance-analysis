# ABCA4 variants on which AlphaMissense and ESM1b disagree

AlphaMissense and ESM1b are two predictors of whether a missense variant causes disease. On
ABCA4, a gene associated with Stargardt disease, they often disagree at their published cutoffs.
Among the variants that exactly one of them calls pathogenic, this project asks where in the
protein the disagreements fall and which features are linked to which tool makes the call.

The outcome is the direction of the disagreement, which comes from the two tools' own calls. The
reference labels only restrict which variants are studied, so nothing here shows which tool is
right. The analysis is exploratory: the first exocytoplasmic domain (ECD1), the main finding, was
identified while exploring these data, and independent validation has not been done.

## Start here

| To read | Open |
|---|---|
| The working edition implementing the publication audit | [`manuscript/audit_revision_2026-10-18/`](manuscript/audit_revision_2026-10-18/) |
| The preserved arXiv review checkpoint | [`manuscript/arxiv_draft_2026-10-18/`](manuscript/arxiv_draft_2026-10-18/) |
| The preserved publication manuscript and supplement | [`manuscript/publication_draft_2026-10-18/`](manuscript/publication_draft_2026-10-18/) |
| Historical manuscript editions and their roles | [`manuscript/README.md`](manuscript/README.md) |
| The historical full-length manuscript with the complete robustness write-up | [`manuscript/ABCA4_discordance_manuscript_robustness_2026-10-16.pdf`](manuscript/ABCA4_discordance_manuscript_robustness_2026-10-16.pdf) and its [Markdown source](manuscript/ABCA4_discordance_manuscript_robustness_2026-10-16.md) |
| The analysis, as a manuscript with its code | [`ABCA4_discordance_analysis_combined.ipynb`](ABCA4_discordance_analysis_combined.ipynb) |
| The same notebook with the robustness results added | [`revision/ABCA4_discordance_analysis_combined_robustness.ipynb`](revision/ABCA4_discordance_analysis_combined_robustness.ipynb) |
| Every design decision and result, with dates | [`analysis_plan.md`](analysis_plan.md) |
| Current submission-readiness checklist | [`manuscript/audit_revision_2026-10-18/submission_readiness.md`](manuscript/audit_revision_2026-10-18/submission_readiness.md) |
| Provenance findings and proposed future-work protocols | [`publication/README.md`](publication/README.md) |

The current manuscript's Table 2 reports the same four primary and supporting procedures in two
panels: mean outer-fold ROC-AUC and pooled average precision in Table 2A, and pooled held-out MCC,
F1, sensitivity (recall), specificity, precision and balanced accuracy at the fixed model-score
threshold of 0.5 in Table 2B. These metrics describe disagreement direction, not clinical
pathogenicity. Five-fold position-grouped nested validation and the original analysis are unchanged.

## How the pieces fit

1. **Frozen analysis runs.** Each notebook at the top level is one analysis, with its saved fitted
   models in a `results_*` folder and its tables and figures in a `report_*` folder. Each checks its
   own code, inputs and saved fits against stored hashes, so its file name and folder layout must
   not change.
2. **The combined notebook** presents the main run (`extended`) as a manuscript, reusing its saved
   fits from `results_extended/` and adding the descriptive ECD1 follow-up. It writes to
   `report_combined/`, which is created when it runs.
3. **Verification.** [`verification/`](verification/README.md) re-executes the combined notebook from
   the saved fits; all 21 tables matched the frozen reports byte for byte. No model was refitted
   from scratch.
4. **Robustness revision.** [`revision/`](revision/README.md) holds a separately specified set of
   checks on the regional pattern: 44 threshold and cohort scenarios, removal of each position,
   structurally resolved variants only, and sequence-block grouping of a fixed one-feature model.
   Its results are archived in `revision/results/` and summarised in
   [`revision/robustness_results_2026-10-16.md`](revision/robustness_results_2026-10-16.md).
5. **Manuscript.** [`manuscript/audit_revision_2026-10-18/`](manuscript/audit_revision_2026-10-18/)
   holds the current journal-neutral article, supplement, renderer and readiness checklist.
   The 17 October 2026 edition and full-length manuscript remain historical checkpoints at their
   original paths. The publication document checks depend on those sources and original figures;
   see the [manuscript map](manuscript/README.md) before moving or removing any of them.

## The analysis runs

| Notebook | Role | Saved fits | Tables and figures |
|---|---|---|---|
| `ABCA4_discordance_analysis_extended.ipynb` | Main analysis: ESM1b, 148 candidates | `results_extended/` | `report_extended/` |
| `ABCA4_discordance_analysis_reviewable.ipynb` | Baseline: ESM1b, 133 candidates | `results/` | `report/` |
| `ABCA4_discordance_analysis_penalised.ipynb` | Penalised regression on all candidates, without the subset search | `results_penalised/` | `report_penalised/` |
| `ABCA4_discordance_analysis_vesm.ipynb` | VESM in place of ESM1b, 133 candidates | `results_vesm/` | `report_vesm/` |
| `ABCA4_discordance_analysis_vesm_extended.ipynb` | VESM in place of ESM1b, 148 candidates | `results_vesm_extended/` | `report_vesm_extended/` |
| — (not in the repository; see below) | VESM at −6.72, matched to ESM1b's pathogenic-call rate, 133 candidates | `results_vesm_ratematched/` | `report_vesm_ratematched/` |
| `ABCA4_ecd1_followup.ipynb` | Original standalone ECD1 follow-up, now included in the combined notebook | — | `report_ecd1_followup/` |

The main cohort is 237 discordant variants at 190 residue positions: 40 AlphaMissense-only and
197 ESM1b-only. Feature subsets and logistic-regression penalties are chosen jointly inside
nested cross-validation grouped by residue position. VESM has no published cutoff on its raw
score, so it is called pathogenic at −8.389, where its authors' released calibration reaches 0.5.

The rate-matched VESM run came from a version of the VESM notebook with the cutoff set to
−6.72 that was never committed. `results_vesm_ratematched/RUN_MANIFEST.json` records that
notebook's SHA-256 and code hash, which match no committed notebook, so the saved fits and
tables can be checked but the run cannot be re-executed from this repository.

## Reproducing

From the repository root, with Python 3.12.11:

```bash
python -m pip install -r requirements.txt
python -m ipykernel install --user --name abca4-repro
python verification/verify_combined.py
python revision/run_robustness.py
```

The first two commands install the pinned environment and register the `abca4-repro` kernel
that the verifier runs the notebook with. `verify_combined.py` re-executes the combined
notebook from the saved fits, and `run_robustness.py` runs the robustness revision; it
refuses to overwrite existing output folders. Both run in GitHub Actions (`.github/workflows/`). Preserve the frozen analysis notebooks and saved results. For a complete primary refit, use an
isolated working copy and the [refit plan](publication/primary_refit_plan.md); do not execute or
overwrite the installed checkpoints in place. The notebook switch `RECOMPUTE_MODELS = True`
requests model fitting; by default saved fits are checked against their hashes and reused.

The saved fits are joblib pickles. Load them only from this repository, where their hashes are
checked, and with the pinned scikit-learn version.

## Data

Every input is in `inputs/`, once.

| File | What it holds |
|---|---|
| `ABCA4_mutations_annotated_with_features.csv` | 3,915 ABCA4 missense variants with their clinical significance, source and 132 numeric features. Curated table supplied for this project. |
| `ABCA4_mutations_annotated_with_features_domains_mtr3d.csv` | The same table with domain and MTR3D-AF2 features appended; an intermediate step, built by `add_domain_mtr3d_features.py` and used as the input to `add_structure_features.py` |
| `ABCA4_mutations_annotated_with_features_domains_mtr3d_structure.csv` | The same table with domain, MTR3D-AF2 and cryo-EM structure features appended; read by the main analysis |
| `AlphaMissense_aa_substitutions_P78363.tsv` | AlphaMissense scores for ABCA4, cut from DeepMind's release by `extract_alphamissense.py` |
| `ESM1b-P78363.csv` | ESM1b scores for ABCA4 |
| `missensedb/` | VESM-3B scores and MissenseDB v2.0 records (doi:10.5281/zenodo.20926851; CC BY 4.0) |
| `mtr3daf2/` | MTR3D-AF2 scores for ABCA4 |
| `structures/` | The cryo-EM structures used for the structure features, with checksums |
| `uniprot_live/` | Dated UniProt snapshot used for the domain boundaries |
| `structure_features_by_position.csv`, `ecd1_contacts_by_position.csv` | Structure features and ECD1 contacts by residue |
| `external/` | An earlier UniProt entry and AlphaFold model, with provenance |

Each derived table has a `.provenance.json` beside it recording its inputs and checksums. The
scripts that build them are `add_domain_mtr3d_features.py`, `add_structure_features.py`,
`ecd1_contacts.py` and `fetch_external.py`; the structure scripts need Biopython, which is not
in `requirements.txt`.

## Earlier analyses

Superseded designs are kept in git history, not in the working tree. The tag `checkpoint-mi-topk`
marks the earlier mutual-information design, `v21-record` the state an earlier presentation was
built from, and `esm1b-final` the frozen 133-candidate baseline. Their numbers differ from the
current analysis because the design changed; `analysis_plan.md` records why. The
declared-parameters block at the end of the plan governed a removed module and is not checked by
anything.

## Licensing and data provenance

**There is no `LICENSE` file, so default copyright applies and no reuse rights are granted.** The
code would be simple to license, but the data are not, and a permissive code licence beside
redistribution-restricted data invites the assumption that it covers both. A licence will be
added once the data terms are settled.

The variant feature table derives from public databases with their own terms; one of them,
COSMIC, restricts redistribution. The AlphaMissense extract comes from DeepMind's release
(Cheng et al. 2023; doi:10.5281/zenodo.8208688), licensed CC BY-NC-SA 4.0; its copyright and
licence lines are kept at the top of the file. Check each source's terms before reusing any data.

## Citing

The work is unpublished. If you refer to it, cite this repository and note that the analysis is
exploratory and that its design was revised after earlier results had been seen.
