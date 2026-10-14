# ABCA4 variants on which AlphaMissense and ESM1b disagree

AlphaMissense and ESM1b are two predictors of whether a missense variant causes disease. On
ABCA4, the gene behind Stargardt disease, they often disagree at their published cutoffs. Among
the variants that exactly one of them calls pathogenic, this analysis asks which features are
linked to which tool makes that call.

The outcome is the direction of the disagreement, which comes from the two tools' own calls. The
database labels play no part in it, so nothing here shows which tool is right.

## The analysis

The analysis is `ABCA4_discordance_analysis_reviewable.ipynb`. It imports no project code. Beside it,
`inputs/` holds the data it reads, `results/` the saved fitted models and `report/` the tables and
figures computed from them. Keep the notebook's file name: it checks its own code cells by name.
The sections:

- A. Background: ABCA4, variants of uncertain significance, the two predictors and ECD1
- B. Data curation, from the annotated variants to the primary cohort
- C. Candidate features: 133, in seven families by what they measure
- D. Feature selection inside every training set: correlation and VIF filters and a bounded
  history-guided search over feature subsets
- E. Logistic regression (L1, L2, elastic net and unpenalised) and nested validation grouped by
  residue position
- F. Evaluation measures, and how the models are interpreted: held-out SHAP, family ablation and
  a position bootstrap
- G. Results: held-out performance, selection stability and coefficients, SHAP values, family
  ablation, relationships with each tool's score, conditional ranges, and the two tools' ROC and
  precision-recall curves against the reference labels
- H. ECD1, a post hoc description, with ECD1 membership alone set beside the model
- I. Limitations

### The AlphaMissense vs VESM version

`ABCA4_discordance_analysis_vesm.ipynb` repeats the analysis with VESM, a protein language model
derived from the ESM family (Dinh et al. 2026), in place of ESM1b. Everything else is the same:
cohort rules, candidate features, selection, search budget, models, seeds, folds and measures. VESM
has no published cutoff on the raw score, so it is called pathogenic at −8.389 or lower, where the
calibration released by its authors reaches a probability of 0.5. Its fits are in `results_vesm/`
and its tables and figures in `report_vesm/`. The same analysis at a cutoff matched to ESM1b's
pathogenic rate (−6.72) is kept as a sensitivity analysis in `results_vesm_ratematched/` and
`report_vesm_ratematched/`. The VESM scores come from MissenseDB and are stored in
`inputs/missensedb/`.

By default the notebook checks the saved fits in `results/` against their hashes and reuses them,
so it does not repeat model selection. The fits are joblib pickles: load them only from this
repository, where their hashes are checked, and with the pinned scikit-learn version.

`analysis_plan.md` records the design and the results, with dates. This analysis is in "Joint
subset and model search, ECD1 as a candidate, family ablation and raw tool ranking, 2026-10-07"
and "Results of the joint subset and model search, 2026-10-07". The specification was written
before the fits but committed after them, and the design, including ECD1 as a candidate, was
informed by earlier results on the same data, so the analysis is exploratory. Read the plan
alongside the notebook.

## Running it

From the repository root, with Python 3.12:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m ipykernel install --user --name abca4-reviewable
.venv/bin/jupyter nbconvert --to notebook --execute --inplace \
    --ExecutePreprocessor.kernel_name=abca4-reviewable --ExecutePreprocessor.timeout=-1 \
    ABCA4_discordance_analysis_reviewable.ipynb
```

Two switches in section B1 change what runs: `REBUILD_REPORT = True` recomputes the tables and
figures from the saved fits, and `RECOMPUTE_MODELS = True` repeats the whole fitting into new
`reproduced_results/` and `reproduced_report/` folders. Both are `False` by default.

## Data

The data files are in `inputs/`, once each.

| File | What it holds |
|---|---|
| `ABCA4_mutations_annotated_with_features.csv` | 3,915 ABCA4 missense variants in 137 columns: the variant, its position, clinical significance, source and annotation, and the features. Curated by the project supervisor. |
| `ESM1b-P78363.csv` | 45,460 ESM1b scores |
| `AlphaMissense_aa_substitutions_P78363.tsv` | 43,187 AlphaMissense scores, the ABCA4 rows of DeepMind's proteome-wide release, cut out by `extract_alphamissense.py` |
| `external/uniprot_P78363.json` | UniProt's entry for ABCA4, the source of ECD1's boundaries in section H |
| `missensedb/VESM-P78363.csv` | 43,187 VESM-3B scores for ABCA4, derived from the MissenseDB records by `fetch_external.py --missensedb` |
| `missensedb/missensedb_P78363_positions.json` | MissenseDB v2.0 records for every ABCA4 position (Xu et al.; doi:10.5281/zenodo.20926851; CC BY 4.0), with their provenance in `missensedb/provenance.json` |
| `external/AF-P78363-F1-model_v6.pdb` | AlphaFold's model of ABCA4, cached for the earlier analysis; the notebook does not use it |

Section B2 prints the SHA-256 of every file in `inputs/` and checks ECD1's boundaries in the
UniProt file; the saved run records the hashes of the inputs it was fitted on, and the notebook
stops if they differ. `external/provenance.json` records the URL, access date, size and SHA-256 of
both external files, and `python fetch_external.py --verify` checks them against that record.

## Other files

- `analysis_plan.md`: the design, every decision and the results, with dates.
- `requirements.txt`: the exact versions the notebook was run with.
- `fetch_external.py`: fetches the files in `inputs/external/` and, with `--missensedb`, those in
  `inputs/missensedb/`, and checksums them.
- `extract_alphamissense.py`: cuts the ABCA4 rows out of DeepMind's full AlphaMissense file.
- `literature/research_notes.md`: notes on the literature, with how each claim was checked.

## The earlier analyses

The earlier mutual-information design, which ranked features by mutual information and kept the
top k (`ABCA4_discordance_analysis.ipynb`), is no longer in the working tree. The annotated tag
`checkpoint-mi-topk` marks the last commit that holds it. Its numbers differ from the current
analysis because the design changed; `analysis_plan.md` records why.

From 2026-09-17 to 2026-09-28 the analysis was three notebook editions built on one module,
`abca4_core.py`, with an equivalence test that continuous integration ran on every push. It was
replaced by the single notebook and removed from master. The git tag `v21-record` marks the
state the v21 deck was built from. `analysis_plan.md` keeps the earlier design and results, and
its results entry of 2026-10-01 sets their numbers beside the notebook's, with the decision
behind each difference. The declared-parameters block at the end of the plan governed
`abca4_core.py` only, and nothing checks it now.

## Limitations

Section I of the notebook sets out what the results cannot show. Read it before citing anything.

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

## Citing

The analysis is unpublished. If you refer to it, cite this repository and note that its design
was revised after the earlier results had been seen (analysis plan, 2026-10-01 and 2026-10-04).
