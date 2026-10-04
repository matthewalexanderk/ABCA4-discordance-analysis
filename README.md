# Why do AlphaMissense and ESM1b disagree about ABCA4 variants?

AlphaMissense and ESM1b are two predictors of whether a missense variant causes disease. On
ABCA4, the gene behind Stargardt disease, they often disagree at their published cutoffs. Among
the variants that exactly one of them calls pathogenic, this analysis asks which features are
linked to which tool makes that call.

The outcome is the direction of the disagreement, which comes from the two tools' own calls. The
database labels play no part in it, so nothing here shows which tool is right.

## The analysis

`ABCA4_discordance_analysis.ipynb` is the whole analysis. It reads the data files listed below,
imports no project code, and runs from the top in about ten minutes on an 8-core machine, almost
all of it a bootstrap that repeats the whole feature selection 1,000 times in parallel. Its
sections:

- A. Background: ABCA4, variants of uncertain significance, and the two predictors
- B. Data curation, from the annotated variants to the primary cohort
- C. Candidate features, in families by what they measure
- D. Feature selection, made again inside every training split
- E. Model and nested validation
- F. Evaluation measures
- G. Results: performance, the features and k chosen in each fold, coefficients with a bootstrap
  that repeats the selection, SHAP values, ablation, correlations with each tool's score, a check
  on the tie-breaking noise, and the Brier score and calibration of the two tools against the
  labels
- H. ECD1, a post hoc description
- I. Limitations

`analysis_plan.md` records the design and the results, with dates. The notebook's design was
committed before any model in it was fitted ("Single-notebook rebuild, 2026-10-01, design
committed before fitting" and, for the feature selection that runs inside each training split,
"Supervisor revisions, 2026-10-04, design committed before fitting"). The results are in "Results
of the single-notebook rebuild, 2026-10-01" and "Results of the supervisor revisions,
2026-10-04". The five features of the 2026-10-01 design stay in the notebook as a reference
model. Both designs were written after earlier results had been seen, so each is a revised
design. The Brier score and calibration, which the 2026-10-04 design gave to the disagreement
model, moved to the two tools in section G7 ("Calibration moved from the disagreement model to the
two tools, 2026-10-05, design committed before running"; results in "Results of the tool
calibration, 2026-10-05"). Read the plan alongside the notebook.

## Running it

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m ipykernel install --user --name abca4 --display-name "Python (abca4)"

jupyter nbconvert --to notebook --execute --inplace \
    --ExecutePreprocessor.kernel_name=abca4 --ExecutePreprocessor.record_timing=False \
    ABCA4_discordance_analysis.ipynb
jupyter nbconvert --to notebook --inplace \
    --CoalesceStreamsPreprocessor.enabled=True ABCA4_discordance_analysis.ipynb
```

The first nbconvert command runs the notebook without recording how long each cell took. The
second joins printed output that the kernel can split into pieces. With both, rerunning the
unchanged notebook left the file byte-for-byte the same on the machine it was built on (macOS
26.5.2, arm64, Python 3.12.11). It has not been checked on another platform. Every random step
uses seed 42, and the bootstrap gives each resample its own seed.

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
- `requirements.txt`: the exact versions the notebook was run with.
- `fetch_external.py`: fetches the files in `external/` and checksums them.
- `extract_alphamissense.py`: cuts the ABCA4 rows out of DeepMind's full AlphaMissense file.
- `literature/research_notes.md`: notes on the literature, with how each claim was checked.
- `slides/qa_render.py`: an approximate slide renderer that reports text too long for its box.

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
