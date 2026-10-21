# Regional variation in AlphaMissense–ESM1b discordance direction in ABCA4

## Abstract

Missense-effect predictors can disagree, but the direction of that disagreement may vary across a protein. We examined 237 reference-labelled ABCA4 variants at 190 residue positions for which exactly one of AlphaMissense and ESM1b made a pathogenic call. AlphaMissense-only calls defined the positive outcome (40 variants). Earlier exploration identified the first exocytoplasmic domain (ECD1) and the contrast between its halves, informing its inclusion as a candidate in a 148-candidate subset-search procedure evaluated by position-grouped nested cross-validation. ECD1 contained 35 AlphaMissense-only and 34 ESM1b-only variants, compared with five and 163 outside ECD1. The AlphaMissense-only share difference was 0.477 (conditional position-cluster percentile interval 0.311-0.627); this interval excludes uncertainty from choosing the region in these data. Within ECD1, AlphaMissense-only calls were concentrated in its N-terminal half. The primary procedure achieved a mean outer-fold area under the receiver operating characteristic curve (ROC-AUC) of 0.867 and pooled average precision of 0.535 against prevalence 0.169. A penalised regression with 133 candidates, one of several supporting procedures, achieved 0.886 and 0.672, respectively. Primary pooled ROC-AUC was only 0.607 within ECD1 and 0.400 outside it, where five positives were available. Regional contrasts retained their direction across 44 overlapping threshold and eligibility scenarios, although their magnitude varied. These exploratory findings describe regional differences in discordance direction within a selected discordant cohort. They neither estimate regional disagreement rates nor identify which predictor is correct. Independent evaluation is needed before assigning clinical or mechanistic significance.

**Keywords:** ABCA4; AlphaMissense; ESM1b; variant-effect prediction; discordance direction; protein domains

## 1. Introduction

Interpreting missense variation in ABCA4 is complicated by extensive clinical variation and the architecture of a transporter containing large luminal and nucleotide-binding domains [1, 2]. Computational predictions can contribute evidence, but their clinical strength depends on calibration and context [3]. In a ClinVar benchmark restricted to variants present in gnomAD across inherited-retinal-disease genes and excluding ambiguous AlphaMissense scores, ABCA4 specificity was 100% among 22 evaluable benign-reference variants (reported 95% confidence interval 85.1-100%). The study also identified limitations for hypomorphic variants, particularly in ABCA4-associated Stargardt disease [4]. Predictor performance therefore requires interpretation within the population and task in which it is evaluated.

AlphaMissense combines sequence and structural context, whereas ESM1b scores substitutions using a protein language model [5, 6]. Their different approaches motivate asking whether disagreement has a regional pattern. Related work associates predictor–assay disagreement with burial, hydrophobicity and disorder [7], while a preprint examines protein-level variation in agreement among predictors and its structural and gene-level associations [8]. These studies provide context for investigating disagreement, but disagreement alone cannot reveal which predictor is correct or identify the input responsible for a difference.

**Draft related-work paragraph.** Regional variation in agreement among predictors has been examined using pairwise Cohen's kappa across ordered and disordered protein regions, with binary calls defined by globally selected thresholds [9]. Within ABCA4, a preprint developed a random-forest classifier of reference pathogenicity in the RD1/RD2 regulatory domains using 18 labelled variants and leave-one-out cross-validation [10]. These studies concern regional agreement or reference pathogenicity, whereas the present outcome is AlphaMissense-only versus ESM1b-only direction within a selected discordant cohort.

Here, we asked which variant and protein-context properties are associated with discordance direction among ABCA4 variants receiving exactly one pathogenic call. We combined position-grouped modelling with descriptive regional comparisons and sensitivity checks. The outcome was the direction of predictor disagreement, not agreement with a clinical reference standard. Our aim was to characterise regional separation and assess how much additional information the multifeature models provided within this selected cohort.

## 2. Materials and methods

### 2.1. Study design and variant cohort

The study used an existing supplied curated table of 3,915 ABCA4 missense variants. Earlier exploration identified ECD1, informed subsequent feature choices and first described the contrast between its halves. The study was not prospectively registered. The designated primary analysis was the 148-candidate subset search; supporting results were not used to replace it with a better-performing procedure. Nested validation separated computational selection from outer testing but could not remove optimism introduced by earlier study-design choices.

Variant keys were joined one-to-one to AlphaMissense and ESM1b scores for canonical human ABCA4, UniProt P78363. AlphaMissense scores were taken from the released substitution file (Zenodo record 8208688, version 1), which is distributed under the CC BY-NC-SA 4.0 licence. Duplicate keys, non-finite scores and inconsistent residue positions caused execution to stop. Excluding COSMIC-source records and variants with uncertain-significance reference labels left 2,648 labelled variants, including 740 discordant variants. Excluding gnomAD-source records yielded the primary cohort of 237 variants at 190 positions. Source precedence, complete clinical-label provenance and original clinical freeze dates were not established from the supplied records.

Pathogenic calls were defined as AlphaMissense ≥0.564 and ESM1b ≤-7.5. AlphaMissense's released likely-pathogenic cutoff was set at 90% precision for pathogenic ClinVar variants [5]. The ESM1b developers reported their cutoff for distinguishing pathogenic and benign variants in ClinVar and Human Gene Mutation Database (HGMD)/gnomAD benchmarks [6]. These are study definitions, not a new clinical calibration. In the genome-wide calibration of Bergquist et al. [11], scores at these developer cutoffs lie within indeterminate intervals and do not reach supporting-level evidence for pathogenicity. AlphaMissense scores in the ambiguous band counted as not called pathogenic, which does not imply benignity.

Eligibility required exactly one pathogenic call. AlphaMissense-only (AM-only) was coded positive (40 variants), and ESM1b-only negative (197 variants). Reference labels restricted eligibility without defining the outcome. Of the 237 variants, 228 had pathogenic reference labels, including all 40 positives. The primary variants comprised 164 ClinVar, 63 LOVD and 10 Cornelis-source records. Both cutoffs were set or reported against ClinVar; whether these exact records entered the developers' threshold work was not established. This selected cohort is not a representative clinical diagnostic population.

### 2.2. Candidate descriptors and modelling

The primary feature set contained 148 candidates in eight families. It extended a 133-candidate baseline with five additional domain indicators, a 14-angstrom MTR3D-AF2 missense tolerance score and nine experimental-structure descriptors. ECD1 membership represented residues 43-646 inclusive, checked against the saved UniProt annotation. Additional structural descriptors came from cryo-EM entries 7E7I, 7E7O and 7E7Q [2], and the population-constraint annotation followed MTR3D-AF2 [12]. Predictor scores and calls, reference labels, source identifiers, variant identifiers, raw position and outcome-derived quantities were excluded from predictor inputs.

Five stratified outer folds grouped substitutions by residue position. Within each outer training set, position-grouped inner validation selected descriptor subsets and logistic-regression settings [13]. Missing-value handling, column filtering, standardisation and within-subset redundancy filtering were fitted using training observations only. The history-guided proposal search was independently implemented after Brett-Kennedy's HistoryBasedFeatureSelection [14]. It evaluated subsets of one, two, three, five or eight candidates with L1, L2, elastic-net or unpenalised logistic regression. Balanced class weights and seed 42 were used. Supplementary Sections S1-S3 provide the feature definitions, search settings, convergence rules and tie handling.

### 2.3. Performance and model interpretation

The primary performance measure was the mean area under the receiver operating characteristic curve (ROC-AUC) across outer folds, reported with the sample standard deviation (SD). Average precision (AP) and threshold-based measures used pooled held-out predictions. Threshold-based measures used a fixed model-score threshold of 0.5; sensitivity (recall) measures recovery of AM-only variants and specificity measures recognition of ESM1b-only variants, rather than clinical pathogenicity. AP was interpreted alongside positive-class prevalence [15]. Model scores fitted with balanced class weights are not calibrated probabilities of disagreement direction or clinical risk. Pooled ROC-AUC and AP combine scores from separately fitted outer models, so differences in score scale between folds can affect pooled rankings. Because folds were grouped by exact position, these held-out estimates describe performance on unseen positions within ABCA4 under the same region definitions; they do not estimate generalisation to unseen regions or other genes.

Supporting procedures comprised the 133-candidate baseline, penalised regression without subset search, feature-family ablation and VESM-3B as a sequence-only comparator [16], with scores from MissenseDB version 2.0 (doi:10.5281/zenodo.20926851; CC BY 4.0 licence). Held-out SHapley Additive exPlanations (SHAP) described model contributions [17]. SHAP used an Independent masker; correlated predictors can complicate interpretation, and attribution does not establish independent biological effects [18]. For these linear models, each SHAP value is the coefficient multiplied by the input's deviation from its background mean, so it rescales the coefficients rather than providing separate evidence. Full settings and supporting results are provided in Supplementary Sections S4 and S7. Supplementary Table S5 summarises the machine-learning procedure following DOME recommendations [19].

### 2.4. Regional descriptions and sensitivity checks

Regional descriptions compared ECD1 with the rest of the protein and its two equal 302-residue intervals, 43-344 and 345-646. These halves were examined during the earlier exploratory follow-up. Six intervals described the within-ECD1 distribution. Predictor-score, substitution and structural-contact summaries used the same selected discordant cohort. Substitution summaries included Kyte-Doolittle hydropathy [20] (Supplementary Section S5). Their denominators were discordant variants, not all possible ABCA4 substitutions.

A dated exploratory specification preceded the robustness calculations but followed the earlier findings. It defined 44 scenarios: nine threshold pairs in each of four gnomAD/VUS eligibility scopes, four ambiguous-band exclusions and four checks using a stricter ESM1b cutoff of -10. COSMIC-source records were excluded throughout, and every scenario was retained. Exact definitions are in Supplementary Section S6; Table S3 reports cohort composition at the original thresholds.

Regional effects were differences in AM-only share, reported with variant weighting and equal weighting of represented positions. Mixed-direction positions retained fractional outcomes. Conditional intervals used the 2.5th and 97.5th percentiles of 2,000 position-cluster bootstrap draws, independently resampling positions within each contrast region and retaining all substitutions and sampling multiplicity. Sparse-position gates and seed were specified before these robustness calculations. The intervals exclude uncertainty from earlier region and study-design selection and do not account for dependence between neighbouring positions; no p-values were calculated.

Additional checks removed each original position without refitting, summarised saved primary predictions within regions and restricted descriptions to structurally resolved variants. A cross-validated ECD1-only logistic model was evaluated under five-fold exact-position grouping and all 31 offsets of 31-residue block grouping. This experiment did not repeat the primary subset search. Supplementary Sections S6, S9 and S10 contain the detailed settings, results and evidence locations.

## 3. Results

### 3.1. Discordance direction differed between ABCA4 regions

The primary cohort contained 40 AM-only and 197 ESM1b-only variants, giving positive-class prevalence 0.169. ECD1 contained 69 variants, nearly evenly divided between directions; only five of the 168 variants outside ECD1 were AM-only (Table 1). The ECD1-minus-outside AM-only share difference was 0.477 (conditional position-cluster interval 0.311-0.627), or 0.400 (0.268-0.547) under equal position weighting. These contrasts are descriptive and post hoc because ECD1 was identified during exploration of these data.

**Table 1. Discordance direction by region in the primary cohort.**

| Region | AM-only | ESM1b-only | Total |
| --- | --- | --- | --- |
| ECD1, residues 43-646 | 35 | 34 | 69 |
| Outside ECD1 | 5 | 163 | 168 |
| ECD1 N-terminal half, 43-344 | 32 | 5 | 37 |
| ECD1 C-terminal half, 345-646 | 3 | 29 | 32 |

The last two rows subdivide the first row. Counts refer to selected discordant variants, not discordance rates among all variants.

Within ECD1, the N-terminal-minus-C-terminal share difference was 0.771 (0.570-0.922), or 0.746 (0.561-0.903) under equal position weighting. AM-only counts in the six successive intervals were 10/12, 14/16, 8/9, 1/8, 0/10 and 2/14 (Figure 1). The observed concentration therefore lay in the N-terminal portion of ECD1.

![Stacked counts across ECD1 intervals 43-143, 144-243, 244-344, 345-445, 446-545 and 546-646: AM-only counts 10, 14, 8, 1, 0 and 2; ESM1b-only counts 2, 2, 1, 7, 10 and 12. AM-only variants concentrate in the first three intervals of this selected discordant cohort.](figures/ecd1_direction.png)

**Figure 1. Distribution of discordance directions along ECD1.** Stacked counts show AM-only and ESM1b-only variants in six descriptive residue intervals. The N-terminal three intervals contain 32 AM-only and five ESM1b-only variants; the C-terminal three contain three and 29. The denominator is the selected discordant cohort.

### 3.2. Regional information dominated the primary models

The primary procedure achieved mean outer-fold ROC-AUC 0.867 (SD 0.083) and pooled AP 0.535 (Table 2). ECD1 membership had a positive coefficient in all five outer models and the largest mean absolute held-out SHAP value. Across the five folds, 17 distinct features were retained, including ECD1, with mean pairwise Jaccard overlap 0.20. The remaining feature selections were less stable than ECD1 membership. Neither MTR3D-AF2 nor the supplied MTR score was retained in a primary outer model; non-selection does not establish absence of a regional association for these annotations.

**Table 2. Primary and supporting procedures on the same ESM1b discordance cohort.**

**Table 2A. Threshold-independent discrimination.**

| Procedure | Candidates | Mean outer-fold ROC-AUC (SD) | Pooled AP |
| --- | --- | --- | --- |
| Subset search, baseline | 133 | 0.833 (0.090) | 0.559 |
| Subset search, designated primary | 148 | 0.867 (0.083) | 0.535 |
| Penalised regression | 133 | 0.886 (0.083) | 0.672 |
| Penalised regression | 148 | 0.852 (0.089) | 0.598 |

**Table 2B. Classification metrics at the fixed model-score threshold of 0.5.**

| Procedure | Candidates | MCC | F1 score | Sensitivity (recall) | Specificity | Precision | Balanced accuracy |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Subset search, baseline | 133 | 0.586 | 0.648 | 0.875 | 0.832 | 0.515 | 0.854 |
| Subset search, designated primary | 148 | 0.593 | 0.654 | 0.875 | 0.838 | 0.522 | 0.856 |
| Penalised regression | 133 | 0.600 | 0.660 | 0.875 | 0.843 | 0.530 | 0.859 |
| Penalised regression | 148 | 0.573 | 0.636 | 0.875 | 0.822 | 0.500 | 0.849 |

All procedures use 237 variants, 40 positives and the same outer splits. SD describes fold variation, not a confidence interval. Both candidate count and procedure differ between the primary row and the strongest supporting penalised result. Table 2B uses pooled held-out predictions; MCC denotes Matthews correlation coefficient. Sensitivity measures recovery of AM-only variants and specificity measures recognition of ESM1b-only variants.

At the fixed 0.5 threshold, the primary model recovered 35 of 40 AM-only variants and classified 32 of 197 ESM1b-only variants as AM-only (Table 2B; Supplementary Section S7).

At 148 candidates, penalised regression had lower ROC-AUC and higher AP than the primary subset search. With 133 candidates, penalised regression achieved higher values on both measures (Figure 2). Neither subset search nor feature extension demonstrated a consistent advantage. The designated primary procedure was retained rather than chosen from these outer-held-out comparisons.

![Four procedures evaluated on the same 237 variants: baseline subset search with 133 candidates, primary subset search with 148, and penalised regression with 133 and 148. Panel A shows mean ROC-AUC and descriptive SD across five outer folds; panel B shows pooled AP against prevalence 0.169. Exact data are supplied in the figure-data companion.](figures/model_comparison.png)

**Figure 2. Performance of primary and supporting procedures on the same ESM1b discordance cohort.** Panel A shows mean outer-fold ROC-AUC with fold SD; the intervals are not confidence intervals. Panel B shows pooled AP, with positive-class prevalence marked by the dashed line. The 133 and 148 labels denote candidate counts; fold SD uses five outer folds. The 148-candidate subset search is the designated primary procedure.

The fixed binary ECD1 score, based on membership without fitting, achieved mean outer-fold ROC-AUC 0.851 and pooled AP 0.465. Its binary calls differed from the primary model in only two variants. Removing the domain family and repeating nested selection reduced mean ROC-AUC to 0.726. Other candidates, such as distance to ATP (see below), may partly encode location, so the remaining performance should not be read as non-regional information. These findings indicate a substantial regional component to the modelling behaviour without isolating a biological cause.

The supporting VESM analyses used the sequence-only comparator described by Dinh et al. [16] and were sensitive to candidate count. ECD1 was retained in four of five folds with 133 candidates. With 148 candidates, distance to ATP was retained in four folds and ECD1 in one (Supplementary Section S7). Distance to ATP may largely reflect location within the luminal domains; the selection results do not establish whether the same regional association persisted across the VESM cohorts.

### 3.3. Overall discrimination did not imply useful within-region ranking

The primary model's pooled ROC-AUC was 0.857 overall, distinct from its mean outer-fold value of 0.867. Within ECD1, pooled ROC-AUC was 0.607; outside ECD1, the observed ROC-AUC was 0.400, with only five positives at five positions (Table 3). These conditional summaries provide limited evidence for useful ranking within either region.

**Table 3. Primary out-of-fold predictions summarised by region.**

| Region | AM-only / total | Pooled ROC-AUC | AP / prevalence |
| --- | --- | --- | --- |
| All | 40 / 237 | 0.857 | 0.535 / 0.169 |
| ECD1 | 35 / 69 | 0.607 | 0.578 / 0.507 |
| Outside ECD1 | 5 / 168 | 0.400 | 0.029 / 0.030 |

The ECD1 indicator is constant within each region, giving within-region ROC-AUC 0.5 and AP equal to subgroup prevalence. Primary predictions were not relabelled under alternative thresholds or treated as held-out validation on newly eligible variants.

### 3.4. Sensitivity checks retained direction while changing magnitude

Both regional contrasts remained positive across all 44 scenarios and both weighting schemes (Supplementary Section S9). ECD1-minus-outside differences ranged from 0.153-0.638 with variant weighting and 0.137-0.536 with equal position weighting. N-terminal-minus-C-terminal differences ranged from 0.335-0.826 and 0.375-0.799, respectively. Scenario cohorts contained 131-1,269 discordant variants. These related stress tests support persistence of direction under the specified changes, not invariant magnitude or independent replication. The scenarios overlap substantially: at the original thresholds, each broader eligibility scope retained all 237 primary variants (Supplementary Section S9).

Removing one position at a time caused no direction reversal. Variant-weighted differences ranged from 0.439-0.493 for ECD1 minus outside and 0.750-0.832 for its halves. As a fold-composition sensitivity check, the ECD1-only logistic model was evaluated under all 31 block offsets, all of which were feasible: mean outer-fold ROC-AUC had median 0.848 and range 0.838-0.857, compared with 0.851 under exact-position grouping. Within a fold, a positive coefficient preserves the binary feature's ranking. This experiment therefore does not assess the richer ranking or feature-selection behaviour of the primary search under block grouping.

### 3.5. Structural coverage qualified the regional comparisons

AM-only variants in ECD1 had median ESM1b score -4.68 (interquartile range, IQR, -5.63 to -4.06), 2.82 units above its pathogenic-call cutoff, and median AlphaMissense score 0.74 (0.68-0.82) (Table S2). These distributions are conditioned on disagreement. The reference labels were used in cohort construction, were not independently verified and may overlap calibration data. These score distributions therefore do not establish that ESM1b under-calls pathogenic ECD1 variants.

Eleven of 35 AM-only ECD1 variants were unresolved in the unbound cryo-EM structure, compared with none of 34 ESM1b-only variants. All 11 occurred within residues 138-271, at positions 184, 205, 229, 230 and 241. In an independent ATP-free structure, electron density corresponding to residues 138-271 did not permit an atomic model [21]. These structural descriptions followed observation of the regional pattern. Restriction to resolved variants removed those 11 variants and five ESM1b-only variants outside ECD1. Variant-weighted differences remained positive but were smaller: 0.383 for ECD1 minus outside and 0.714 for the halves. Differential structural coverage and training-median imputation of missing descriptors may therefore influence fitted associations.

Contact counts among resolved ECD1 variants were sparse, and only two of the 190 positions contained substitutions spanning both directions. The score, substitution and contact summaries did not establish a general mechanistic explanation (Supplementary Section S8).

## 4. Discussion

Among ABCA4 variants selected for discordance, the relative frequency of AM-only calls differed markedly between ECD1 and the rest of the protein, and between the two ECD1 halves. Earlier exploration identified this pattern, which retained its direction across the specified threshold and eligibility changes while varying in magnitude. ECD1 also dominated the primary models. Together with the limited within-region ranking, these results support a regional description of discordance direction more strongly than a stable multifeature explanation.

The modelling comparisons place that finding in context. The larger candidate set increased ROC-AUC but reduced AP, and the subset search did not consistently outperform penalised regression without subset selection. A fixed binary ECD1 score reproduced nearly all threshold-based calls from the primary procedure. Broader feature availability can change the path taken by a finite search, so an ablation cannot be interpreted solely as the removed family's biological information content. More generally, variability in a selection criterion can lead to over-fitting during model selection [22]. The contribution is the characterisation of regional separation and its limits, rather than a new prediction algorithm.

Published work provides complementary perspectives on disagreement. Predictor–assay comparisons identify associations with protein features [7], and protein-level analyses examine agreement among predictors [8]. The present study instead addresses the direction of two-predictor disagreement within one gene. A preprint reports expression, trafficking or ATPase defects in uncertain-significance variants from the unresolved ECD1 region [23]. These assays assess protein function rather than the direction of predictor disagreement and therefore do not validate the present regional association.

### 4.1. Limitations and implications

The selected cohort, predominantly carrying pathogenic reference labels, cannot establish clinical accuracy or which predictor should be favoured. Only 28 positions carried positive variants relative to 148 candidates. Position-grouped nested validation prevented same-residue leakage but did not remove neighbouring-residue or shared-protein dependence, nor the effects of earlier exploratory ECD1 and feature choices. The regional intervals condition on those choices. The block-grouping experiment was a fold-composition sensitivity check of the ECD1-only logistic model, not a test of neighbouring-residue leakage in the primary search, and reproducing saved-fit reports did not constitute a complete from-scratch primary refit.

Structural coverage was imbalanced, while the available structures and contact summaries do not establish how either predictor generated its scores. No targeted disorder, alignment-depth or regional-constraint assessment was performed. Some descriptors, including DDMut stability predictions, are outputs of other predictors whose training data may overlap the study variants. Source precedence, clinical freeze and reassessment dates, feature-generation conventions and DDMut direction remain unresolved. Shared predictor-development or threshold-calibration data cannot be excluded. The VESM comparisons use different selected cohorts and are not independent replication.

Independent evaluation should retain the regional definitions and distinguish unseen substitutions at known positions from unseen positions. A temporal cohort requires source freeze dates and record-level overlap checks. If the pattern recurs independently, it could provide regional context for discordant predictions; its value for ABCA4 variant curation has not been established. The present results support neither a clinical decision rule nor a mechanistic explanation.

## 5. Conclusions

Within the selected discordant ABCA4 cohort, AM-only share was higher inside ECD1 than outside it and in its N-terminal half than in its C-terminal half. Both comparisons arose from exploration of these data. Regional information accounted for much of the observed model separation, while additional modelling did not demonstrate a consistent advantage. Independent evaluation and fuller provenance are required before extending these descriptive findings to clinical or mechanistic claims.

## Data and code availability

Analysis code, saved reports, model caches and provenance records are maintained in the currently private project repository at https://github.com/matthewalexanderk/ABCA4-discordance-analysis. A persistent public release and source-specific redistribution permissions remain to be arranged. The supplementary material documents the evidence locations and unresolved source information. Document and evidence hashes are recorded in the accompanying manifest.

## Supplementary material

The supplementary file contains Sections S1-S10 and Supplementary Tables S1-S5: candidate descriptors (S1); training-only preprocessing and the history-guided search (S2); validation, metrics and interpretation (S3); supporting modelling procedures (S4); descriptive ECD1 follow-up methods (S5); the exploratory robustness specification (S6); complete model comparisons and interpretation (S7); score distributions, substitutions and structural context (S8); complete robustness summaries (S9); reproduction, evidence files and unresolved provenance (S10); and the machine-learning summary following DOME recommendations (Table S5).

## References

[1] Cornelis SS, Bauwens M, Haer-Wigman L, et al. Compendium of clinical variant classification for 2,246 unique ABCA4 variants to clarify variant pathogenicity in Stargardt disease using a modified ACMG/AMP framework. Human Mutation. 2023;2023:6815504. doi:10.1155/2023/6815504.

[2] Xie T, Zhang Z, Fang Q, Du B, Gong X. Structural basis of substrate recognition and translocation by human ABCA4. Nature Communications. 2021;12:3853. doi:10.1038/s41467-021-24194-6.

[3] Pejaver V, Byrne AB, Feng BJ, et al. Calibration of computational tools for missense variant pathogenicity classification and ClinGen recommendations for PP3/BP4 criteria. American Journal of Human Genetics. 2022;109:2163-2177. doi:10.1016/j.ajhg.2022.10.013.

[4] Lindquist M, Darrah S, Stafie ST, Mustafi D. Benchmarking AlphaMissense against ClinVar for diagnostic interpretation of missense variants in inherited retinal diseases. Ophthalmology Science. 2026;6:100997. doi:10.1016/j.xops.2025.100997.

[5] Cheng J, Novati G, Pan J, et al. Accurate proteome-wide missense variant effect prediction with AlphaMissense. Science. 2023;381:eadg7492. doi:10.1126/science.adg7492.

[6] Brandes N, Goldman G, Wang CH, Ye CJ, Ntranos V. Genome-wide prediction of disease variant effects with a deep protein language model. Nature Genetics. 2023;55:1512-1522. doi:10.1038/s41588-023-01465-0.

[7] Livesey BJ, Marsh JA. Why variant effect predictors and multiplexed assays agree and disagree. Nature Communications. 2026;17:10295. doi:10.1038/s41467-026-77211-x.

[8] Jonsson NF, Marsh JA, Lindorff-Larsen K. Disagreement among variant effect predictors guides experimental prioritization of target proteins. bioRxiv [preprint]. 2026. doi:10.64898/2026.03.18.712765.

[9] Fawzy M, Marsh JA. Assessing variant effect predictors and disease mechanisms in intrinsically disordered proteins. PLOS Computational Biology. 2025;21:e1013400. doi:10.1371/journal.pcbi.1013400.

[10] Davis ZR, Polson SW, Biswas SB, Biswas-Fiss EE. Beyond genome-wide predictors: a domain-specific model for ABCA4 variant interpretation. Research Square [preprint]. 2026. doi:10.21203/rs.3.rs-10413744/v1.

[11] Bergquist T, Stenton SL, Nadeau EAW, et al. Calibration of additional computational tools expands ClinGen recommendation options for variant classification with PP3/BP4 criteria. Genetics in Medicine. 2025;27:101402. doi:10.1016/j.gim.2025.101402.

[12] Kovacs AS, Portelli S, Silk M, Rodrigues CHM, Ascher DB. MTR3D-AF2: expanding the coverage of spatially derived missense tolerance scores across the human proteome using AlphaFold2. Protein Science. 2024;33:e5112. doi:10.1002/pro.5112.

[13] Varma S, Simon R. Bias in error estimation when using cross-validation for model selection. BMC Bioinformatics. 2006;7:91. doi:10.1186/1471-2105-7-91.

[14] Brett-Kennedy. HistoryBasedFeatureSelection. Source code reviewed in the source analysis at commit c4cc869e0995135facfb63f73b0a5eb12b7527a5. https://github.com/Brett-Kennedy/HistoryBasedFeatureSelection.

[15] Saito T, Rehmsmeier M. The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. PLOS ONE. 2015;10:e0118432. doi:10.1371/journal.pone.0118432.

[16] Dinh T, Jang SK, Zaitlen N, Ntranos V. Compressing the collective knowledge of ESM into a single protein language model. Nature Methods. 2026;23:772-784. doi:10.1038/s41592-026-03050-9.

[17] Lundberg SM, Lee SI. A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems. 2017;30. https://proceedings.neurips.cc/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html.

[18] Chen H, Janizek JD, Lundberg S, Lee SI. True to the model or true to the data? arXiv [preprint]. 2020;arXiv:2006.16234v1. https://arxiv.org/abs/2006.16234v1.

[19] Walsh I, Fishman D, Garcia-Gasulla D, et al. DOME: recommendations for supervised machine learning validation in biology. Nature Methods. 2021;18:1122-1127. doi:10.1038/s41592-021-01205-4.

[20] Kyte J, Doolittle RF. A simple method for displaying the hydropathic character of a protein. Journal of Molecular Biology. 1982;157:105-132. doi:10.1016/0022-2836(82)90515-0.

[21] Liu F, Lee J, Chen J. Molecular structures of the eukaryotic retinal importer ABCA4. eLife. 2021;10:e63524. doi:10.7554/eLife.63524.

[22] Cawley GC, Talbot NLC. On over-fitting in model selection and subsequent selection bias in performance evaluation. Journal of Machine Learning Research. 2010;11:2079-2107. https://www.jmlr.org/papers/v11/cawley10a.html.

[23] Matarage Don NNJ, Biswas SB, Biswas-Fiss EE. Pathogenic impact of ABCA4 missense variants in the structurally uncharacterized ECD1 region: implications for Stargardt disease. bioRxiv [preprint]. 2026. doi:10.64898/2026.06.25.734683.
