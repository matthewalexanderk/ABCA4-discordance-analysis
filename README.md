# Why do AlphaMissense and ESM1b disagree about ABCA4 variants?

AlphaMissense and ESM1b are two predictors of whether a missense variant causes disease. On
ABCA4, the gene behind Stargardt disease, they often disagree at their published cutoffs. Among
the variants that exactly one of them calls pathogenic, this analysis asks which features are
linked to which tool makes that call.

The outcome is the direction of the disagreement, which comes from the two tools' own calls. The
database labels play no part in it, so nothing here shows which tool is right.

## The analysis

The analysis is
`revision_planning_2026-10-05/implementation_2026-10-07/ABCA4_discordance_analysis_reviewable.ipynb`.
It imports no project code. `deliverables/ABCA4_discordance_analysis_reviewable.html` beside it is
a reading view of the same notebook, with the long code blocks folded away, and
`deliverables/START_HERE.md` describes the delivery and how to run it. The notebook in the project
root, `ABCA4_discordance_analysis.ipynb`, is not the current analysis: it is a checkpoint of the
earlier mutual-information design, kept for comparison. The sections:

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
- H. ECD1, a post hoc description
- I. Limitations

By default the notebook checks the saved fits in `results/` against their hashes and reuses them,
so it does not repeat model selection.

`analysis_plan.md` records the design and the results, with dates. This analysis is in "Joint
subset and model search, ECD1 as a candidate, family ablation and raw tool ranking, 2026-10-07"
and "Results of the joint subset and model search, 2026-10-07". The specification was written
before the fits but committed after them, and the design, including ECD1 as a candidate, was
informed by earlier results on the same data, so the analysis is exploratory. Read the plan
alongside the notebook.

`ABCA4_discordance_analysis.ipynb` in the project root is kept as the checkpoint of the earlier
design, which ranked features by mutual information and kept the top k. It is not the current
analysis. Do not run it in place.

## Running it

From the implementation folder, or from the `ABCA4_reviewable_analysis` folder of the delivery
zip, with Python 3.12:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r deliverables/requirements-reviewable.txt
.venv/bin/python -m ipykernel install --user --name abca4-reviewable
.venv/bin/jupyter nbconvert --to notebook --execute --inplace \
    --ExecutePreprocessor.kernel_name=abca4-reviewable --ExecutePreprocessor.timeout=-1 \
    ABCA4_discordance_analysis_reviewable.ipynb
```

In the delivery folder the requirements file sits beside the notebook, so drop `deliverables/`.
`START_HERE.md` explains the two switches in section B1 that rebuild the report or repeat the
whole fitting.

## Data

| File | What it holds |
|---|---|
| `ABCA4_mutations_annotated_with_features.csv` | 3,915 ABCA4 missense variants in 137 columns: the variant, its position, clinical significance, source and annotation, and the features. Curated by the project supervisor. |
| `ESM1b-P78363.csv` | 45,460 ESM1b scores |
| `AlphaMissense_aa_substitutions_P78363.tsv` | 43,187 AlphaMissense scores, the ABCA4 rows of DeepMind's proteome-wide release, cut out by `extract_alphamissense.py` |
| `external/uniprot_P78363.json` | UniProt's entry for ABCA4, the source of ECD1's boundaries in section H |
| `external/AF-P78363-F1-model_v6.pdb` | AlphaFold's model of ABCA4, cached for the earlier analysis; the notebook does not use it |

The notebook prints the SHA-256 of the three data files at the top, and section H checks the
UniProt file against `external/provenance.json`, which records the URL, access date, size and
SHA-256 of both external files. `python fetch_external.py --verify` checks the cache against
that record.

## Other files

- `analysis_plan.md`: the design, every decision and the results, with dates.
- `requirements.txt`: the exact versions the checkpoint notebook in the project root was run with.
- `fetch_external.py`: fetches the files in `external/` and checksums them.
- `extract_alphamissense.py`: cuts the ABCA4 rows out of DeepMind's full AlphaMissense file.
- `literature/research_notes.md`: notes on the literature, with how each claim was checked.

## The earlier analysis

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
