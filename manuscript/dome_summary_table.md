# Supplementary Table S5. Machine-learning summary (DOME recommendations)

Draft for supervisor review. The rows follow the checklist in Box 1 of Walsh et al. (2021). Entries marked **[to complete]** need information that is not yet in the repository. Entries describe the designated primary procedure; supporting procedures are described in Supplementary Sections S4 and S7.

## Data

| Item | Entry |
| --- | --- |
| Provenance | Supervisor-curated table of 3,915 ABCA4 missense variants derived from public variant databases, joined one-to-one to released AlphaMissense and ESM1b scores for UniProt P78363. After exclusion of COSMIC-derived, uncertain-significance and gnomAD-derived records, 237 variants at 190 residue positions had exactly one pathogenic call: 40 AlphaMissense-only (positive) and 197 ESM1b-only (negative). **[to complete: whether the curated table has been used in earlier publications]** |
| Data splits | Five outer folds stratified by outcome and grouped by residue position: 189 or 190 training and 47 or 48 test variants per fold, each test fold holding 8 positives and 37 to 39 residue positions in total. Within each outer training set, inner position-grouped folds (five, or three where class coverage required) selected the model. No independent test dataset was held out. |
| Redundancy between splits | Substitutions at the same residue never occur in both training and test sets, but neighbouring and spatially related residues can cross fold boundaries. The cross-validated ECD1-only logistic model gave mean outer-fold ROC-AUC 0.838-0.857 across all 31 offsets of 31-residue sequence blocks, against 0.851 under exact-position grouping; because a positive coefficient preserves that model's within-fold ranking, this check does not assess the primary subset-search procedure under block grouping or establish independence between training and test observations. |
| Availability of data | Inputs, splits (reproducible from the saved code and seed) and out-of-fold predictions are held in the project repository, currently private. Redistribution of some inputs is restricted (source-database terms, including COSMIC; AlphaMissense CC BY-NC-SA 4.0). **[to complete: public release and licence]** |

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
| Availability of configuration | All settings, seeds and budgets are recorded in the analysis plan and notebook; saved fitted models are stored with SHA-256 checks. **[to complete: public release]** |

## Model

| Item | Entry |
| --- | --- |
| Interpretability | Interpretable. Coefficients and held-out SHAP values show ECD1 membership as the dominant positive term (mean absolute SHAP 1.43, against 0.25 for the next feature). |
| Output | Binary classification: AlphaMissense-only versus ESM1b-only. Outputs are not calibrated probabilities of disagreement direction or clinical risk. |
| Execution time | **[to complete: measured time for one prediction, and for the full nested search on a stated machine]** |
| Availability of software | Python 3.12.11 notebooks and scripts with pinned package versions; continuous-integration workflows reproduce the reports from the saved fits. **[to complete: public release and licence]** |

## Evaluation

| Item | Entry |
| --- | --- |
| Evaluation method | Nested cross-validation grouped by residue position. No independent or temporal held-out dataset and no experimental validation. |
| Performance measures | Mean outer-fold ROC-AUC with fold SD (primary); pooled average precision against prevalence; confusion matrix at a fixed 0.5 threshold (35 true positives, 32 false positives, 165 true negatives, 5 false negatives), with sensitivity, specificity, precision, F1 (0.654), Matthews correlation coefficient and balanced accuracy (0.856). |
| Comparison | We identified no published study that models the direction of disagreement between two predictors at the variant level; related work characterises predictor–assay discordance (Livesey and Marsh, 2026) and protein-level agreement among predictors (Jonsson et al., 2026, preprint). Baselines on the same folds: the fixed binary ECD1 score (mean outer-fold ROC-AUC 0.851, pooled AP 0.465) and penalised regression without subset search (0.886 and 0.672 with 133 candidates; 0.852 and 0.598 with 148), against the primary procedure (0.867 and 0.535). |
| Confidence | Fold SDs are reported; conditional position-bootstrap ranges are in the repository (report_extended/conditional_performance_ranges.csv). Neither is a confidence interval. Position-cluster percentile intervals are reported for the regional contrasts. No significance tests were performed, because ECD1 was identified from these data and variants at neighbouring positions are not independent; differences between procedures are therefore described, not tested. |
| Availability of evaluation | Out-of-fold predictions, per-fold choices, confusion-matrix counts and all report tables are in the repository. **[to complete: public release]** |

## Text to add elsewhere

1. **Methods (recommended by DOME):** "To support the reproducibility of the machine learning method of this study, the machine learning summary table (Supplementary Table S5) is included in the supporting information as per DOME recommendations (Walsh et al., 2021)."
2. **Methods or limitations (meta-predictions):** "Some candidate descriptors, including DDMut stability predictions, are outputs of other predictors whose training data may overlap the variants studied here."
3. **Methods (confidence):** "No significance tests were performed: ECD1 was identified while exploring these data, and variants at neighbouring positions are not independent, so differences between procedures are described rather than tested."

## Reference

Walsh I, Fishman D, Garcia-Gasulla D, et al. DOME: recommendations for supervised machine learning validation in biology. Nature Methods. 2021;18:1122-1127. doi:10.1038/s41592-021-01205-4.
