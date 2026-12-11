# ABCA4 missense variants: what is associated with which tool calls a variant pathogenic

AlphaMissense and ESM1b disagree on about one in four labelled ABCA4 missense variants. This repository asks two
questions, each answered by a separate model:

1. **Concordant model.** Among the variants on which the tools agree, which features separate "both call pathogenic"
   from "neither does"?
2. **Discordant model.** Among the variants that exactly one tool calls pathogenic, which features are associated with
   which tool makes the call? The outcome is the direction of disagreement (1 = AlphaMissense only), not pathogenicity.

The analysis cannot say which tool is correct. Its findings are associations in fitted models. The ECD1 pattern and the
comparisons with a position-only model were examined after the first results were seen, so they are exploratory and
not confirmatory.

## Findings in brief

All numbers are mean held-out ROC-AUC over five position-grouped folds, from the tables in `results/`.

- **Agreement tracks conservation.** The concordant model (668 variants) reaches 0.978 (SD 0.007). Removing the
  conservation family lowers it by 0.096. A high value is expected, because both tools use evolutionary information,
  but this was not tested. The outcome also overlaps with the reference labels, so the score is not a pure measure of
  agreement.
- **The direction of disagreement tracks location.** The discordant model (237 variants) reaches 0.844 (SD 0.089, fold
  range 0.74 to 0.98, about eight positives per test fold). The domain indicators alone reach 0.851 and a smooth
  function of residue position alone 0.843. Adding the descriptors to position changes the score by about +0.02
  (+0.020 against position alone, +0.019 against the full model), which the folds cannot distinguish from no change.
- **ECD1.** 35 of the 40 AlphaMissense-only variants lie in the first extracellular domain, where ESM1b calls 56% of
  variants pathogenic against 84% elsewhere and AlphaMissense calls 56% against 61%. Because the discordant cohort
  holds only one-tool calls, fewer ESM1b calls in ECD1 produce AlphaMissense-only variants there whether or not
  AlphaMissense detects anything specific. The data cannot say whether ESM1b under-calls or AlphaMissense over-calls.

## Design in brief

- **Calls.** AlphaMissense pathogenic at a score of 0.564 or higher; ESM1b pathogenic at a score of -7.5 or lower. An
  AlphaMissense score below 0.564 is not called pathogenic, which is not the same as benign.
- **Cohort.** 905 labelled variants (845 pathogenic, 60 benign). Variants of uncertain significance and variants whose
  label comes from gnomAD are excluded from every analysis. The reference labels are taken as given and not verified.
  The tools agree on 668 variants (499 both call pathogenic, 169 neither) and disagree on 237 (40 AlphaMissense only,
  197 ESM1b only).
- **Features.** 140 features in five families, assigned by feature name: domain (7), conservation (7), population
  constraint (2), structure-based (113) and substitution and sequence properties (11). They include the seven domain
  indicators and the MTR3D-AF2 tolerance score at 14 angstrom; the others are descriptors in the variant table. Neither
  tool's score is a feature.
- **Model.** Elastic-net logistic regression (`l1_ratio` 0.5, saga, balanced class weights). Missing values, constant
  features, correlation (|r| 0.90) and VIF (10) filters and scaling are refitted inside every training fold. The
  penalty is chosen by the one-standard-error rule on inner folds.
- **Evaluation.** Nested cross-validation, five outer folds grouped by residue position, seed 42. Position grouping keeps
  a residue's variants together but leaves neighbouring residues in training, so the estimate is an interpolation
  within ABCA4, not performance on new regions or genes.
- **Ablation.** Each family is removed in turn and the whole pipeline refitted on the same folds. Single-family runs
  keep one family at a time. Both are descriptive.
- **Explanations.** SHAP values (linear explainer) on each fold's held-out variants. They describe the fitted models,
  not either tool.

## Layout

| Path | Content |
|---|---|
| `scripts/` | Analysis scripts |
| `src/abca4_discordance/` | Cohort, filters, splitting, nested cross-validation, metrics and evaluation code |
| `data_pipeline/` | Scripts for retrieving and preparing reference data |
| `data/` | Manifest of fetched files and the derived tables; large raw downloads are not tracked |
| `inputs/` | The supplied variant table |
| `results/` | Result tables and figures |
| `notebooks/` | End-to-end analysis and reporting notebook |
| `tests/` | Unit tests |
| `environment/` | Python version and the recorded package versions of the two environments |
| `docs/` | Analysis specification (`analysis_spec.md`) and the register of external facts, with source and check |

## Limitations

- 40 AlphaMissense-only variants at 28 positions (about eight per test fold), and no external test set. Fold estimates
  are unstable.
- The discordant cohort depends strongly on the cutoffs. The cutoffs used (AlphaMissense 0.564, ESM1b -7.5) are the
  developers' and target different operating points; ClinGen's calibration places both in its indeterminate band
  (Bergquist et al. 2025). Over a grid anchored to ClinGen thresholds (AlphaMissense 0.564, 0.792, 0.906; ESM1b -7.5,
  -10.7, -12.2) the number of variants called by exactly one tool ranges from 4 to 470 per direction, and at the
  Supporting thresholds for both tools the split is 106 AlphaMissense only against 129 ESM1b only (40 against 197 at
  the developers' cutoffs). A round-number grid gives 11 to 406 (`cutoff_sweep.csv`). The models were refitted at one
  pair only, the ClinGen Supporting thresholds (`run_calibrated_cutoff_models.py`; post hoc and exploratory, with the
  readings fixed in `docs/analysis_spec.md` section 9 before the run). There the full model has a mean fold AUC of
  0.822 against 0.685 for the domain family alone and 0.602 for position alone, so the finding that domain or position
  alone match the full model does not hold at these cutoffs; 42% of the AlphaMissense-only variants lie in ECD1,
  against 11% of the ESM1b-only variants. The two cohorts share 77 variants, so the AUCs are not compared by a test.
- The pooled discordant AUC of 0.861 has a position-bootstrap range of 0.76 to 0.93 (2.5th to 97.5th percentile of
  1,000 draws over 190 positions). The model is not refitted in a draw, so this describes the fitted fold models and
  is not a confidence interval.
- Feature families were assigned by feature name. Some descriptors (Envision, DeMaSk, DDmut) may share training data or
  inputs with the tools; this was not checked.
- Convergence warnings (iteration limit reached) occur in some inner fits and are not logged, and the penalty took the grid minimum in two discordant folds.
- Only 60 labelled variants are benign, so over-calling cannot be assessed.

## Citation

See `CITATION.cff`. A version and DOI are assigned on deposit.
