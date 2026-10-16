# Robustness of the ABCA4 ECD1 discordance association

Specification dated 16 October 2026 (Australia/Brisbane).

Status: specified for the revision; no new robustness analysis has been run under this specification. The Git commit containing this document, the parameter JSON and the analysis-plan entry is the specification record. Any later change must be recorded in a new dated amendment before its affected analysis is run.

## 1. Purpose and status of the evidence

The question is whether the regional association between ECD1 and the direction of AlphaMissense-ESM1b disagreement persists under explicitly defined threshold, cohort and dependence checks. The previously designated 148-candidate subset-search analysis remains the primary analysis. These checks do not select a replacement primary model or a preferred cutoff.

This is an exploratory revision specification, not independent preregistration. All prior model and ECD1 results have been seen, including the N-terminal concentration, the ECD1-only comparator, the penalised regression and VESM analyses, the manuscript and the automated-review feedback. The historical analysis plan also contains earlier threshold, ambiguous-band, gnomAD and neighbouring-residue analyses for superseded model versions, including an ESM1b -10 comparison and 31-residue blocks over 31 offsets. Those are prior information; they are not new findings or independent validation. This document fixes the current-edition implementation and reporting choices before its new outputs are generated.

Saved-fit reproduction of the combined notebook passed on source commit `99e45c9dbc7a472f0121eb4e4befd0133cd3d79b`: all 36 code cells executed with Python 3.12.11 and the pinned environment, and all 21 regenerated CSV tables were byte-identical to the frozen reports. The evidence is recorded at `verification/README.md` and `verification/results/verification_summary.json`. Model fitting was not repeated from scratch. The repository state immediately before this specification is `1d6864bccb539724f954ccb4827cdf4a5f8df4f3` on the verification branch; the scientific source edition is `523f67ca3474eb6fd773ceca7a401bf7308f189a`.

## 2. Frozen inputs and data gates

Use the existing repository inputs, without fetching new predictor scores, reference labels or structures:

- `inputs/ABCA4_mutations_annotated_with_features_domains_mtr3d_structure.csv`;
- `inputs/AlphaMissense_aa_substitutions_P78363.tsv`;
- `inputs/ESM1b-P78363.csv`;
- `inputs/uniprot_live/uniprot_P78363_2026_03.json`;
- `inputs/ecd1_contacts_by_position.csv` and its provenance record for the structural-coverage description;
- `report_extended/out_of_fold_predictions.csv` for analyses explicitly conditioning on the saved predictions;
- the current run/cache manifests for input and fitted-run identity.

Verify input digests against the frozen run before building the scenarios. Record SHA-256 digests for every additional read input and every analysis file. Apply the existing one-to-one variant joins, finite-score checks and canonical-position validation. Require 3,915 annotated variants and, at the original cutoffs and primary exclusions, the established 237 variants, 190 positions, 40 AM-only variants and 197 ESM1b-only variants. Require exact reproduction of original cohort membership, not counts alone. Fail the run if these gates fail; do not modify exclusions or thresholds to rescue it.

Use literal source/significance values in the supplied data. If an unexpected value is encountered, stop and document it. Uncertain provenance is not resolved by assigning a source or disease label algorithmically. No reference label is used to define discordance direction.

## 3. Fixed regions, calls and estimands

All residue boundaries are inclusive on canonical ABCA4 P78363:

- ECD1: 43-646; outside ECD1: all other canonical positions;
- N-terminal ECD1: 43-344; C-terminal ECD1: 345-646;
- the six historical ECD1 intervals: 43-143, 144-243, 244-344, 345-445, 446-545, 546-646.

No region boundary or number of bins is optimised. The N-terminal definition and bins were informed by prior results and remain explicitly post hoc in scientific interpretation.

For a threshold pair `(a, e)`, call AlphaMissense pathogenic when `am >= a` and ESM1b pathogenic when `esm1b <= e`. Keep exactly-one-pathogenic variants, with AM-only = 1 and ESM1b-only = 0. Agreement categories remain outside the discordance outcome. Scores not called pathogenic are not automatically labelled benign.

The main robustness estimand is the difference in AM-only shares among discordant variants:

`D_ECD1 = mean(y | ECD1, discordant) - mean(y | outside ECD1, discordant)`.

The prespecified descriptive follow-up contrast is `D_N_C`, the corresponding difference between the two fixed halves within ECD1. For each contrast also report the complete 2x2 counts and the uncorrected odds ratio `a*d/(b*c)`, defining a/b as AM-only/ESM1b-only in the first region and c/d in the second. Report infinity, zero or undefined where dictated by zero cells; do not add an unreported continuity correction or infer a finite log-odds interval from those cells. The share differences are the principal summaries; odds ratios are secondary descriptions.

Also report each predictor's pathogenic-call rate and all four joint call categories in the eligible pre-discordance cohort. This distinguishes a changed disagreement composition from a change in how often the tools disagree.

## 4. Complete scenario grid: 44 scenarios

### 4.1. Cohort scopes

COSMIC is excluded in every scenario. Cross these two binary choices to form four scopes:

| ID | gnomAD-derived records | Reference-labelled VUS |
|---|---|---|
| B0 | Exclude | Exclude: original primary scope |
| B1 | Include | Exclude |
| B2 | Exclude | Include |
| B3 | Include | Include |

Benign and pathogenic reference labels are retained in every scope. Including VUS changes eligibility only; their clinical label is not imputed or reclassified. These scopes describe differently selected populations and are not independent validation cohorts.

### 4.2. Local threshold stress test

For each scope, run the complete Cartesian product:

- AlphaMissense: 0.464, 0.564, 0.664;
- ESM1b: -8.5, -7.5, -6.5.

These are nine threshold pairs per scope, 36 scenarios total. The grid is a symmetric local perturbation of the original cutoffs by 0.10 AlphaMissense units and 1.0 ESM1b unit. The perturbations are stress tests; they are not published clinical evidence-strength thresholds. In particular, a lowered AlphaMissense threshold can call scores in the released ambiguous band pathogenic within that sensitivity scenario, without changing the released class annotation. No threshold is selected on performance.

### 4.3. Released ambiguous-band exclusion

At the original pair `(0.564, -7.5)` only, repeat each scope after excluding `0.34 <= am < 0.564` before defining discordance. Preserve the distinction between released-class filtering and the alternative threshold grid. This adds four scenarios, rather than redefining an ambiguous band around each arbitrary cutoff.

### 4.4. Historical broader ESM1b check

At AlphaMissense 0.564, repeat each scope with ESM1b -10.0 and the original treatment of ambiguous scores. This adds four scenarios and acknowledges the earlier project's known threshold dependence. It is reported separately from the symmetric local grid and is not chosen because of its new result.

All 44 scenarios are reported. The B0 original-cutoff row is the anchor. No scenario is dropped for an unfavourable effect or performance value.

## 5. Outputs, weighting and uncertainty

For every scenario, report eligible and discordant variant/position counts; both outcome counts and position counts; region-level counts/shares; the two regional contrasts; uncorrected odds ratios; and structural-coverage counts where applicable. Report overlap with the original primary cohort, including gained and lost variants. State denominators explicitly.

Report variant-weighted and position-equal summaries separately. For the latter, first calculate the AM-only fraction among discordant substitutions at each position, then give every represented position equal weight within its region. Mixed-direction positions retain fractional outcomes; do not force a majority label or discard them.

For share-difference uncertainty use 2,000 position-cluster bootstrap draws, seed 42. For each of the two contrasts, sample represented positions with replacement independently within each of its two regions, retaining all eligible discordant substitutions at each sampled position, with multiplicity. Recompute both weighting schemes from the resampled positions; for the position-equal calculation, each sampled position occurrence has equal weight. Use the 2.5th and 97.5th percentiles. No imputation, fitting, feature selection, threshold choice or boundary search occurs in these draws.

If a contrast lacks either region, report it undefined. If either region has fewer than ten represented positions, or either outcome occurs at fewer than five distinct positions across the contrast, report the point estimate but withhold its bootstrap interval and mark the sparse-data gate. Report requested/usable draws and degenerate intervals. Such percentile intervals describe sampling variation conditional on the observed cohort, fixed definitions and prior exploratory design; they are not confirmatory inference and do not capture study-design selection. No p-values are produced in this initial revision run, and interval exclusion of zero is not an acceptance or robustness decision rule.

## 6. Predictive summaries and the saved main model

For every scenario, describe the fixed ECD1 membership score using pooled ROC-AUC and average precision beside the scenario's AM-only prevalence. The score is 1 inside ECD1 and 0 outside; it is not fitted. It is distinct from the historical mean-fold AUC and must not be labelled as that measure. Undefined one-class metrics are reported as undefined. Do not use these values to select a cutoff.

On the original B0 cohort only, use the saved primary out-of-fold predictions to describe ranking inside ECD1 and outside it, with variant/position and outcome counts. Report pooled subgroup AUC/AP only when both outcomes are present; accompany them with the same sparse-position flags. The constant ECD1 score cannot rank variants within either region: its within-region AUC is 0.5 when both outcomes occur and its AP equals subgroup prevalence. These are conditional summaries from the original held-out predictions, not a new validation study. Do not draw per-bin calibration curves or claim clinical probabilities.

Do not score newly eligible variants with the full-cohort fitted model and call the resulting altered-cohort performance held out. No saved primary OOF prediction is relabelled under an alternative threshold and presented as a validated alternative-threshold model. Full nested model searches at the new thresholds are outside this initial run and require a separate prospective amendment describing their budget and evaluation.

## 7. Position influence and neighbouring residues

### 7.1. Fixed-prediction influence: original B0 cohort

Drop each of the 190 positions in turn, including all its variants, and recompute `D_ECD1`, `D_N_C` and the saved primary model's pooled OOF AUC/AP on the remaining observations. List all positions and changes; highlight the ten largest absolute changes for each estimand using numerical position to break ties. AUC/AP are undefined if an outcome disappears. Report ranges and all direction reversals, without a binary pass/fail margin. This describes influence on fixed predictions and regional summaries; it does not establish stability of a refitted model.

### 7.2. Block-grouped validation of a fixed simple regional model

To examine the regional signal with little model flexibility, fit only ECD1 membership in L2 logistic regression with C=1, an intercept, balanced class weights, solver lbfgs, max_iter=10000, tol=1e-6, seed 42. Standardise the binary feature within each training fold using its training mean/SD. There are no other predictors, imputations, feature filters, tuning steps or history-guided search. If a training fold has a constant region indicator, report that split infeasible rather than silently fitting a different model.

Run on original B0 with its original cutoffs. First use exact-position StratifiedGroupKFold, five folds, shuffle=True and seed 42. Then use the same splitter/settings with group `(Position - 1 + offset) // 31` separately for every offset 0 through 30, in both cases keeping each group wholly in one fold. Each fold requires both outcomes in training and held-out rows. Failed class coverage, convergence or constant-indicator fits are recorded; do not reduce folds, change seeds, offsets or penalties to rescue them. All 31 offsets, including failures, appear in the report.

For feasible runs report per-fold/mean/SD ROC-AUC, pooled AP and prevalence, confusion counts at the fixed 0.5 model threshold, and training/held-out group and outcome counts. Set the block results beside this simple model's exact-position baseline; do not treat unpaired folds or overlapping training sets as independent replicates. Report the number feasible and the median and full range across feasible offsets. If fewer than 25 offsets are feasible, withhold an overall block-performance conclusion and report coverage limitations.

These results apply to this fixed simple regional model, not to the primary 148-candidate selection procedure. Block boundaries can still split nearby residues, and sequence blocks do not remove three-dimensional dependence. Do not claim that this proves the primary model free from neighbouring-residue optimism. No new full primary-search block experiment is authorised by this specification.

## 8. Structural coverage and provenance audit

On original B0 at original cutoffs, tabulate unresolved/resolved status in unbound structure 7E7I by region and direction, using nonmissing `RSA_unbound_7E7I` as the resolved flag. Compare its ECD1 status with the contact-table missingness; investigate discrepancies before interpretation. Repeat the two regional descriptive contrasts on the resolved-only subset, without new modelling. Report which variants/positions were removed; this restricted subset is selected by structural coverage, not an independent replication.

Prepare an inventory of all 148 candidates: family, supplied or derived origin, documented tool/version/parameters and score direction, missingness overall and by region, and any unknown provenance. Audit source assignment and reference-label criteria from existing records. Specifically record DDMut's sign convention as unknown unless supported by the actual generator/version or supervisor provenance; do not infer it from its fitted coefficient. A provenance gap does not trigger a new feature, a different feature set or a rerun selected on better performance.

## 9. Association testing and external evaluation: gated follow-on work

A significance test is not required to describe the observed pattern. No permutation p-value is specified for the initial run. Before any later test, record a new specification stating its null, statistic, exchangeability unit, handling of variable substitution counts and mixed-direction positions, and which exploratory selection would need to be repeated. Shuffling separately within ECD1 and outside it preserves the tested region-level counts and is unsuitable for testing regional enrichment. A simple variant-level Fisher test also does not by itself account for position dependence or post-hoc region selection. A small p-value cannot supply independent validation.

External evaluation begins with a feasibility audit, not a claim that newly downloaded variants are new evidence. Establish the source dataset's true freeze/export dates and the provenance of later classifications before selecting a time split. Audit candidate variants against all 3,915 input variants and documented earlier project datasets. Separate unseen substitutions at previously represented positions from unseen positions; the latter are the preferred independent regional evaluation. Pretraining or database overlap with the predictors must be disclosed where known and not assumed absent.

If a defensible dated cohort is identifiable, publish a separate eligibility and evaluation specification before inspecting its discordance directions, including accessions, dates, duplicate rules, labels if used, thresholds, fixed regional definitions, score coverage and intended metrics. Do not alter the current model or region boundaries using its results. If dates or independence cannot be established, report that feasibility limitation rather than calling a convenience sample external validation. No external variants or functional assays have been evaluated under this specification.

## 10. Reporting, execution and amendments

Use Python 3.12.11 and the repository's pinned packages. Implementation will read `revision/robustness_parameters_2026-10-16.json` directly, validate its values against this specification, retain the verified original run as the anchor, and write to new `report_robustness_2026_10_16/` and, for the simple model fits, `results_robustness_2026_10_16/` directories. Original inputs, notebooks, fitted models and reports are read-only.

Required deliverables:

1. Execution/input/code manifest and original-cohort identity check.
2. All 44 scenario rows and complete regional/position tables, with undefined/sparse cases retained.
3. Threshold-grid plots with counts and fixed scales, plus complete cohort and ambiguous-band comparisons.
4. Regional bootstrap summaries, fixed-prediction influence table, all block-offset outcomes and resolved-only descriptions.
5. Feature/source provenance inventory, machine-readable variant/position/region/direction/coverage inventory subject to source-data permissions, and external-evaluation feasibility note.
6. A narrative separating direction stability, effect-size variation, precision, changed cohort composition and undefined analyses. Do not compress these into an invented all-purpose robustness score or choose a significance cutoff after seeing results.

The initial implementation must not repeat full feature selection/fitting at every scenario, add predictors, change regions, optimise thresholds, choose seeds, add new glycosylation/disulfide features, or make clinical calibration claims. Such extensions require a new dated amendment with already-seen results disclosed. Report all deviations, failures and reasons, without replacing the original primary result. No current-edition robustness outcome is asserted by this specification.

## Methods references

- Varma S, Simon R. Bias in error estimation when using cross-validation for model selection. BMC Bioinformatics. 2006;7:91. https://doi.org/10.1186/1471-2105-7-91.
- Roberts DR, et al. Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. Ecography. 2017;40:913-929. https://doi.org/10.1111/ecog.02881. The application from structured data to neighbouring residues here is a methodological analogy.
- Winkler AM, et al. Multi-level block permutation. NeuroImage. 2015;123:253-268. https://doi.org/10.1016/j.neuroimage.2015.05.092. This supports the need to justify exchangeability; it does not establish a valid permutation scheme for these ABCA4 data automatically.
- Pejaver V, et al. Calibration of computational tools for missense variant pathogenicity classification and ClinGen recommendations for PP3/BP4 criteria. American Journal of Human Genetics. 2022;109:2163-2177. https://doi.org/10.1016/j.ajhg.2022.10.013. The numerical stress-test grid above is not a clinical evidence calibration from this paper.
