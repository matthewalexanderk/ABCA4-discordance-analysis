# Regional patterns of discordance between AlphaMissense and ESM1b predictions for ABCA4 missense variants

Research manuscript draft | Exploratory robustness revision | 16 October 2026

## Abstract

**Background:** Computational predictors can provide conflicting assessments of the same missense variant. For ABCA4, a gene associated with Stargardt disease, it is unclear which variant properties are associated with the direction of disagreement between AlphaMissense and ESM1b.

**Methods:** We studied 237 reference-labelled, non-gnomAD ABCA4 missense variants at 190 residue positions for which exactly one predictor made a pathogenic call at its developer-defined threshold. Forty variants were AlphaMissense-only and 197 were ESM1b-only. A history-guided search jointly selected feature subsets and logistic-regression penalties from 148 candidates. Performance was evaluated using five-fold nested cross-validation grouped by residue position. Supporting analyses compared a 133-candidate baseline, penalised regression without subset search, and VESM as an alternative comparator. A descriptive follow-up examined scores, substitutions and structural context within the first exocytoplasmic domain (ECD1). A dated exploratory revision evaluated 44 fixed threshold/cohort scenarios with position-cluster intervals and all 31 offsets of a sequence-block validation of a fixed one-feature regional model.

**Results:** The primary procedure achieved mean held-out ROC-AUC 0.867 (fold SD 0.083) and pooled average precision 0.535, against an AlphaMissense-only prevalence of 0.169. ECD1 membership was retained in all five outer models; membership alone achieved ROC-AUC 0.851 and differed from the model in two threshold-based calls. Within ECD1, residues 43-344 contained 32 AlphaMissense-only and five ESM1b-only variants, whereas residues 345-646 contained three and 29. Feature extension increased ROC-AUC relative to the baseline (0.833) but reduced average precision (0.559). Penalised regression with 133 candidates achieved ROC-AUC 0.886 and average precision 0.672. Both regional share contrasts retained their direction across all 44 scenarios, with substantial effect-size variation. Saved primary pooled subgroup ROC-AUC was 0.607 within ECD1 and 0.400 outside ECD1; the latter contained only five positive variants.

**Conclusions:** Discordance direction was strongly associated with ECD1 location, particularly its N-terminal half. The additional descriptors did not provide a consistent improvement across measures and modelling approaches. These exploratory findings require independent evaluation and do not establish which predictor is correct or explain its mechanism.

**Keywords:** ABCA4; AlphaMissense; ESM1b; missense variants; prediction discordance; protein domains; nested cross-validation

## 1. Introduction

Interpretation of missense variation remains difficult in ABCA4-associated retinal disease. ABCA4 encodes a retinal ABC transporter whose structures reveal large luminal domains and nucleotide-binding domains involved in substrate transport (Xie et al., 2021). A large compendium of ABCA4 variation illustrates the complexity of clinical classification in this gene (Cornelis et al., 2023). Computational scores offer evidence for variants with limited experimental characterisation, but their clinical use requires attention to calibration and to the strength of evidence a score supports (Pejaver et al., 2022).

AlphaMissense and ESM1b represent different approaches to missense-effect prediction. AlphaMissense combines sequence and structural context with training based on human and primate population variation (Cheng et al., 2023). ESM1b is a protein language model whose variant scores compare the likelihood of a substituted residue with that of the reference residue (Brandes et al., 2023). The information each approach uses provides a rationale for examining systematic disagreement, while also making it inappropriate to attribute a difference to any one input without direct evidence.

A comparison of disease-label accuracy asks whether a predictor agrees with an external reference. The present study addresses a separate question: among variants on which the two predictors disagree, which variant and protein-environment features are associated with which predictor alone makes the pathogenic call? The outcome is generated from the predictors' own thresholded scores. Reference labels restrict the analysed population but do not define the modelled outcome.

We used an exploratory, position-grouped modelling framework to characterise discordance between AlphaMissense and ESM1b. The primary analysis evaluated an extended set of 148 descriptors, including domain membership, spatial missense tolerance and cryo-EM-derived measurements. We then described the regional association with ECD1, assessed dependence on feature selection, and examined VESM as a secondary sequence-based comparator. The aim was to characterise a pattern of disagreement rather than to adjudicate individual variants or infer predictor mechanisms.

## 2. Materials and methods

### 2.1. Study design and analysis provenance

This was an exploratory computational analysis of an existing, supervisor-curated variant table. The primary procedure jointly selected feature subsets and regression settings. A frozen 133-candidate ESM1b analysis served as the baseline; the 148-candidate ESM1b analysis was designated primary in the recorded analysis plan. Penalised regression without subset search, VESM comparisons and the ECD1 descriptive analyses were supporting analyses.

ECD1 was identified during earlier exploration of these data, and the design and subsequent feature extensions were informed by that exploration. Specifications for the later runs were recorded before those runs, but the original specification was committed after fitting. The work was not prospectively registered. Nested validation separates computational fitting and selection from held-out observations within each run; it cannot remove optimism arising from earlier study-design choices.

### 2.2. Data sources and cohort definition

The starting annotation table contained 3,915 ABCA4 missense variants. Variant identifiers were joined one-to-one to the released AlphaMissense and ESM1b scores for canonical protein P78363. Duplicate keys, non-finite scores or inconsistent canonical residue positions caused the analysis to stop. Domain boundaries were checked against a dated UniProt snapshot, and input files and model caches were checked using SHA-256 digests.

COSMIC-derived somatic variants and variants of uncertain significance were excluded, leaving 2,648 benign- or pathogenic-reference-labelled variants. Of these, 740 had discordant predictor calls. The primary cohort further excluded gnomAD-derived variants, yielding 237 variants at 190 residue positions. This restriction defines the population described; it does not imply that a variant observed in gnomAD is benign. The supplied records do not fully document how variants occurring in several databases were assigned to one source, how all reference labels were established, or how all original features were generated.

### 2.3. Predictor calls and outcome

AlphaMissense was called pathogenic at a score of at least 0.564, the released likely-pathogenic threshold, which its developers set at 90% precision for pathogenic variants in ClinVar (Cheng et al., 2023). ESM1b was called pathogenic at a score of at most -7.5, the threshold its developers reported for separating pathogenic from benign variants in ClinVar and in HGMD and gnomAD (Brandes et al., 2023). Both cutoffs were therefore set with ClinVar-derived labels, and overlap between those variants and the present reference labels cannot be excluded. No annotated variant had an AlphaMissense score exactly equal to 0.564, so using a strict greater-than rule would give the same cohort. AlphaMissense scores in its ambiguous interval counted as not called pathogenic, which is distinct from a benign classification.

Variants with exactly one pathogenic call entered the discordance analysis. The binary outcome was AlphaMissense-only (1) or ESM1b-only (0). The cohort contained 40 AlphaMissense-only and 197 ESM1b-only variants; the positive-class prevalence was 0.169. Of the 237 variants, 228 had pathogenic reference labels, including all 40 AlphaMissense-only variants. Consequently, the analysis primarily describes disagreement among variants already labelled pathogenic in the supplied records.

### 2.4. Candidate descriptors

The primary set contained 148 candidates in eight families: amino-acid physicochemical properties (17), domain membership (6), empirical substitution effects (1), evolutionary sequence context (6), experimental structure (9), human population constraint (2), predicted disorder and binding (2), and structural environment and stability (105). Family membership was used for interpretation and ablation, not as a separate outcome.

The 133-candidate baseline comprised 132 supplied descriptors and ECD1 membership. The extension added the other five domain indicators, one MTR3D-AF2 score and nine experimental-structure descriptors. ECD1 was defined as residues 43-646 of canonical ABCA4. Other domain indicators represented ECD2, TMD1, TMD2, NBD1 and NBD2. MTR3D-AF2 measured population missense tolerance within a 14 angstrom neighbourhood on the AlphaFold2 model (Kovacs et al., 2024).

Experimental descriptors were derived from unbound (7E7I), substrate-bound (7E7O) and ATP-bound (7E7Q) cryo-EM structures (Xie et al., 2021). They included distances and contact flags for substrate and ATP, relative solvent accessibility and its change, domain-aligned residue movement, local distance changes, and an ECD1-ECD2 interface flag. Solvent accessibility followed the Shrake-Rupley method with residue-specific normalisation (Shrake and Rupley, 1973; Tien et al., 2013). Unresolved residues had missing descriptor values. Raw residue position, identifiers, source, reference labels, predictor scores and calls, and outcome-derived quantities were excluded from the candidates.

### 2.5. Training-only preprocessing and subset search

All fitted preprocessing was learned separately within each training split. Missing values were replaced by training medians, unusable or constant columns were excluded, and retained columns were standardised using training means and standard deviations. Within proposed subsets, a mutual-information ordering determined priority when removing pairs with absolute Pearson correlation of at least 0.90. Variance inflation factors were recalculated iteratively, removing the largest until none exceeded 10. Held-out observations received the training transformations.

An independently implemented adaptation of the history-guided approach described by Kennedy proposed subsets of one, two, three, five or eight candidates (Kennedy, source code). Each training search evaluated every single-feature proposal and 40 initial multi-feature proposals. A random-forest surrogate then ranked 500 new proposals in each of four rounds, with ten evaluated per round. Thus, at most 228 masks were evaluated for 148 candidates and 213 for 133 candidates. The forest proposed subsets; logistic regression was the predictive model. Search history was restarted for each training set and never used outer-test results.

For each subset, the procedure considered L1, L2 and elastic-net logistic regression at C values 0.1, 1 and 10, and an unpenalised model. The elastic-net mixing fraction was 0.5. All models used balanced class weights and seed 42. Failed or non-convergent fits were excluded. Mean inner-fold ROC-AUC selected the subset-setting pair, with deterministic ties favouring fewer proposed features, then the recorded penalty order and smaller C. A final full-cohort fit was reported separately and had no independent performance estimate.

### 2.6. Validation, performance and interpretation

Five outer folds were stratified by outcome and grouped by residue position, so substitutions at the same residue could not occur in both training and test sets. Inner validation used position-grouped folds, preferring five and falling back to three where class coverage required it. Selection, preprocessing and model fitting were repeated within the nested scheme. Each variant received one outer-held-out prediction.

The primary performance measure was the mean of the five outer-fold ROC-AUCs, with sample SD describing variation across folds. Average precision and threshold-based measures used pooled held-out predictions. A fixed probability threshold of 0.5 was used for calls. These probabilities were not calibrated, and balanced class weights alter their scale. Positive-class sensitivity therefore means recovery of AlphaMissense-only variants, not clinical sensitivity for pathogenicity. Average precision was interpreted relative to the positive-class prevalence (Saito and Rehmsmeier, 2015).

Selection frequencies and standardised coefficients described stability across folds. Held-out SHAP values used each fold's training observations as the background and explained linear-model log-odds (Lundberg and Lee, 2017). Feature-family ablation removed each family and repeated the complete nested procedure on the same outer splits. Position bootstrap summaries used 1,000 draws with held-out predictions fixed. Their percentile ranges omit selection and fitting uncertainty and were not interpreted as confidence intervals. No formal significance test was used to choose among the reported procedures. The source analysis used Python 3.12.11 and pinned package versions recorded in requirements.txt; the computational appendix retains the version and cache-verification checks.

### 2.7. Supporting model analyses

Penalised logistic regression was fitted to all 133 or all 148 candidates on the same ESM1b cohort and outer folds. Training-median imputation, exclusion of unusable columns and standardisation were retained; subset search, mutual-information ordering, correlation filtering and VIF filtering were omitted. L1 and elastic-net settings were tuned across ten log-spaced C values from 0.01 to 10. This analysis evaluated dependence on the selection approach rather than replacing the designated primary procedure.

VESM-3B replaced ESM1b in secondary 133- and 148-candidate subset-search analyses (Dinh et al., 2026). VESM was called pathogenic at -8.389 or lower, where its authors' released calibration reaches 0.5. This produced 207 variants at 168 positions, including 79 AlphaMissense-only variants. A separate 133-candidate run used a cutoff of -6.72, matched to ESM1b's pathogenic-call rate. Different cutoffs change the cohort and outcome; VESM and ESM1b performance estimates are therefore not head-to-head estimates on an identical task.

### 2.8. Descriptive ECD1 follow-up

The follow-up used the same ESM1b discordance cohort and fitted no model. First, predictor-score medians and interquartile ranges were tabulated inside and outside ECD1, overall and by discordance direction. Second, positions with multiple substitutions were classified by whether their variants shared or spanned directions; substitutions were described using volume, isoelectric point, Kyte-Doolittle hydropathy (Kyte and Doolittle, 1982), charge, proline/glycine involvement and the DeMaSk matrix (Munro and Singh, 2020).

Third, ECD1 variants were counted by contact with ECD2 and transmembrane helices in the unbound structure and with lipid or N-retinylidene-phosphatidylethanolamine in the substrate-bound structure. Contact was defined by proximity within 5 angstroms, and unresolved residues were counted separately. Fourth, disagreement directions were counted in six approximately equal bins across residues 43-646, and minimum ECD1-NBD1 heavy-atom distances were recorded in unbound and ATP-bound structures. All four descriptive analyses were retained regardless of their findings. Regional proportions use discordant variants as their denominator and do not estimate discordance rates among all possible substitutions.

### 2.9. Dated exploratory robustness revision

The revision specification and machine-readable parameters were committed on 16 October 2026 before this revision was executed (specification commit b98e3811e11f3c998538037f2bb87d7394beefda). The original results and earlier sensitivity analyses had already been seen. This constitutes a dated exploratory specification, not independent preregistration. The primary cohort was checked by complete variant identity, position and outcome against the saved out-of-fold table, in addition to frozen source and input hashes.

Four scopes crossed inclusion/exclusion of gnomAD-source records and VUS reference labels; COSMIC-source records were always excluded. In each scope, all nine combinations of AlphaMissense thresholds 0.464, 0.564 and 0.664 and ESM1b thresholds -8.5, -7.5 and -6.5 were evaluated. Four further scenarios excluded the released AlphaMissense ambiguous band (0.34 <= score < 0.564) at the original thresholds. Four historical broader-cutoff checks used AlphaMissense 0.564 and ESM1b -10. All 44 scenarios were retained. These perturbations are numerical stress tests, not clinical evidence-strength calibrations. VUS labels affect eligibility only; they do not become the outcome.

The main estimand was the AlphaMissense-only share among discordant variants inside ECD1 minus the corresponding share outside ECD1. The follow-up estimand compared residues 43-344 with 345-646. Variant weighting and equal weighting of represented positions were reported separately; mixed-direction positions retained their fractional outcomes. Percentile intervals used 2,000 draws, seed 42, sampling positions with replacement independently within each contrast region and retaining every substitution and each repeated sampled position occurrence. Intervals were withheld if either region had fewer than ten positions or either outcome occupied fewer than five positions across the contrast. These intervals condition on the observed cohort, definitions and prior exploratory selection; no p-values were calculated.

The fixed ECD1 membership score was described with pooled ROC-AUC/AP in every scenario. Saved primary predictions were summarised within each region on the original cohort only. Each original position was then removed in turn, with all its substitutions, to recompute regional effects and fixed-prediction metrics without refitting. A separate fixed one-feature model used training-fold standardisation and balanced L2 logistic regression (C=1, lbfgs, intercept, max_iter=10000, tol=1e-6, seed 42). Five-fold StratifiedGroupKFold used exact positions first and then groups (position - 1 + offset) // 31 for every offset 0-30, with shuffle=True and seed 42. No tuning, subset search, rescue seeds or fold changes were allowed. Every fold required both outcomes and a nonconstant training feature. Fold AUC SD used sample SD; the offsets are sensitivity settings, not independent replicates. This experiment does not rerun or validate the primary 148-candidate selection pipeline under block grouping.

Structural resolution was defined by nonmissing RSA in unbound structure 7E7I and checked against ECD1 contact-table missingness. Regional contrasts were repeated on resolved variants only. A 148-feature provenance inventory recorded documented added-feature generators and unresolved upstream conventions, including the unknown DDMut sign. Source labels and available annotation acquisition dates were audited without re-adjudicating clinical labels or scoring external variants.

## 3. Results

### 3.1. Cohort and regional distribution

Of the 237 primary-cohort variants, 69 lay in ECD1 and 168 outside it. ECD1 contained 35 of the 40 AlphaMissense-only variants and 34 of the 197 ESM1b-only variants. Outside ECD1, there were five AlphaMissense-only and 163 ESM1b-only variants (Table 1). The positive class involved only 28 distinct positions, limiting the independent information available for model development.

**Table 1. Discordance direction by protein region in the primary cohort.**

| Region | AlphaMissense-only | ESM1b-only | Total |
| --- | --- | --- | --- |
| ECD1 (43-646) | 35 | 34 | 69 |
| Outside ECD1 | 5 | 163 | 168 |
| All primary variants | 40 | 197 | 237 |

ECD1, first exocytoplasmic domain. Counts refer to the selected discordant variants; they do not estimate the frequency of discordance among all ABCA4 variants.

### 3.2. Primary held-out performance

The primary joint-selection procedure achieved mean outer-fold ROC-AUC 0.867 (SD 0.083), with fold values ranging from 0.779 to 0.986. Pooled average precision was 0.535 against prevalence 0.169. At the fixed threshold, 35 of 40 AlphaMissense-only variants were recovered and 32 of 197 ESM1b-only variants were called AlphaMissense-only: sensitivity 0.875, specificity 0.838, precision 0.522 and Matthews correlation coefficient 0.593.

The 133-candidate baseline achieved ROC-AUC 0.833 (SD 0.090), average precision 0.559 and Matthews correlation coefficient 0.586. Extension therefore increased mean ROC-AUC but decreased average precision. Three threshold-based calls changed between procedures (R212C and R511C fell below 0.5 and R602W rose above it), a net decrease of one false positive. The ROC-AUC increase was concentrated mainly in the first fold. These descriptive differences do not demonstrate a consistent gain from the added descriptors (Table 2; Figure 1).

**Table 2. Saved held-out performance of primary and supporting procedures.**

| Comparator and procedure | N / AM-only | Candidates | ROC-AUC (SD) | AP |
| --- | --- | --- | --- | --- |
| ESM1b: subset search | 237 / 40 | 148 | 0.867 (0.083) | 0.535 |
| ESM1b: subset search | 237 / 40 | 133 | 0.833 (0.090) | 0.559 |
| ESM1b: penalised | 237 / 40 | 133 | 0.886 (0.083) | 0.672 |
| ESM1b: penalised | 237 / 40 | 148 | 0.852 (0.089) | 0.598 |
| VESM: subset search | 207 / 79 | 133 | 0.830 (0.092) | 0.777 |
| VESM: subset search | 207 / 79 | 148 | 0.813 (0.068) | 0.672 |

The first row is the designated primary analysis. ROC-AUC is the mean of five outer-fold values; SD describes fold variation, not a confidence interval. AP is pooled average precision. Positive-class prevalence is 0.169 for ESM1b and 0.382 for VESM. Comparator cohorts differ, so their AP values are not directly comparable as estimates on one task.

![ESM1b procedure performance](figures/figure1.png)

**Figure 1. Performance on the same ESM1b discordance cohort.** Panel A shows mean outer-fold ROC-AUC with fold SD, not confidence intervals. Panel B shows pooled average precision; the dashed line marks the positive-class prevalence. All results come from saved reports; the procedures were not refitted for this figure.

### 3.3. ECD1 dominated model interpretation

ECD1 membership was retained with a positive coefficient in every outer model and had the largest mean absolute held-out SHAP value (1.43, compared with 0.25 for the next feature). Across folds, 17 different features were retained, with mean pairwise Jaccard overlap 0.20. The remainder of the selected feature sets was therefore substantially less stable than ECD1 membership.

Among the added candidates, local structural change on ATP binding was active in one fold. NBD2 and TMD2 membership were each retained in one fold with zero coefficients. Removing the six-member domain family reduced mean ROC-AUC by 0.141 to 0.726, with reductions in four of five folds. Ablation evaluates the whole search procedure with a family unavailable; it does not isolate an individual biological effect.

ECD1 membership alone, used as a fixed binary score on the same outer folds, achieved mean ROC-AUC 0.851 and average precision 0.465. Its binary calls differed from the primary model in two variants. Thus, the main threshold-based behaviour was close to a simple regional rule, although the model provided different rankings and higher average precision.

### 3.4. Sensitivity to selection method and comparator

Penalised regression without subset search achieved ROC-AUC 0.886 (SD 0.083) and average precision 0.672 with 133 candidates. With 148 candidates, the corresponding values were 0.852 (SD 0.089) and 0.598 (Table 2). ECD1 membership had a positive non-zero coefficient in every fold. DDMut had a negative coefficient in five folds with 133 candidates and four with 148; the sign cannot be translated into a stability mechanism because the supplied feature's generator convention is incompletely documented. The stronger saved performance of the 133-candidate penalised approach indicates that the wide subset search did not establish an advantage on these data.

For VESM, the 133-candidate analysis achieved ROC-AUC 0.830 (SD 0.092) and average precision 0.777 against prevalence 0.382. ECD1 membership was retained in four folds. With 148 candidates, ROC-AUC was 0.813 (SD 0.068) and average precision 0.672; distance to ATP was retained in four folds, while ECD1 membership was retained in one. The distance largely reflected position within the luminal domains. At the rate-matched VESM cutoff, the 133-candidate run contained 243 variants, including 32 AlphaMissense-only, and achieved ROC-AUC 0.768 and average precision 0.315. The regional association persisted, but the task and its measured performance depended on the comparator and cutoff.

### 3.5. Discordance concentrated in the N-terminal half of ECD1

The six-bin description showed a pronounced change across ECD1 (Figure 2). Residues 43-344 contained 32 AlphaMissense-only and five ESM1b-only variants; residues 345-646 contained three and 29. In the six successive bins, AlphaMissense-only variants numbered 10 of 12, 14 of 16, 8 of 9, 1 of 8, 0 of 10 and 2 of 14. This localised the observed enrichment to the N-terminal portion of the domain, within the selected discordance cohort.

![Discordance directions along ECD1](figures/figure2.png)

**Figure 2. Distribution of discordance directions along ECD1.** Stacked bars show counts, labelled within each segment, in the six intervals used by the descriptive analysis. The first three intervals contain 32 AlphaMissense-only and five ESM1b-only variants; the last three contain three and 29. The denominator is discordant variants in the analysed cohort, not all variants at these positions.

Among AlphaMissense-only variants in ECD1, median ESM1b score was -4.68 (IQR -5.63 to -4.06), 2.82 score units above its pathogenic cutoff, and median AlphaMissense score was 0.74 (0.68-0.82). Among ESM1b-only variants, ESM1b medians were similar inside and outside ECD1 (-9.71 and -9.80), as were AlphaMissense medians (0.36 and 0.35; Table 3). These distributions are conditioned on disagreement and cannot independently demonstrate a general predictor bias across ABCA4.

**Table 3. Predictor-score distributions by region and discordance direction.**

| Direction | Region | N | AlphaMissense: median (IQR) | ESM1b: median (IQR) |
| --- | --- | --- | --- | --- |
| AM-only | ECD1 | 35 | 0.74 (0.68 to 0.82) | -4.68 (-5.63 to -4.06) |
| AM-only | Outside | 5 | 0.81 (0.65 to 0.94) | -6.05 (-6.65 to -4.58) |
| ESM1b-only | ECD1 | 34 | 0.36 (0.23 to 0.44) | -9.71 (-10.40 to -8.63) |
| ESM1b-only | Outside | 163 | 0.35 (0.23 to 0.46) | -9.80 (-11.19 to -8.97) |

AM-only denotes AlphaMissense-only; IQR, interquartile range. Pathogenic-call thresholds were AlphaMissense >=0.564 and ESM1b <=-7.5. The cohort was selected using these scores, which constrains their distributions.

### 3.6. Substitutions and structural context

Only two of 190 positions carried cohort substitutions in both directions: A60V (AlphaMissense-only) and A60G (ESM1b-only) in ECD1, and I1100T (AlphaMissense-only) and I1100M (ESM1b-only) in NBD1. The small number of split positions precluded a general substitution-level explanation.

Eleven of 35 AlphaMissense-only ECD1 variants were unresolved in the unbound cryo-EM structure, compared with none of 34 ESM1b-only ECD1 variants. Among resolved variants, ECD2 contacts occurred in seven of 24 and ten of 34, respectively. Contacts with transmembrane helices occurred in two and zero variants; lipid or substrate contacts occurred in two and one. These sparse counts provide limited evidence for a contact-based explanation and must be interpreted alongside differential structural coverage.

Minimum ECD1-NBD1 distances were 39.4 angstroms in the unbound structure and 40.1 angstroms in the ATP-bound structure. These selected states do not show direct contact between the domains. They do not exclude indirect coupling or conformations absent from the structures.

### 3.7. Regional direction persisted across fixed sensitivity scenarios

At the original thresholds and scope, the AlphaMissense-only share was 35/69 (50.7%) inside ECD1 and 5/168 (3.0%) outside. The variant-weighted difference was 0.477 (position-cluster percentile interval 0.311-0.627); the position-equal difference was 0.400 (0.268-0.547). The uncorrected odds ratio was 33.56. Within ECD1, the N-terminal minus C-terminal share difference was 0.771 (0.570-0.922), or 0.746 (0.561-0.903) with equal position weighting; the uncorrected odds ratio was 61.87. These intervals describe conditional sampling variation and omit design-selection uncertainty.

All 44 scenarios retained a positive point estimate for both contrasts and both weighting schemes. The ECD1-minus-outside difference ranged from 0.153 to 0.638 with variant weighting and from 0.137 to 0.536 with equal position weighting. The N-terminal-minus-C-terminal difference ranged from 0.335 to 0.826 and from 0.375 to 0.799, respectively. Thus direction persisted across the specified changes while magnitude depended materially on the threshold and cohort definition. All 88 contrasts met the specified position-count gates for interval calculation; this does not make them confirmatory tests.

**Table 4. Cohort composition at the original thresholds under the four eligibility scopes.**

| Scope | gnomAD / VUS inclusion | Variants / positions | AM-only / ESM1b-only |
| --- | --- | --- | --- |
| B0 | Neither | 237 / 190 | 40 / 197 |
| B1 | gnomAD only | 740 / 570 | 82 / 658 |
| B2 | VUS only | 466 / 386 | 64 / 402 |
| B3 | Both | 969 / 703 | 106 / 863 |

COSMIC-source records are excluded throughout. Across all 44 scenarios the discordant cohort ranged from 131 to 1,269 variants and 110 to 880 positions. The nominal B1, B2 and B3 scopes added 503, 229 and 732 variants to the original anchor, respectively, with none lost. Eligibility, joint predictor calls, prevalence, regional counts, cohort overlap, fixed-score metrics and every scenario's interval are supplied as complete tables rather than selecting a preferred scenario.

### 3.8. Overall ranking did not imply useful within-region discrimination

The saved primary model's pooled ROC-AUC was 0.857 overall, distinct from the historical mean-fold value of 0.867. Its pooled subgroup ROC-AUC was 0.607 in ECD1 and 0.400 outside ECD1 (Table 5). Outside ECD1 there were only five AlphaMissense-only variants at five positions; its ranking estimate therefore has limited precision. These summaries suggest that much of the observed global ranking reflects regional separation and provide limited evidence of useful ranking within a region.

**Table 5. Original primary out-of-fold predictions by region.**

| Region | AM-only / total | Pooled ROC-AUC | Pooled AP / prevalence |
| --- | --- | --- | --- |
| All | 40 / 237 | 0.857 | 0.535 / 0.169 |
| ECD1 | 35 / 69 | 0.607 | 0.578 / 0.507 |
| Outside ECD1 | 5 / 168 | 0.400 | 0.029 / 0.030 |

The fixed ECD1 indicator itself has pooled ROC-AUC 0.851 and AP 0.465 overall at the original thresholds; these are not mean-fold model metrics. Within either region it is constant, so its ROC-AUC is 0.5 and AP equals subgroup prevalence. No primary predictions were relabelled or treated as held-out validation on newly eligible variants.

Dropping any one of the 190 positions left the variant-weighted ECD1 contrast between 0.439 and 0.493 and the N-terminal contrast between 0.750 and 0.832, without a direction reversal. The corresponding position-equal ranges were 0.389-0.409 and 0.738-0.782. Saved-prediction pooled AUC ranged from 0.842 to 0.878 and AP from 0.481 to 0.590. This measures influence on fixed predictions and observed regional summaries, not stability of a refitted model.

### 3.9. Block grouping and structural coverage qualified the regional result

All 31 offsets were feasible for the fixed simple regional model. Mean-fold ROC-AUC across offsets had median 0.848 and range 0.838-0.857, compared with 0.851 for this model under exact-position grouping. Pooled AP had median 0.401 and range 0.371-0.441, compared with 0.432 for exact-position grouping and prevalence 0.169. Each offset's folds, counts, confusion matrix entries and held-out scores are supplied. These are dependent sensitivity settings of a one-feature model; they do not establish that the primary subset-search procedure is free from neighbouring-residue optimism. Blocks can split nearby positions and do not remove three-dimensional dependence.

The resolved-only analysis removed 16 variants: 11 AlphaMissense-only variants inside ECD1 and five ESM1b-only variants outside it. ECD1 contact missingness agreed with the RSA-based resolution flag. The restricted ECD1-minus-outside variant-weighted difference was 0.383 and the N-terminal-minus-C-terminal difference was 0.714; the position-equal differences were 0.339 and 0.701. Structural coverage therefore changed cohort composition and effect magnitude while retaining direction. The restricted cohort is selected by structural resolution and is not independent replication.

The provenance audit documented added region, MTR3D-AF2 and structural annotations using saved scripts and acquisition records. Complete generator/version records for older supplied descriptors and the DDMut sign convention remained unresolved. Clinical-source freeze dates, record-level reassessment dates, source-assignment criteria and independence from predictor training could not be established. No external validation cohort was evaluated.

## 4. Discussion

The main finding is a regional association between ABCA4 discordance direction and ECD1, concentrated descriptively in residues 43-344. ECD1 membership was stable across the primary outer models, remained prominent under penalised regression without subset search, and recurred in the VESM comparison. A simple membership score reproduced almost all threshold-based calls of the primary model. The results therefore support a description of where disagreement occurs more strongly than a detailed, stable multifeature explanation.

The dated exploratory revision supports persistence of the regional direction across the specified threshold and eligibility changes, with marked variation in magnitude. Equal position weighting, position deletion and resolved-only descriptions retained that direction. This is a narrower claim than threshold-independent effect size or independent replication. The weak within-region primary ranking further limits interpretation of the global discrimination. Block validation supports a regional pattern for the fixed simple model only, while leaving the primary feature-selection procedure's response to neighbouring-residue grouping untested.

The feature-extension experiment provided mixed evidence. Mean ROC-AUC increased in the primary subset-search procedure, whereas average precision decreased. Extension reduced both measures in the penalised regression and VESM analyses. Consequently, the added domain, tolerance and structural measurements did not establish a consistent incremental benefit. Their availability can also alter the path taken by a finite search, so an apparent effect of adding or removing a family cannot be read solely as that family's biological information content. The two regional tolerance scores, MTR3D-AF2 and the supplied MTR score, were available to every search and were retained in no outer model.

The penalised sensitivity analysis is important for interpreting the modelling contribution. Its 133-candidate version scored higher than the primary procedure on both reported ranking measures. This does not justify selecting a new primary model from held-out performance; it shows that the more elaborate subset search did not demonstrate superiority. The original primary designation is retained, and the sensitivity result qualifies the value of the search rather than being hidden by it.

The ECD1 follow-up refines the regional description but does not resolve predictor mechanism. The AlphaMissense-only variants in ECD1 were not generally close to the ESM1b cutoff, and the N-terminal concentration is compatible with differing representations of local sequence constraints. However, the score distributions are constrained by cohort selection, the structures have unequal coverage across directions, and only two positions span both directions. No experiment directly interrogated the inputs or learned representations of either predictor. Claims that structural information caused AlphaMissense to be correct, or that ESM1b failed because of a specific mechanism, would therefore exceed the evidence.

Several limitations restrict generalisation. There were only 40 AlphaMissense-only variants at 28 positions relative to 148 candidates. Grouping by residue reduced direct substitution-level leakage but did not remove dependence between neighbouring residues or the shared context of one protein. Earlier exploration informed ECD1 inclusion and later feature choices, which nested validation cannot reverse. Feature selections other than ECD1 were unstable. Reference-label provenance, source overlap and some feature-generation conventions were incompletely documented. The primary cohort excludes uncertain and gnomAD-derived variants; the revision includes both as explicit sensitivity scopes. The primary cohort consists predominantly of pathogenic reference labels; it is not representative of all ABCA4 variation or a clinical diagnostic population.

Uncertainty reporting also has limits. Fold SDs describe variation across the chosen splits and are not confidence intervals. The original model bootstrap ranges condition on saved predictions and omit model-development uncertainty. The new regional position-cluster intervals also omit uncertainty from prior region and study-design selection; agreement across 44 related scenarios is not 44 independent replications. Balanced class weights and an untuned 0.5 threshold do not yield calibrated clinical probabilities. VESM and ESM1b cohorts differ, and VESM learned partly from ESM1b, so the secondary comparator is not an independent replication. Developer-defined thresholds do not by themselves establish clinically calibrated evidence strengths (Pejaver et al., 2022).

An appropriate next evaluation would freeze the present regional definitions and model choices before examining ABCA4 variants classified after the source dataset. ECD1 membership alone should be retained as a simple comparator, with performance and calibration assessed against the specific intended use. Independent functional data could then test whether the observed regional discordance aligns with effects on ABCA4 function. Such work is needed before extending the current descriptive association into an accuracy or mechanistic claim.

## 5. Conclusions

Among the analysed ABCA4 variants, the direction of AlphaMissense-ESM1b disagreement was strongly associated with ECD1 membership and, descriptively, with its N-terminal half. The regional direction persisted across the 44 specified scenarios, although effect magnitude varied and within-region ranking was limited. The regional signal was more stable than the remaining selected descriptors, and broader feature sets did not produce consistent gains. The findings characterise an exploratory pattern of disagreement and require independent evaluation; they do not adjudicate pathogenicity or establish how either predictor reaches its scores.

## Data and code availability

The analysis notebooks, saved reports, model caches and provenance records are maintained in the ABCA4-discordance-analysis repository at https://github.com/matthewalexanderk/ABCA4-discordance-analysis. The repository was private when this draft was prepared; access and a persistent release must be arranged before publication. Some inputs carry separate redistribution restrictions, including source-database terms and the AlphaMissense release licence. Public availability of all underlying data cannot be claimed from the present repository alone.

## References

Brandes N, Goldman G, Wang CH, Ye CJ, Ntranos V. Genome-wide prediction of disease variant effects with a deep protein language model. Nature Genetics. 2023;55:1512-1522. doi:10.1038/s41588-023-01465-0.

Cheng J, Novati G, Pan J, et al. Accurate proteome-wide missense variant effect prediction with AlphaMissense. Science. 2023;381:eadg7492. doi:10.1126/science.adg7492.

Cornelis SS, Bauwens M, Haer-Wigman L, et al. Compendium of clinical variant classification for 2,246 unique ABCA4 variants to clarify variant pathogenicity in Stargardt disease using a modified ACMG/AMP framework. Human Mutation. 2023;2023:6815504. doi:10.1155/2023/6815504.

Dinh T, Jang SK, Zaitlen N, Ntranos V. Compressing the collective knowledge of ESM into a single protein language model. Nature Methods. 2026;23:772-784. doi:10.1038/s41592-026-03050-9.

Kovacs AS, Portelli S, Silk M, Rodrigues CHM, Ascher DB. MTR3D-AF2: expanding the coverage of spatially derived missense tolerance scores across the human proteome using AlphaFold2. Protein Science. 2024;33:e5112. doi:10.1002/pro.5112.

Kyte J, Doolittle RF. A simple method for displaying the hydropathic character of a protein. Journal of Molecular Biology. 1982;157:105-132. doi:10.1016/0022-2836(82)90515-0.

Lundberg SM, Lee SI. A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems. 2017;30. https://proceedings.neurips.cc/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html.

Kennedy WB. HistoryBasedFeatureSelection. Source code reviewed in the source analysis at commit c4cc869e0995135facfb63f73b0a5eb12b7527a5. https://github.com/Brett-Kennedy/HistoryBasedFeatureSelection.

Munro D, Singh M. DeMaSk: a deep mutational scanning substitution matrix and its use for variant impact prediction. Bioinformatics. 2020;36:5322-5329. doi:10.1093/bioinformatics/btaa1030.

Pejaver V, Byrne AB, Feng BJ, et al. Calibration of computational tools for missense variant pathogenicity classification and ClinGen recommendations for PP3/BP4 criteria. American Journal of Human Genetics. 2022;109:2163-2177. doi:10.1016/j.ajhg.2022.10.013.

Saito T, Rehmsmeier M. The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. PLOS ONE. 2015;10:e0118432. doi:10.1371/journal.pone.0118432.

Shrake A, Rupley JA. Environment and exposure to solvent of protein atoms. Lysozyme and insulin. Journal of Molecular Biology. 1973;79:351-371. doi:10.1016/0022-2836(73)90011-9.

Tien MZ, Meyer AG, Sydykova DK, Spielman SJ, Wilke CO. Maximum allowed solvent accessibilities of residues in proteins. PLOS ONE. 2013;8:e80635. doi:10.1371/journal.pone.0080635.

Xie T, Zhang Z, Fang Q, Du B, Gong X. Structural basis of substrate recognition and translocation by human ABCA4. Nature Communications. 2021;12:3853. doi:10.1038/s41467-021-24194-6.

## Preparation record - excluded from the manuscript text

This draft retains the original saved primary analysis and adds the dated exploratory robustness revision. Only the fixed simple regional model was newly fitted; the primary model-selection pipeline was not refitted. Numerical results were transcribed from the saved repository reports and checked against those tables. The combined computational appendix was executed end-to-end from saved fits in the pinned Python 3.12.11 environment, regenerating all 21 CSV reports byte-identically; the original primary models were not refitted. The dated robustness revision separately fitted only the fixed simple regional model and generated all 44 scenarios and 31 block offsets. Figures were redrawn from saved aggregate results, without generating synthetic observations.

Before submission, the authors must supply and approve authorship, affiliations, corresponding-author details, contributions, funding, competing interests, and the applicable ethics statement. The target journal and its reporting requirements have not been specified. Data permissions, a persistent code/data release, the complete bibliography and the original full-search refit and independent evaluation require author review. This preparation record is editorial material and should be removed from the submitted manuscript.
