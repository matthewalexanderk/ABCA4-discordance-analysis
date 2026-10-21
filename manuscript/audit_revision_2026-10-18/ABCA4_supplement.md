# Supplementary methods and supporting results

Regional variation in AlphaMissense–ESM1b discordance direction in ABCA4

## Section S1. Candidate descriptors

The primary set contained 148 candidates in eight families: amino-acid physicochemical properties (17), domain membership (6), empirical substitution effects (1), evolutionary sequence context (6), experimental structure (9), human population constraint (2), predicted disorder and binding (2), and structural environment and stability (105). Family membership was used for interpretation and ablation, not as a separate outcome.

The 133-candidate baseline comprised 132 supplied descriptors and first exocytoplasmic domain (ECD1) membership. The extension added the other five domain indicators, one MTR3D-AF2 score and nine experimental-structure descriptors. ECD1 was defined as residues 43-646 of canonical ABCA4. Other domain indicators represented ECD2, TMD1, TMD2, NBD1 and NBD2. MTR3D-AF2 measured population missense tolerance within a 14 angstrom neighbourhood on the AlphaFold2 model (Kovacs et al., 2024).

Experimental descriptors were derived from unbound (7E7I), substrate-bound (7E7O) and ATP-bound (7E7Q) cryo-EM structures (Xie et al., 2021). They included distances and contact flags for substrate and ATP, relative solvent accessibility (RSA) and its change, domain-aligned residue movement, local distance changes, and an ECD1-ECD2 interface flag. Solvent accessibility followed the Shrake-Rupley method with residue-specific normalisation (Shrake and Rupley, 1973; Tien et al., 2013). Unresolved residues had missing descriptor values. Raw residue position, identifiers, source, reference labels, predictor scores and calls, and outcome-derived quantities were excluded from the candidates.

## Section S2. Training-only preprocessing and history-guided search

All fitted preprocessing was learned separately within each training split. Missing values were replaced by training medians, unusable or constant columns were excluded, and retained columns were standardised using training means and standard deviations. Within proposed subsets, a mutual-information ordering determined priority when removing pairs with absolute Pearson correlation of at least 0.90. Mutual information used mutual_info_classif with three neighbours, seed 42 and the predefined discrete-feature flags in the notebook's DISCRETE list; the remaining features were treated as continuous. Variance inflation factors were recalculated iteratively, removing the largest until none exceeded 10. Held-out observations received the training transformations.

An independently implemented adaptation of the history-guided approach described by Brett-Kennedy proposed subsets of one, two, three, five or eight candidates (Brett-Kennedy, source code). Each training search evaluated every single-feature proposal and 40 initial multi-feature proposals. A random-forest surrogate then ranked 500 new proposals in each of four rounds, with ten evaluated per round. Thus, at most 228 masks were evaluated for 148 candidates and 213 for 133 candidates. The surrogate forest used 100 trees, maximum depth 5, minimum leaf size 2, all features at each split and bootstrap sampling. Its round-specific seeds were derived deterministically from seed 42. The forest proposed subsets; logistic regression was the predictive model. Search history was restarted for each training set and never used outer-test results.

For each subset, the procedure considered L1, L2 and elastic-net logistic regression at C values 0.1, 1 and 10, and an unpenalised model. The elastic-net mixing fraction was 0.5. All models used balanced class weights and seed 42. L1 and elastic-net fits used saga; L2 and unpenalised fits used lbfgs, with max_iter=10000 and tol=1e-6. Fits that failed, emitted a convergence warning, exhausted the iteration limit or produced non-finite coefficients were excluded. The mean inner-fold area under the receiver operating characteristic curve (ROC-AUC) selected the subset-setting pair. Scores within tie_tol=1e-12 were tied, with ties favouring fewer proposed features, then L2, elastic net, L1 and unpenalised fits, then smaller C and finally the canonical alphabetical feature tuple. These frozen settings are recorded in results_extended/RUN_MANIFEST.json and ABCA4_discordance_analysis_extended.ipynb. A separate full-cohort search and fit is retained in the repository for description; it has no independent performance estimate and is not included in the validation results.

## Section S3. Validation, metrics and interpretation

Five outer folds were stratified by outcome and grouped by residue position, so substitutions at the same residue could not occur in both training and test sets. Inner validation used position-grouped folds, preferring five and falling back to three where class coverage required it. Selection, preprocessing and model fitting were repeated within the nested scheme. Each variant received one outer-held-out prediction.

The primary performance measure was the mean of the five outer-fold ROC-AUCs, with sample SD describing variation across folds. Average precision and threshold-based measures used pooled held-out predictions. A fixed model-score threshold of 0.5 was used for calls. These scores were not calibrated probabilities, and balanced class weights alter their scale. Pooled ROC-AUC and AP combine scores from separately fitted outer models, so differences in score scale between folds can affect pooled rankings. Positive-class sensitivity therefore means recovery of AlphaMissense-only variants, not clinical sensitivity for pathogenicity. Average precision was interpreted relative to the positive-class prevalence (Saito and Rehmsmeier, 2015).

Selection frequencies and standardised coefficients described stability across folds. Held-out SHapley Additive exPlanations (SHAP) values used each fold's training observations as the background and explained linear-model log-odds (Lundberg and Lee, 2017). SHAP used an Independent masker; correlated predictors can complicate interpretation, and attribution does not establish independent biological effects (Chen et al., 2020). Feature-family ablation removed each family and repeated the complete nested procedure on the same outer splits. Position-bootstrap performance summaries used the 2.5th and 97.5th percentiles of 1,000 draws with held-out predictions fixed. These performance ranges describe pooled held-out ROC-AUC and AP, not uncertainty about the primary mean outer-fold ROC-AUC. Regional contrasts used the same percentile endpoints with 2,000 draws (Section S6). These percentile ranges omit selection and fitting uncertainty and were not interpreted as confidence intervals. Position-cluster resampling preserves substitutions at the same position but does not account for dependence between neighbouring positions. No formal significance test was used to choose among the reported procedures. The source analysis used Python 3.12.11 and pinned package versions recorded in requirements.txt; the computational appendix of ABCA4_discordance_analysis_combined.ipynb retains the version and cache-verification checks.

## Section S4. Supporting modelling procedures

Penalised logistic regression was fitted to all 133 or all 148 candidates on the same ESM1b cohort and outer folds. Training-median imputation, exclusion of unusable columns and standardisation were retained; subset search, mutual-information ordering, correlation filtering and VIF filtering were omitted. L1 and elastic-net settings were tuned across ten log-spaced C values from 0.01 to 10. This analysis evaluated dependence on the selection approach rather than replacing the designated primary procedure.

VESM-3B, a sequence-only protein language model, replaced ESM1b in secondary 133- and 148-candidate subset-search analyses (Dinh et al., 2026). VESM was called pathogenic at a raw score of -8.389 or lower, obtained by rounding the 0.5 crossing of the logistic transformation distributed with the developers' VESM-Variants viewer ([source code](https://huggingface.co/spaces/ntranoslab/vesm-variants/blob/6724932ccb849bd57ffa4bbb26628fced940ec42/app.py) and [parameter archive](https://huggingface.co/spaces/ntranoslab/vesm-variants/blob/6724932ccb849bd57ffa4bbb26628fced940ec42/logreg_params.npz), revision 6724932ccb849bd57ffa4bbb26628fced940ec42). This produced 207 variants at 168 positions, including 79 AlphaMissense-only variants. An earlier 133-candidate run had used -6.72, matched to ESM1b's pathogenic-call rate. -8.389 replaced it as the main VESM cutoff after that run's results had been seen, because it is derived from the developers' viewer transformation and does not depend on ESM1b. The -6.72 run is retained as a sensitivity analysis. Different cutoffs change the cohort and outcome; VESM and ESM1b performance estimates are therefore not head-to-head estimates on an identical task.

## Section S5. Descriptive ECD1 follow-up methods

The follow-up used the same ESM1b discordance cohort and fitted no model. First, predictor-score medians and interquartile ranges were tabulated inside and outside ECD1, overall and by discordance direction. Second, positions with multiple substitutions were classified by whether their variants shared or spanned directions; substitutions were described using volume, isoelectric point, Kyte-Doolittle hydropathy (Kyte and Doolittle, 1982), charge, proline/glycine involvement and the DeMaSk matrix (Munro and Singh, 2020).

Third, ECD1 variants were counted by contact with ECD2 and transmembrane helices in the unbound structure and with lipid or N-retinylidene-phosphatidylethanolamine in the substrate-bound structure. Contact was defined by proximity within 5 angstroms, and unresolved residues were counted separately. Fourth, disagreement directions were counted in six approximately equal bins across residues 43-646, and minimum ECD1-NBD1 heavy-atom distances were recorded in unbound and ATP-bound structures. All four descriptive analyses were retained regardless of their findings. Regional proportions use discordant variants as their denominator and do not estimate discordance rates among all possible substitutions.

## Section S6. Dated exploratory robustness specification

All regional percentile ranges use the 2.5th and 97.5th bootstrap percentiles. Their interpretation remains conditional on the selected regions and design.

The robustness specification and machine-readable parameters were committed on 16 October 2026 before the robustness calculations were run (specification commit b98e3811e11f3c998538037f2bb87d7394beefda). The original results and earlier sensitivity analyses had already been seen. This constitutes a dated exploratory specification, not independent preregistration. The primary cohort was checked by complete variant identity, position and outcome against the saved out-of-fold table, in addition to frozen source and input hashes.

Four scopes crossed inclusion/exclusion of gnomAD-source records and VUS reference labels; COSMIC-source records were always excluded. In each scope, all nine combinations of AlphaMissense thresholds 0.464, 0.564 and 0.664 and ESM1b thresholds -8.5, -7.5 and -6.5 were evaluated. Four further scenarios excluded the released AlphaMissense ambiguous band (0.34 ≤ score < 0.564) at the original thresholds. Four further scenarios used AlphaMissense 0.564 and a stricter ESM1b pathogenic-call cutoff of -10. Fewer variants are then called pathogenic by ESM1b, so the discordant cohort changes composition (232 variants, 146 AlphaMissense-only, in the primary scope). All 44 scenarios were retained. These perturbations are numerical stress tests, not clinical evidence-strength calibrations of the kind recommended for PP3/BP4 (Pejaver et al., 2022). VUS labels affect eligibility only; they do not become the outcome.

The main estimand was the AlphaMissense-only share among discordant variants inside ECD1 minus the corresponding share outside ECD1. The follow-up estimand compared residues 43-344 with 345-646. Variant weighting and equal weighting of represented positions were reported separately; mixed-direction positions retained their fractional outcomes. Percentile intervals used 2,000 draws, seed 42, sampling positions with replacement independently within each contrast region and retaining every substitution and each repeated sampled position occurrence. Intervals were withheld if either region had fewer than ten positions or either outcome occupied fewer than five positions across the contrast. These intervals condition on the observed cohort, definitions and prior exploratory selection and do not account for dependence between neighbouring positions; no p-values were calculated.

The fixed ECD1 membership score was described with pooled ROC-AUC/AP in every scenario. Saved primary predictions were summarised within each region on the original cohort only. Each original position was then removed in turn, with all its substitutions, to recompute regional effects and fixed-prediction metrics without refitting. The cross-validated ECD1-only logistic model used training-fold standardisation and balanced L2 logistic regression (C=1, lbfgs, intercept, max_iter=10000, tol=1e-6, seed 42). Five-fold StratifiedGroupKFold used exact positions first and then groups (position - 1 + offset) // 31 for every offset 0-30, with shuffle=True and seed 42. No tuning, subset search, rescue seeds or fold changes were allowed. Every fold required both outcomes and a nonconstant training feature. Fold ROC-AUC SD used sample SD; the offsets are sensitivity settings, not independent replicates. This experiment does not rerun or validate the primary 148-candidate selection pipeline under block grouping.

Structural resolution was defined by nonmissing RSA in unbound structure 7E7I and checked against ECD1 contact-table missingness. Regional contrasts were repeated on resolved variants only. A 148-feature provenance inventory recorded documented added-feature generators and unresolved upstream conventions, including the unknown DDMut sign. DDMut is described by Zhou et al. (2023); this software citation does not establish the version or transformation used for the supplied column. Source labels and available annotation acquisition dates were audited without re-adjudicating clinical labels or scoring external variants.

## Section S7. Complete model comparisons and interpretation

### Primary held-out performance

The primary joint-selection procedure achieved mean outer-fold ROC-AUC 0.867 (SD 0.083), with fold values ranging from 0.779 to 0.986. Pooled average precision was 0.535 against prevalence 0.169. At the fixed threshold, 35 of 40 AlphaMissense-only variants were recovered and 32 of 197 ESM1b-only variants were called AlphaMissense-only: sensitivity 0.875, specificity 0.838, precision 0.522, F1 0.654, Matthews correlation coefficient 0.593 and balanced accuracy 0.856.

The 133-candidate baseline achieved ROC-AUC 0.833 (SD 0.090), average precision 0.559 and Matthews correlation coefficient 0.586. Extension therefore increased mean ROC-AUC but decreased average precision. Three threshold-based calls changed between procedures (R212C and R511C fell below 0.5 and R602W rose above it), a net decrease of one false positive. The ROC-AUC increase was concentrated mainly in the first fold. These descriptive differences do not demonstrate a consistent gain from the added descriptors (Table S1; main Figure 2).

**Table S1. Saved held-out performance of primary and supporting procedures.**

| Comparator and procedure | N / AM-only | Candidates | Mean outer-fold ROC-AUC (SD) | AP |
| --- | --- | --- | --- | --- |
| ESM1b: subset search | 237 / 40 | 133 | 0.833 (0.090) | 0.559 |
| ESM1b: subset search | 237 / 40 | 148 | 0.867 (0.083) | 0.535 |
| ESM1b: penalised | 237 / 40 | 133 | 0.886 (0.083) | 0.672 |
| ESM1b: penalised | 237 / 40 | 148 | 0.852 (0.089) | 0.598 |
| VESM: subset search | 207 / 79 | 133 | 0.830 (0.092) | 0.777 |
| VESM: subset search | 207 / 79 | 148 | 0.813 (0.068) | 0.672 |

The 148-candidate ESM1b subset-search row is the designated primary analysis. ROC-AUC is the mean of five outer-fold values; SD describes fold variation, not a confidence interval. AP is pooled average precision. Positive-class prevalence is 0.169 for ESM1b and 0.382 for VESM. Comparator cohorts differ, so their AP values are not directly comparable as estimates on one task.

Main Figure 2 displays the same-cohort procedure comparison. Its ROC-AUC error bars show fold SD, not confidence intervals, and the AP panel marks positive-class prevalence.

### ECD1 dominated model interpretation

ECD1 membership was retained with a positive coefficient in every outer model and had the largest mean absolute held-out SHAP value (1.43, compared with 0.25 for the next feature). Across folds, 17 different features were retained, including ECD1, with mean pairwise Jaccard overlap 0.20. The remainder of the selected feature sets was therefore substantially less stable than ECD1 membership.

Among the added candidates, local structural change on ATP binding was active in one fold. NBD2 and TMD2 membership were each retained in one fold with zero coefficients. Removing the six-member domain family reduced mean ROC-AUC by 0.141 to 0.726, with reductions in four of five folds. Ablation evaluates the whole search procedure with a family unavailable; it does not isolate an individual biological effect.

ECD1 membership alone, used as a fixed binary score on the same outer folds, achieved mean outer-fold ROC-AUC 0.851 (SD 0.072) and pooled average precision 0.465. The fixed-score summary is preserved in the saved output of ABCA4_discordance_analysis_extended.ipynb, code cell 65 and following markdown cell 66 (zero-based notebook indices). Its binary calls differed from the primary model in two variants. Thus, the main threshold-based behaviour was close to a simple regional rule, although the model provided different rankings. Its higher average precision (0.535 against 0.465) is not a like-for-like comparison, because the binary score ties all variants within each region; within ECD1, the model's pooled average precision was 0.578 against a prevalence of 0.507 (Table S4).

### Sensitivity to selection method and comparator

Penalised regression without subset search achieved ROC-AUC 0.886 (SD 0.083) and average precision 0.672 with 133 candidates. With 148 candidates, the corresponding values were 0.852 (SD 0.089) and 0.598 (Table S1). ECD1 membership had a positive non-zero coefficient in every fold. DDMut had a negative coefficient in five folds with 133 candidates and four with 148; the sign cannot be translated into a stability mechanism because the supplied feature's generator convention is incompletely documented. The stronger saved performance of the 133-candidate penalised approach indicates that the wide subset search did not establish an advantage on these data.

For VESM, the 133-candidate analysis achieved ROC-AUC 0.830 (SD 0.092) and average precision 0.777 against prevalence 0.382. ECD1 membership was retained in four folds. With 148 candidates, ROC-AUC was 0.813 (SD 0.068) and average precision 0.672; distance to ATP was retained in four folds, while ECD1 membership was retained in one. Because ATP binds the cytoplasmic nucleotide-binding domains, this distance may largely reflect position within the luminal domains. At the rate-matched VESM cutoff, the 133-candidate run contained 243 variants, including 32 AlphaMissense-only, and achieved ROC-AUC 0.768 and average precision 0.315. These feature-selection results do not establish whether the same regional association persisted across the VESM cohorts; the task and its measured performance depended on the comparator and cutoff.

## Section S8. Score distributions, substitutions and structural context

Among AlphaMissense-only variants in ECD1, median ESM1b score was -4.68 (IQR -5.63 to -4.06), 2.82 score units above its pathogenic cutoff, and median AlphaMissense score was 0.74 (0.68-0.82). Among ESM1b-only variants, ESM1b medians were similar inside and outside ECD1 (-9.71 and -9.80), as were AlphaMissense medians (0.36 and 0.35; Table S2). These distributions are conditioned on disagreement and cannot independently demonstrate a general predictor bias across ABCA4.

**Table S2. Predictor-score distributions by region and discordance direction.**

| Direction | Region | N | AlphaMissense: median (IQR) | ESM1b: median (IQR) |
| --- | --- | --- | --- | --- |
| AM-only | ECD1 | 35 | 0.74 (0.68 to 0.82) | -4.68 (-5.63 to -4.06) |
| AM-only | Outside | 5 | 0.81 (0.65 to 0.94) | -6.05 (-6.65 to -4.58) |
| ESM1b-only | ECD1 | 34 | 0.36 (0.23 to 0.44) | -9.71 (-10.40 to -8.63) |
| ESM1b-only | Outside | 163 | 0.35 (0.23 to 0.46) | -9.80 (-11.19 to -8.97) |

AM-only denotes AlphaMissense-only; IQR, interquartile range. The AlphaMissense pathogenic-call threshold was ≥0.564 (Cheng et al., 2023). The released likely-pathogenic class lies above 0.564; no annotated variant scores exactly 0.564, so the ≥0.564 call matches the released class for all 3,915 variants. The ESM1b threshold was ≤-7.5 (Brandes et al., 2023). The cohort was selected using these scores, which constrains their distributions.

Only two of 190 positions carried cohort substitutions in both directions: A60V (AlphaMissense-only) and A60G (ESM1b-only) in ECD1, and I1100T (AlphaMissense-only) and I1100M (ESM1b-only) in NBD1. The small number of split positions precluded a general substitution-level explanation.

Eleven of 35 AlphaMissense-only ECD1 variants were unresolved in the unbound cryo-EM structure, compared with none of 34 ESM1b-only ECD1 variants. All 11 occurred within residues 138-271, at positions 184, 205, 229, 230 and 241. In an independent ATP-free cryo-EM structure, electron density corresponding to residues 138-271 did not permit an atomic model (Liu et al., 2021). This comparison was made after the regional pattern had been observed. Among resolved variants, ECD2 contacts occurred in seven of 24 and ten of 34, respectively. Contacts with transmembrane helices occurred in two and zero variants; lipid or substrate contacts occurred in two and one. These sparse counts provide limited evidence for a contact-based explanation and must be interpreted alongside differential structural coverage.

Minimum ECD1-NBD1 distances were 39.4 angstroms in the unbound structure and 40.1 angstroms in the ATP-bound structure. These selected states do not show direct contact between the domains. They do not exclude indirect coupling or conformations absent from the structures.

## Section S9. Complete robustness summaries

### Regional direction persisted across fixed sensitivity scenarios

At the original thresholds and scope, the AlphaMissense-only share was 35/69 (50.7%) inside ECD1 and 5/168 (3.0%) outside. The variant-weighted difference was 0.477 (position-cluster percentile interval 0.311-0.627); the position-equal difference was 0.400 (0.268-0.547). The uncorrected odds ratio was 33.56. Within ECD1, the N-terminal minus C-terminal share difference was 0.771 (0.570-0.922), or 0.746 (0.561-0.903) with equal position weighting; the uncorrected odds ratio was 61.87. These intervals describe conditional sampling variation and omit design-selection uncertainty.

All 44 scenarios retained a positive point estimate for both contrasts and both weighting schemes. The ECD1-minus-outside difference ranged from 0.153 to 0.638 with variant weighting and from 0.137 to 0.536 with equal position weighting. The N-terminal-minus-C-terminal difference ranged from 0.335 to 0.826 and from 0.375 to 0.799, respectively. Thus direction persisted across the specified changes while magnitude depended materially on the threshold and cohort definition. All 88 contrasts met the specified position-count gates for interval calculation; this does not make them confirmatory tests.

**Table S3. Cohort composition at the original thresholds under the four eligibility scopes.**

| Scope | gnomAD / VUS inclusion | Variants / positions | AM-only / ESM1b-only |
| --- | --- | --- | --- |
| B0 | Neither | 237 / 190 | 40 / 197 |
| B1 | gnomAD only | 740 / 570 | 82 / 658 |
| B2 | VUS only | 466 / 386 | 64 / 402 |
| B3 | Both | 969 / 703 | 106 / 863 |

COSMIC-source records are excluded throughout. Across all 44 scenarios the discordant cohort ranged from 131 to 1,269 variants and 110 to 880 positions. The nominal B1, B2 and B3 scopes added 503, 229 and 732 variants to the original anchor, respectively, with none lost. Eligibility, joint predictor calls, prevalence, regional counts, cohort overlap, fixed-score metrics and every scenario's interval are supplied as complete tables rather than selecting a preferred scenario.

### Overall ranking did not imply useful within-region discrimination

The saved primary model's pooled ROC-AUC was 0.857 overall, distinct from its mean outer-fold ROC-AUC of 0.867. Its pooled subgroup ROC-AUC was 0.607 in ECD1 and 0.400 outside ECD1 (Table S4). Outside ECD1 there were only five AlphaMissense-only variants at five positions; its ranking estimate therefore has limited precision. These summaries suggest that much of the observed global ranking reflects regional separation and provide limited evidence of useful ranking within a region.

**Table S4. Original primary out-of-fold predictions by region.** These values repeat main Table 3 for reference.

| Region | AM-only / total | Pooled ROC-AUC | Pooled AP / prevalence |
| --- | --- | --- | --- |
| All | 40 / 237 | 0.857 | 0.535 / 0.169 |
| ECD1 | 35 / 69 | 0.607 | 0.578 / 0.507 |
| Outside ECD1 | 5 / 168 | 0.400 | 0.029 / 0.030 |

The fixed ECD1 indicator itself has pooled ROC-AUC 0.851 and AP 0.465 overall at the original thresholds. These are pooled values; the mean-fold value on the same outer folds (0.851, SD 0.072; Section S7) rounds to the same figure. The pooled values are recorded in revision/results/report_robustness_2026_10_16/scenarios.csv, row S04_B0_grid_0.564_-7.5. Within either region it is constant, so its ROC-AUC is 0.5 and AP equals subgroup prevalence. No primary predictions were relabelled or treated as held-out validation on newly eligible variants.

Dropping any one of the 190 positions left the variant-weighted ECD1 contrast between 0.439 and 0.493 and the N-terminal contrast between 0.750 and 0.832, without a direction reversal. The corresponding position-equal ranges were 0.389-0.409 and 0.738-0.782. Saved-prediction pooled ROC-AUC ranged from 0.842 to 0.878 and AP from 0.481 to 0.590. This measures influence on fixed predictions and observed regional summaries, not stability of a refitted model.

### Block grouping and structural coverage qualified the regional result

This fold-composition sensitivity check evaluated the cross-validated ECD1-only logistic model under all 31 offsets, all of which were feasible. Mean outer-fold ROC-AUC across offsets had median 0.848 and range 0.838-0.857, compared with 0.851 for this model under exact-position grouping. Pooled AP had median 0.401 and range 0.371-0.441, compared with 0.432 for this model under exact-position grouping (the fixed binary score's pooled AP is 0.465; the two differ because fitted scores vary between folds) and prevalence 0.169. Each offset's folds, counts, confusion matrix entries and held-out scores are supplied. These are dependent sensitivity settings of a one-feature model; they do not establish that the primary subset-search procedure is free from neighbouring-residue optimism. Blocks can split nearby positions and do not remove three-dimensional dependence.

The resolved-only analysis removed 16 variants: 11 AlphaMissense-only variants inside ECD1 and five ESM1b-only variants outside it. ECD1 contact missingness agreed with the RSA-based resolution flag. The restricted ECD1-minus-outside variant-weighted difference was 0.383 and the N-terminal-minus-C-terminal difference was 0.714; the position-equal differences were 0.339 and 0.701. Structural coverage therefore changed cohort composition and effect magnitude while retaining direction. The restricted cohort is selected by structural resolution and is not independent replication.

The provenance audit documented added region, MTR3D-AF2 and structural annotations using saved scripts and acquisition records. Complete generator/version records for older supplied descriptors and the DDMut sign convention remained unresolved. Clinical-source freeze dates, record-level reassessment dates, source-assignment criteria and independence from predictor training could not be established. No external validation cohort was evaluated.

## Section S10. Reproduction, evidence files and unresolved provenance

Read-only inspection of 45 stored primary and feature-family-ablation outer-search records found 3,710 invalid inner subset-setting evaluation rows and no ranked outer-refit failures. These are recorded invalid evaluation rows, not a count of distinct failed optimiser calls; individual failure reasons and the separate full-cohort fit are not summarised by this count. No model was refitted for this inspection.

The original combined notebook's 36 code cells were executed from saved fits in Python 3.12.11. All 21 regenerated CSV reports were byte-identical to their stored counterparts. The full primary subset-search procedure was not refitted from scratch. The dated robustness revision separately fitted only the cross-validated ECD1-only logistic model, executing all 44 scenarios and 31 block offsets. Its specification preceded these new results, while following earlier exploratory findings.

Complete machine-readable sensitivity, position, coverage and model evidence is archived under revision/results/report_robustness_2026_10_16/ and revision/results/results_robustness_2026_10_16/. These include all scenario effects/counts, eligible joint calls, cohort membership, position inventories, the 190-position influence table, all simple-model block folds/predictions, structural-coverage removals, 148-feature provenance and the execution manifest. Three large CSV inventories are archived as lossless .csv.gz files. Original reports, caches and notebooks remain source records; all specified scenarios and the documented failed-analysis policies are retained.

Source-assignment rules, clinical accession/freeze/reassessment dates and older descriptor-generation conventions, including DDMut direction, remain unresolved. Source labels and publication years cannot substitute for a dated clinical assertion trail. Absence of primary-search selection does not establish that MTR or MTR3D-AF2 lacks an association with region or direction. No additional disorder/secondary-structure/MSA-depth table, regional-constraint comparison, external validation or permutation test is reported in this study.

## Supplementary Table S5. Machine-learning summary (DOME recommendations)

The rows follow the checklist in Box 1 of Walsh et al. (2021). Unresolved information is stated explicitly; these entries do not indicate submission readiness. Entries describe the designated primary procedure; supporting procedures are described in Supplementary Sections S4 and S7.

### Data

| Item | Entry |
| --- | --- |
| Provenance | Supplied curated table of 3,915 ABCA4 missense variants derived from public variant databases, joined one-to-one to released AlphaMissense and ESM1b scores for UniProt P78363. After exclusion of COSMIC-derived, uncertain-significance and gnomAD-derived records, 237 variants at 190 residue positions had exactly one pathogenic call: 40 AlphaMissense-only (positive) and 197 ESM1b-only (negative). Whether the supplied curated table was used in earlier publications was not established. |
| Data splits | Five outer folds stratified by outcome and grouped by residue position: 189 or 190 training and 47 or 48 test variants per fold, each test fold holding 8 positives and 37 to 39 residue positions in total. Within each outer training set, inner position-grouped folds (five, or three where class coverage required) selected the model. No independent test dataset was held out. |
| Redundancy between splits | Substitutions at the same residue never occur in both training and test sets, but neighbouring and spatially related residues can cross fold boundaries. The cross-validated ECD1-only logistic model gave mean outer-fold ROC-AUC 0.838-0.857 across all 31 offsets of 31-residue sequence blocks, against 0.851 under exact-position grouping; because a positive coefficient preserves that model's within-fold ranking, this check does not assess the primary subset-search procedure under block grouping or establish independence between training and test observations. |
| Availability of data | Inputs, splits (reproducible from the saved code and seed) and out-of-fold predictions are held in the project repository, currently private. Redistribution is subject to source-specific terms; permissions for the supplied releases remain to be confirmed. No public release is available; release licences remain unresolved. |

### Optimisation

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

### Model

| Item | Entry |
| --- | --- |
| Interpretability | Interpretable. Coefficients and held-out SHAP values show ECD1 membership as the dominant positive term (mean absolute SHAP 1.43, against 0.25 for the next feature). |
| Output | Binary classification: AlphaMissense-only versus ESM1b-only. Outputs are not calibrated probabilities of disagreement direction or clinical risk. |
| Execution time | Full-search and single-prediction timings were not recorded. |
| Availability of software | Python 3.12.11 notebooks and scripts with pinned package versions; continuous-integration workflows reproduce the reports from the saved fits. Code is held in the private project repository; public release and licensing arrangements remain unresolved. |

### Evaluation

| Item | Entry |
| --- | --- |
| Evaluation method | Nested cross-validation grouped by residue position. No independent or temporal held-out dataset and no experimental validation. |
| Performance measures | Mean outer-fold ROC-AUC with fold SD (primary); pooled average precision against prevalence; confusion matrix at a fixed model-score threshold of 0.5 (35 true positives, 32 false positives, 165 true negatives, 5 false negatives), with sensitivity, specificity, precision, F1 (0.654), Matthews correlation coefficient and balanced accuracy (0.856). |
| Comparison | Related studies cited here examine predictor–assay discordance (Livesey and Marsh, 2026), regional agreement among predictors (Fawzy and Marsh, 2025) and protein-level agreement (Jonsson et al., 2026, preprint); this study examines AM-only versus ESM1b-only direction within a selected discordant ABCA4 cohort. Baselines on the same folds: the fixed binary ECD1 score (mean outer-fold ROC-AUC 0.851, pooled AP 0.465) and penalised regression without subset search (0.886 and 0.672 with 133 candidates; 0.852 and 0.598 with 148), against the primary procedure (0.867 and 0.535). |
| Confidence | Fold SDs are reported; conditional position-bootstrap ranges for pooled held-out ROC-AUC and AP use the 2.5th and 97.5th percentiles of 1,000 draws (report_extended/conditional_performance_ranges.csv). They do not describe uncertainty about the primary mean outer-fold ROC-AUC. Neither fold SD nor these conditional ranges is interpreted as a confidence interval. Regional contrasts use the 2.5th and 97.5th percentiles of 2,000 position-cluster draws. These resampling summaries do not account for dependence between neighbouring positions. No significance tests were performed, because ECD1 was identified from these data and variants at neighbouring positions are not independent; differences between procedures are therefore described, not tested. |
| Availability of evaluation | Out-of-fold predictions, per-fold choices, confusion-matrix counts and all report tables are held in the private project repository; no public release is available. |

## References

Brandes N, Goldman G, Wang CH, Ye CJ, Ntranos V. Genome-wide prediction of disease variant effects with a deep protein language model. Nature Genetics. 2023;55:1512-1522. doi:10.1038/s41588-023-01465-0.

Brett-Kennedy. HistoryBasedFeatureSelection. Source code reviewed in the source analysis at commit c4cc869e0995135facfb63f73b0a5eb12b7527a5. https://github.com/Brett-Kennedy/HistoryBasedFeatureSelection.

Chen H, Janizek JD, Lundberg S, Lee SI. True to the model or true to the data? arXiv [preprint]. 2020;arXiv:2006.16234v1. https://arxiv.org/abs/2006.16234v1.

Cheng J, Novati G, Pan J, et al. Accurate proteome-wide missense variant effect prediction with AlphaMissense. Science. 2023;381:eadg7492. doi:10.1126/science.adg7492.

Dinh T, Jang SK, Zaitlen N, Ntranos V. Compressing the collective knowledge of ESM into a single protein language model. Nature Methods. 2026;23:772-784. doi:10.1038/s41592-026-03050-9.

Fawzy M, Marsh JA. Assessing variant effect predictors and disease mechanisms in intrinsically disordered proteins. PLOS Computational Biology. 2025;21:e1013400. doi:10.1371/journal.pcbi.1013400.

Jonsson NF, Marsh JA, Lindorff-Larsen K. Disagreement among variant effect predictors guides experimental prioritization of target proteins. bioRxiv [preprint]. 2026. doi:10.64898/2026.03.18.712765.

Kovacs AS, Portelli S, Silk M, Rodrigues CHM, Ascher DB. MTR3D-AF2: expanding the coverage of spatially derived missense tolerance scores across the human proteome using AlphaFold2. Protein Science. 2024;33:e5112. doi:10.1002/pro.5112.

Kyte J, Doolittle RF. A simple method for displaying the hydropathic character of a protein. Journal of Molecular Biology. 1982;157:105-132. doi:10.1016/0022-2836(82)90515-0.

Liu F, Lee J, Chen J. Molecular structures of the eukaryotic retinal importer ABCA4. eLife. 2021;10:e63524. doi:10.7554/eLife.63524.

Livesey BJ, Marsh JA. Why variant effect predictors and multiplexed assays agree and disagree. Nature Communications. 2026;17:10295. doi:10.1038/s41467-026-77211-x.

Lundberg SM, Lee SI. A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems. 2017;30. https://proceedings.neurips.cc/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html.

Munro D, Singh M. DeMaSk: a deep mutational scanning substitution matrix and its use for variant impact prediction. Bioinformatics. 2020;36:5322-5329. doi:10.1093/bioinformatics/btaa1030.

Pejaver V, Byrne AB, Feng BJ, et al. Calibration of computational tools for missense variant pathogenicity classification and ClinGen recommendations for PP3/BP4 criteria. American Journal of Human Genetics. 2022;109:2163-2177. doi:10.1016/j.ajhg.2022.10.013.

Saito T, Rehmsmeier M. The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. PLOS ONE. 2015;10:e0118432. doi:10.1371/journal.pone.0118432.

Shrake A, Rupley JA. Environment and exposure to solvent of protein atoms. Lysozyme and insulin. Journal of Molecular Biology. 1973;79:351-371. doi:10.1016/0022-2836(73)90011-9.

Tien MZ, Meyer AG, Sydykova DK, Spielman SJ, Wilke CO. Maximum allowed solvent accessibilites of residues in proteins. PLOS ONE. 2013;8:e80635. doi:10.1371/journal.pone.0080635.

Walsh I, Fishman D, Garcia-Gasulla D, et al. DOME: recommendations for supervised machine learning validation in biology. Nature Methods. 2021;18:1122-1127. doi:10.1038/s41592-021-01205-4.

Xie T, Zhang Z, Fang Q, Du B, Gong X. Structural basis of substrate recognition and translocation by human ABCA4. Nature Communications. 2021;12:3853. doi:10.1038/s41467-021-24194-6.

Zhou Y, Pan Q, Pires DEV, Rodrigues CHM, Ascher DB. DDMut: predicting effects of mutations on protein stability using deep learning. Nucleic Acids Research. 2023;51(W1):W122-W128. doi:10.1093/nar/gkad472.
