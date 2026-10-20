# Supplementary Table S5. Machine-learning summary (DOME recommendations)

The rows follow the checklist in Box 1 of Walsh et al. (2021). Unresolved information is stated explicitly; these entries do not indicate submission readiness. Entries describe the designated primary procedure; supporting procedures are described in Supplementary Sections S4 and S7.

## Data

| Item | Entry |
| --- | --- |
| Provenance | Supplied curated table of 3,915 ABCA4 missense variants derived from public variant databases, joined one-to-one to released AlphaMissense and ESM1b scores for UniProt P78363. After exclusion of COSMIC-derived, uncertain-significance and gnomAD-derived records, 237 variants at 190 residue positions had exactly one pathogenic call: 40 AlphaMissense-only (positive) and 197 ESM1b-only (negative). Whether the supplied curated table was used in earlier publications was not established. |
| Data splits | Five outer folds stratified by outcome and grouped by residue position: 189 or 190 training and 47 or 48 test variants per fold, each test fold holding 8 positives and 37 to 39 residue positions in total. Within each outer training set, inner position-grouped folds (five, or three where class coverage required) selected the model. No independent test dataset was held out. |
| Redundancy between splits | Substitutions at the same residue never occur in both training and test sets, but neighbouring and spatially related residues can cross fold boundaries. The cross-validated ECD1-only logistic model gave mean outer-fold ROC-AUC 0.838-0.857 across all 31 offsets of 31-residue sequence blocks, against 0.851 under exact-position grouping; because a positive coefficient preserves that model's within-fold ranking, this check does not assess the primary subset-search procedure under block grouping or establish independence between training and test observations. |
| Availability of data | Inputs, splits (reproducible from the saved code and seed) and out-of-fold predictions are held in the project repository, currently private. Redistribution is subject to source-specific terms; permissions for the supplied releases remain to be confirmed. No public release is available; release licences remain unresolved. |

## Optimisation

| Item | Entry |
| --- | --- |
| Algorithm | Logistic regression (L1, L2 and elastic-net penalties at C of 0.1, 1 and 10, and unpenalised), with feature subsets proposed by an independently implemented history-guided search using a random-forest surrogate. Penalised logistic regression without subset search was a supporting procedure. Neither algorithm is new. |
| Meta-predictions | The outcome is defined from two predictors' thresholded scores, and their scores and calls are excluded from the candidates. Some candidate descriptors are outputs of other predictors or derived from their resources, including DDMut stability predictions, DeMaSk-derived descriptors and supplied IUPred and ANCHOR scores. Upstream generators and, where applicable, training or calibration data are incompletely documented, so independence from the present variants cannot be established for the data-driven predictors. |
| Data encoding | Training-set median imputation; removal of all-missing, constant and non-finite columns; standardisation with training means and standard deviations; within each proposed subset, removal of pairs with absolute Pearson correlation of at least 0.90 (ordered by mutual information) and iterative removal of variance inflation factors above 10. All fitted on training data only. |
| Parameters | In the primary subset search, at most eight feature coefficients and an intercept per model; penalty type and strength chosen with the subset by mean inner-fold ROC-AUC. The supporting penalised regressions used all 133 or 148 candidates without a subset-size cap. Balanced class weights were used for class imbalance. |
| Features | 148 candidates in eight families. Selection was performed inside each training set only. Each primary outer model retained three to seven features, two to five with non-zero coefficients. |
| Fitting | The candidate count (148) exceeds 100 and approaches the sample size (237 variants, 40 positives at 28 positions). Nested validation kept feature and setting selection separate from each outer test fold, and subsets of at most eight features and, where used, penalisation restricted model complexity; overfitting cannot be ruled out. ECD1 membership, a feature identified by earlier exploration of these data, dominated every model, and the other selected features were unstable (mean pairwise Jaccard overlap 0.20). |
| Regularisation | The primary subset search considered L1, L2 and elastic-net penalties and an unpenalised option; its subsets were capped at eight features, with penalty and subset chosen together by nested inner validation. The supporting penalised regressions did not use this subset cap. |
| Availability of configuration | All settings, seeds and budgets are recorded in the analysis plan and notebook; saved fitted models are stored with SHA-256 checks. Configuration is held in the private project repository; no public release is available. |

## Model

| Item | Entry |
| --- | --- |
| Interpretability | Interpretable. Coefficients and held-out SHAP values show ECD1 membership as the dominant positive term (mean absolute SHAP 1.43, against 0.25 for the next feature). |
| Output | Binary classification: AlphaMissense-only versus ESM1b-only. Outputs are not calibrated probabilities of disagreement direction or clinical risk. |
| Execution time | Full-search and single-prediction timings were not recorded. |
| Availability of software | Python 3.12.11 notebooks and scripts with pinned package versions; continuous-integration workflows reproduce the reports from the saved fits. Code is held in the private project repository; public release and licensing arrangements remain unresolved. |

## Evaluation

| Item | Entry |
| --- | --- |
| Evaluation method | Nested cross-validation grouped by residue position. No independent or temporal held-out dataset and no experimental validation. |
| Performance measures | Mean outer-fold ROC-AUC with fold SD (primary); pooled average precision against prevalence; confusion matrix at a fixed model-score threshold of 0.5 (35 true positives, 32 false positives, 165 true negatives, 5 false negatives), with sensitivity, specificity, precision, F1 (0.654), Matthews correlation coefficient and balanced accuracy (0.856). |
| Comparison | Related studies cited here examine predictor–assay discordance (Livesey and Marsh, 2026), regional agreement among predictors (Fawzy and Marsh, 2025) and protein-level agreement (Jonsson et al., 2026, preprint); this study examines AM-only versus ESM1b-only direction within a selected discordant ABCA4 cohort. Baselines on the same folds: the fixed binary ECD1 score (mean outer-fold ROC-AUC 0.851, pooled AP 0.465) and penalised regression without subset search (0.886 and 0.672 with 133 candidates; 0.852 and 0.598 with 148), against the primary procedure (0.867 and 0.535). |
| Confidence | Fold SDs are reported; conditional position-bootstrap ranges for pooled held-out ROC-AUC and AP use the 2.5th and 97.5th percentiles of 1,000 draws (report_extended/conditional_performance_ranges.csv). They do not describe uncertainty about the primary mean outer-fold ROC-AUC. Neither fold SD nor these conditional ranges is interpreted as a confidence interval. Regional contrasts use the 2.5th and 97.5th percentiles of 2,000 position-cluster draws. These resampling summaries do not account for dependence between neighbouring positions. No significance tests were performed, because ECD1 was identified from these data and variants at neighbouring positions are not independent; differences between procedures are therefore described, not tested. |
| Availability of evaluation | Out-of-fold predictions, per-fold choices, confusion-matrix counts and all report tables are held in the private project repository; no public release is available. |

## References

Fawzy M, Marsh JA. Assessing variant effect predictors and disease mechanisms in intrinsically disordered proteins. PLOS Computational Biology. 2025;21:e1013400. doi:10.1371/journal.pcbi.1013400.

Jonsson NF, Marsh JA, Lindorff-Larsen K. Disagreement among variant effect predictors guides experimental prioritization of target proteins. bioRxiv [preprint]. 2026. doi:10.64898/2026.03.18.712765.

Livesey BJ, Marsh JA. Why variant effect predictors and multiplexed assays agree and disagree. Nature Communications. 2026;17:10295. doi:10.1038/s41467-026-77211-x.

Walsh I, Fishman D, Garcia-Gasulla D, et al. DOME: recommendations for supervised machine learning validation in biology. Nature Methods. 2021;18:1122-1127. doi:10.1038/s41592-021-01205-4.
