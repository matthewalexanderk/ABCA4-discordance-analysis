# Regional patterns of discordance between AlphaMissense and ESM1b predictions for ABCA4 missense variants

Supervisor review draft | 17 October 2026 | Exploratory computational study

## Abstract

**Background:** Missense-effect predictors can disagree on the same variant. We examined whether the direction of disagreement between AlphaMissense and ESM1b follows regional and other variant properties within ABCA4.

**Methods:** The primary cohort comprised 237 reference-labelled, non-gnomAD discordant variants at 190 residue positions: 40 AlphaMissense-only and 197 ESM1b-only. The designated primary procedure jointly selected descriptor subsets and logistic-regression settings from 148 candidates using nested cross-validation grouped by residue. Supporting analyses included a 133-candidate baseline, penalised regression without subset search and a sequence-only comparator (VESM). The regional pattern was examined using a descriptive follow-up of the first exocytoplasmic domain (ECD1), 44 threshold and cohort scenarios, position-cluster uncertainty, position influence, structural coverage and 31 block offsets for the cross-validated ECD1-only logistic model. Earlier exploration of these data identified ECD1, informed its inclusion as a candidate feature and first described the contrast between its two halves.

**Results:** ECD1 contained 35 AlphaMissense-only and 34 ESM1b-only variants, compared with five and 163 outside ECD1. Its N-terminal half contained 32 and five, compared with three and 29 in the C-terminal half. The ECD1-minus-outside AlphaMissense-only share difference was 0.477 (conditional position-cluster percentile interval 0.311-0.627, which omits uncertainty from choosing the region in these data). Both regional contrasts retained their direction across all 44 scenarios and both weighting schemes, although magnitude varied. The primary procedure achieved mean outer-fold ROC-AUC 0.867 and pooled average precision 0.535 (prevalence 0.169); ECD1 was retained in all five outer models. The 133-candidate penalised analysis achieved 0.886 and 0.672. Saved primary pooled ROC-AUC was 0.607 within ECD1 and 0.400 outside, where only five positives were available.

**Conclusions:** Discordance direction was associated with ECD1 location, particularly its N-terminal half. The history-guided subset search did not demonstrate a consistent advantage over penalised regression without subset search. The findings describe an exploratory regional pattern of disagreement and require independent evaluation; they do not identify which predictor is correct or establish its mechanism.

**Keywords:** ABCA4; AlphaMissense; ESM1b; missense variants; prediction discordance; protein domains

## 1. Introduction

ABCA4-associated retinal disease presents a difficult setting for missense-variant interpretation, with extensive clinical variation and a transporter containing large luminal and nucleotide-binding domains (Cornelis et al., 2023; Xie et al., 2021). Computational evidence can assist interpretation, but its clinical strength depends on calibration and the context in which it is used (Pejaver et al., 2022). In a ClinVar benchmark restricted to variants present in gnomAD across inherited-retinal-disease genes, AlphaMissense reached 100% specificity among the evaluated ABCA4 variants but performed less well for hypomorphic variants, particularly in ABCA4-associated Stargardt disease (Lindquist et al., 2026).

AlphaMissense combines sequence and structural context, whereas ESM1b scores substitutions using a protein language model (Cheng et al., 2023; Brandes et al., 2023). These different approaches motivate examining systematic disagreement. Related work has shown that disagreement between predictors and multiplexed assays is structured by protein features such as burial, hydrophobicity and disorder (Livesey and Marsh, 2026), and that agreement among predictors varies between proteins with structural and gene-level features (Jonsson et al., 2026, preprint). However, disagreement alone cannot reveal which predictor is correct or attribute a difference to a particular input or learned representation.

We asked a descriptive question: among ABCA4 variants for which exactly one predictor makes a pathogenic call, which variant and protein-context properties associate with the direction of that call? We used position-grouped modelling to characterise the separation and supporting analyses to assess its dependence on model complexity, regional definitions and cohort construction. The outcome was the direction of predictor disagreement, not agreement with a clinical reference standard.

## 2. Materials and methods

### 2.1. Exploratory design, data and outcome

The study used an existing supervisor-curated table of 3,915 ABCA4 missense variants. Earlier exploration identified ECD1 and informed later feature choices; the study was not prospectively registered. The 148-candidate subset-search procedure remains the designated primary analysis. Supporting results were not used to select a replacement primary model. Nested validation controls fitting and computational selection within a run but cannot remove optimism from earlier study-design decisions.

Variant keys were joined one-to-one to AlphaMissense and ESM1b scores for canonical ABCA4 P78363. Duplicate keys, non-finite scores and inconsistent residue positions caused execution to stop. COSMIC-source and uncertain-significance records were excluded, leaving 2,648 labelled variants, of which 740 were discordant. Excluding gnomAD-source records yielded the primary 237 variants at 190 positions. Source-assignment precedence, complete clinical-label provenance and original clinical freeze dates were not established from the supplied records.

Calls used AlphaMissense ≥0.564 and ESM1b ≤-7.5. The former is the released likely-pathogenic cutoff set at 90% precision for pathogenic ClinVar variants (Cheng et al., 2023); the latter was reported by the ESM1b developers for separating pathogenic and benign variants in ClinVar and HGMD/gnomAD comparisons (Brandes et al., 2023). Both cutoffs were set or reported against ClinVar, and 164 of the 237 primary variants come from ClinVar (63 LOVD, 10 Cornelis). Whether these exact records entered either developer's threshold work was not established, so overlap cannot be excluded. These study definitions are not a new clinical calibration. In Bergquist et al.'s (2025) genome-wide calibration, scores at the developer cutoffs (AlphaMissense 0.564 and ESM1b -7.5) fall within indeterminate intervals and do not meet supporting-level evidence for pathogenicity. AlphaMissense scores in its ambiguous band counted as not called pathogenic, rather than necessarily benign.

Exactly one pathogenic call defined eligibility. AlphaMissense-only (AM-only) was the positive outcome (40 variants) and ESM1b-only the negative outcome (197). Reference labels restricted eligibility but did not define the outcome. Of the 237 variants, 228 had pathogenic reference labels, including all 40 positives, so this is not a representative clinical diagnostic population.

### 2.2. Modelling and evaluation

The primary set comprised 148 descriptors in eight families, extending a 133-candidate baseline with five additional domain indicators, a 14-angstrom MTR3D-AF2 score and nine experimental-structure descriptors. The first exocytoplasmic domain (ECD1) membership indicator represented inclusive residues 43-646, checked against the saved UniProt annotation. Added structural descriptors came from cryo-EM entries 7E7I, 7E7O and 7E7Q (Xie et al., 2021); MTR3D-AF2 followed the saved population-constraint annotation (Kovacs et al., 2024). Predictor scores/calls, reference labels, source, identifiers, raw position and outcome-derived quantities were excluded from the candidates.

Five stratified outer folds grouped substitutions by residue position. Within each outer training set, inner position-grouped validation selected the subset and logistic-regression settings. Training-only median imputation, column filtering, standardisation and within-subset redundancy filtering were applied without using outer-test observations. A history-guided proposal search, independently implemented after Kennedy's HistoryBasedFeatureSelection (Kennedy, source code), evaluated subsets of one, two, three, five or eight candidates, with L1, L2, elastic-net or unpenalised logistic regression. Balanced class weights and seed 42 were used. Algorithm summaries, budgets, convergence rules and tie handling are provided in Supplementary Sections S1-S3; the frozen configuration is recorded in results_extended/RUN_MANIFEST.json and ABCA4_discordance_analysis_extended.ipynb.

The area under the receiver operating characteristic curve (ROC-AUC) was summarised as the mean and sample SD across outer folds. Average precision (AP) and threshold-based measures used pooled held-out predictions; AP was interpreted beside positive-class prevalence (Saito and Rehmsmeier, 2015). Model scores, fitted with balanced class weights, are not calibrated probabilities of disagreement direction or clinical risk. Supporting analyses evaluated penalised regression without subset search, feature-family ablation, selection stability, held-out SHapley Additive exPlanations (SHAP; Lundberg and Lee, 2017) and the sequence-only protein language model VESM-3B as an alternative comparator (Dinh et al., 2026). SHAP values describe the fitted model’s behaviour and do not establish biological mechanisms. Their full methods and results are retained in the supplement.

To support the reproducibility of the machine learning method of this study, the machine learning summary table (Supplementary Table S5) is included in the supporting information as per DOME recommendations (Walsh et al., 2021).

### 2.3. Regional descriptions and sensitivity analyses

Descriptive analyses counted directions inside/outside ECD1 and within two equal 302-residue intervals, residues 43-344 and 345-646, examined during the earlier exploratory follow-up. Six intervals described the within-domain distribution. Predictor-score, substitution and structural-contact summaries used the same selected discordant cohort; their denominators are not all possible ABCA4 substitutions. Substitution summaries included Kyte-Doolittle hydropathy (Kyte and Doolittle, 1982; Supplementary Section S5).

A dated exploratory specification was committed before the new robustness calculations, after earlier findings had been seen. It defined 44 scenarios: nine threshold pairs in each of four gnomAD/VUS eligibility scopes, plus four ambiguous-band exclusions and four checks with a stricter ESM1b pathogenic-call cutoff (-10). COSMIC-source records were excluded throughout. Every scenario was retained. Exact thresholds, scopes and implementation are in Supplementary Section S6; Table S3 summarises cohort composition at the original thresholds.

Regional effects were differences in AM-only share among discordant variants, reported with variant weighting and equal weighting of represented positions. Mixed-direction positions retained fractional outcomes. Conditional percentile intervals used 2,000 position-cluster bootstrap draws, independently resampling within each contrast region while retaining all substitutions and sampling multiplicity. Sparse-position gates and seed were specified in advance of this revision. The intervals omit uncertainty from prior region and study-design selection; no p-values were calculated.

Additional checks removed each original position in turn without refitting, summarised saved primary predictions within regions, and restricted descriptions to structurally resolved variants. The cross-validated ECD1-only logistic model underwent five-fold exact-position grouping and all 31 offsets of 31-residue block grouping. This block experiment did not rerun the primary subset-search procedure. Full settings and supporting results are in Supplementary Sections S6 and S9; reproduction and evidence-file locations are in Supplementary Section S10.

## 3. Results

### 3.1. Discordance direction was associated with ECD1 location

The primary cohort contained 40 AM-only and 197 ESM1b-only variants, with prevalence 0.169. ECD1 contained 69 variants, nearly evenly divided between directions; outside ECD1, only five of 168 were AM-only (Table 1). The AM-only share difference was 0.477 (conditional position-cluster interval 0.311-0.627), or 0.400 (0.268-0.547) with equal position weighting. Because ECD1 was identified while exploring these data, these contrasts are descriptive and post hoc.

**Table 1. Discordance direction by region in the primary cohort.**

| Region | AM-only | ESM1b-only | Total |
| --- | --- | --- | --- |
| ECD1, residues 43-646 | 35 | 34 | 69 |
| Outside ECD1 | 5 | 163 | 168 |
| ECD1 N-terminal half, 43-344 | 32 | 5 | 37 |
| ECD1 C-terminal half, 345-646 | 3 | 29 | 32 |

The last two rows subdivide the first row. Counts refer to selected discordant variants, not discordance rates among all variants.

Within ECD1, the N-terminal-minus-C-terminal share difference was 0.771 (0.570-0.922), or 0.746 (0.561-0.903) with equal position weighting. In the six successive intervals, AM-only counts were 10/12, 14/16, 8/9, 1/8, 0/10 and 2/14 (Figure 1). This localised the observed concentration to the N-terminal portion of ECD1.

![Discordance directions along ECD1](figure1_ecd1.png)

**Figure 1. Distribution of discordance directions along ECD1.** Stacked counts show AM-only and ESM1b-only variants in the six descriptive intervals. The first three intervals contain 32 AM-only and five ESM1b-only variants; the last three contain three and 29. The denominator is the selected discordant cohort.

### 3.2. The subset search did not give a consistent advantage

The primary procedure achieved mean outer-fold ROC-AUC 0.867 (SD 0.083) and pooled AP 0.535 (Table 2). ECD1 membership had a positive coefficient in all five outer models and the largest mean absolute held-out SHAP value. Other selections were less stable: 17 distinct features were retained in at least one fold, with mean pairwise Jaccard overlap 0.20. MTR3D-AF2 and the supplied MTR score were retained in no outer model of the primary 148-candidate search; this does not establish absence of a regional association for those annotations.

**Table 2. Primary and supporting procedures on the same ESM1b discordance cohort.**

| Procedure | Candidates | Mean outer-fold ROC-AUC (SD) | Pooled AP |
| --- | --- | --- | --- |
| Subset search, baseline | 133 | 0.833 (0.090) | 0.559 |
| Subset search, designated primary | 148 | 0.867 (0.083) | 0.535 |
| Penalised regression | 133 | 0.886 (0.083) | 0.672 |
| Penalised regression | 148 | 0.852 (0.089) | 0.598 |

All rows use 237 variants, 40 positives and the same outer splits. SD describes fold variation, not a confidence interval. Candidate count and modelling procedure both differ between the primary row and the strongest supporting penalised result.

At 148 candidates, penalised regression had lower ROC-AUC but higher AP than the primary search. Its 133-candidate version had higher values on both measures. Thus the subset search did not demonstrate a consistent advantage (Table S1; Figure S1), and feature extension did not consistently improve discrimination. These comparisons retain the original primary designation rather than selecting a procedure from outer-held-out results.

The fixed binary ECD1 score (membership alone, without fitting) achieved mean outer-fold ROC-AUC 0.851 and pooled AP 0.465; its binary calls differed from the primary model in only two variants. Removing the domain family and repeating the nested search reduced mean ROC-AUC to 0.726. These results support regional separation as a major component of the observed modelling behaviour, without isolating a biological cause. Supporting comparator and ablation details are in the supplement.

With VESM as the comparator (Dinh et al., 2026), ECD1 membership was retained in four of five folds with 133 candidates; with 148 candidates, distance to ATP, which may largely reflect position within the luminal domains, was retained in four folds and ECD1 membership in one (Supplementary Section S7).

### 3.3. Global discrimination concealed limited within-region ranking

The primary model's pooled ROC-AUC was 0.857 overall, distinct from its mean outer-fold ROC-AUC of 0.867. Within ECD1 it was 0.607; outside ECD1 it was 0.400, based on only five positives at five positions (Table 3). These conditional summaries provide limited evidence for useful ranking within a region.

**Table 3. Saved primary out-of-fold predictions by region.**

| Region | AM-only / total | Pooled ROC-AUC | AP / prevalence |
| --- | --- | --- | --- |
| All | 40 / 237 | 0.857 | 0.535 / 0.169 |
| ECD1 | 35 / 69 | 0.607 | 0.578 / 0.507 |
| Outside ECD1 | 5 / 168 | 0.400 | 0.029 / 0.030 |

The ECD1 indicator is constant within either region, giving within-region ROC-AUC 0.5 and AP equal to subgroup prevalence. No primary predictions were relabelled for alternative thresholds or treated as held out on newly eligible variants.

### 3.4. Regional direction persisted, while effect magnitude varied

Both regional contrasts remained positive across all 44 scenarios under both weighting schemes (Supplementary Section S9). Variant-weighted ECD1-minus-outside differences ranged 0.153-0.638 and position-equal differences 0.137-0.536. N-terminal-minus-C-terminal differences ranged 0.335-0.826 and 0.375-0.799, respectively. Cohorts ranged from 131 to 1,269 discordant variants. These related stress tests support persistence of direction under the specified changes, not invariant magnitude or independent replication.

Dropping one position at a time caused no regional direction reversals. Variant-weighted differences ranged 0.439-0.493 for ECD1 minus outside and 0.750-0.832 for the two ECD1 halves. All 31 block offsets were feasible for the cross-validated ECD1-only logistic model: mean outer-fold ROC-AUC across offsets had median 0.848 and range 0.838-0.857, compared with 0.851 under exact-position grouping. These findings do not establish block-grouped performance of the primary search. Within each fold, a positive coefficient preserves the binary feature's ranking; this experiment therefore does not assess the richer ranking or feature-selection behaviour of the primary procedure.

### 3.5. Score distributions and structural coverage

In ECD1, AM-only variants had a median ESM1b score of -4.68 (IQR -5.63 to -4.06), 2.82 units above the pathogenic-call cutoff, and a median AlphaMissense score of 0.74 (0.68-0.82) (Table S2); these distributions are constrained by cohort selection. Because the reference labels are assumed rather than verified, may overlap the tools' calibration data, and the cohort was selected on disagreement, this does not show that ESM1b under-calls pathogenic ECD1 variants.

Eleven of 35 AM-only ECD1 variants were unresolved in the unbound cryo-EM structure, versus none of 34 ESM1b-only ECD1 variants. All 11 lay within residues 138-271, an ECD1 segment that was also left unmodelled in an independent ATP-free cryo-EM structure (Liu et al., 2021); this segment contained 20 of the 69 ECD1 cohort variants, 18 of them AM-only. This comparison was made after the regional pattern had been observed. The resolved-only analysis removed those 11 variants and five ESM1b-only variants outside ECD1. Variant-weighted differences remained positive but were smaller: 0.383 for ECD1 minus outside and 0.714 for the ECD1 halves. Unequal resolution therefore affected cohort composition and effect magnitude. Missing experimental-structure descriptors were replaced by training medians; differential structural coverage and this imputation may therefore influence fitted associations.

Contact counts among resolved ECD1 variants were sparse, and only two of the 190 positions contained substitutions spanning both discordance directions. The descriptive score, substitution and contact summaries did not establish a general mechanistic explanation; their complete results are retained in Supplementary Section S8.

## 4. Discussion

The clearest finding is a regional association, identified while exploring these data, between ABCA4 predictor-discordance direction and ECD1, concentrated in its N-terminal half. That direction persisted across specified threshold and eligibility changes, alternative position weighting, position deletion and resolved-only descriptions. ECD1 also dominated the primary models, while a simple regional score reproduced nearly all their threshold-based calls. Together, these observations support a regional description of discordance direction within the selected discordant cohort more strongly than a stable multifeature explanation.

The modelling comparisons qualify the contribution of the search framework. Its 148-candidate version increased ROC-AUC relative to the 133-candidate baseline but reduced AP. At matched candidate count, penalised regression traded lower ROC-AUC for higher AP; the 133-candidate penalised procedure performed better on both measures. Broader feature availability can also change the route taken by a finite search. Accordingly, neither feature extension nor history-guided subset selection demonstrated a consistent predictive benefit, and an ablation cannot be interpreted solely as the removed family's biological information content.

The limited within-region ranking further narrows practical interpretation. Overall discrimination largely accompanied regional separation, while only five positive variants were available outside ECD1. The task predicts the direction of thresholded disagreement, not pathogenicity, and the supplied cohort was predominantly labelled pathogenic. These results do not establish a clinical decision rule, calibrated probabilities or evidence for favouring one predictor in a particular region.

Several limitations remain. Only 28 positions carried positive variants, relative to 148 candidates. Grouped nested validation prevented substitutions at the same residue from crossing a fold boundary but did not remove neighbouring-residue or shared-protein dependence. Earlier exploration informed ECD1 inclusion and feature choices. The position-cluster intervals condition on those choices, and the 44 scenarios are not independent replications. The block experiment tested the cross-validated ECD1-only logistic model, not the primary search. Reproducing the saved-fit reports did not constitute a complete from-scratch refit.

Structural resolution was imbalanced across directions, and restriction to resolved variants changed the effect size. The available structures and contact summaries do not show how either predictor produces its scores. No new disorder, MSA-depth or regional-constraint experiment is claimed here. Source precedence, clinical freeze/reassessment dates and some original feature-generation conventions, including DDMut direction, remain unresolved. Some candidate descriptors, including DDMut stability predictions, are outputs of other predictors whose training data may overlap the variants studied here. Shared data used for threshold calibration or predictor development cannot be excluded. VESM comparisons involve different selected cohorts and are not independent replication.

Independent evaluation should retain the present regional definitions and distinguish unseen substitutions at known positions from unseen positions. A defensible temporal cohort first requires the original source freeze date and record-level overlap checks. If the pattern recurs in such a cohort, it could provide regional context when the two predictors disagree; its value for ABCA4 variant curation has not been established. Functional evidence could subsequently examine whether the regional disagreements correspond to ABCA4 effects. A preprint reports expression, trafficking or ATPase defects for several uncertain-significance variants in the structurally unresolved part of ECD1 (Matarage Don et al., 2026, preprint); the substitutions explicitly named in its abstract are labelled of uncertain significance in the supplied table and are not in the present cohort. Until then, the contribution is an exploratory, gene-specific characterisation of disagreement in which the more elaborate subset search did not demonstrate a consistent advantage on these data.

## 5. Conclusions

Among the analysed discordant ABCA4 variants, the AlphaMissense-only share was higher inside ECD1 than outside it and higher in its N-terminal half (residues 43-344) than in its C-terminal half (345-646); both comparisons arose from exploratory examination of these data. Regional direction persisted across the specified sensitivity analyses, with variable magnitude and limited within-region ranking. The original primary subset search is retained, but did not demonstrate a consistent advantage over penalised regression without subset search. Independent validation and fuller provenance are needed before extending this descriptive finding into clinical or mechanistic claims.

## Data and code availability

Notebooks, saved reports, model caches and execution/provenance records are maintained at https://github.com/matthewalexanderk/ABCA4-discordance-analysis. This supervisor draft uses the analysis source at commit 65bab8b and introduces no new analyses; the current document revision is recorded in document_manifest.json. The repository was private when the draft was prepared. Access, a persistent release and source-specific redistribution permissions must be arranged before publication. Detailed methods and supporting results accompany this draft as a separate supplement.

## References

Bergquist T, Stenton SL, Nadeau EAW, et al. Calibration of additional computational tools expands ClinGen recommendation options for variant classification with PP3/BP4 criteria. Genetics in Medicine. 2025;27:101402. doi:10.1016/j.gim.2025.101402.

Brandes N, Goldman G, Wang CH, Ye CJ, Ntranos V. Genome-wide prediction of disease variant effects with a deep protein language model. Nature Genetics. 2023;55:1512-1522. doi:10.1038/s41588-023-01465-0.

Cheng J, Novati G, Pan J, et al. Accurate proteome-wide missense variant effect prediction with AlphaMissense. Science. 2023;381:eadg7492. doi:10.1126/science.adg7492.

Cornelis SS, Bauwens M, Haer-Wigman L, et al. Compendium of clinical variant classification for 2,246 unique ABCA4 variants to clarify variant pathogenicity in Stargardt disease using a modified ACMG/AMP framework. Human Mutation. 2023;2023:6815504. doi:10.1155/2023/6815504.

Dinh T, Jang SK, Zaitlen N, Ntranos V. Compressing the collective knowledge of ESM into a single protein language model. Nature Methods. 2026;23:772-784. doi:10.1038/s41592-026-03050-9.

Jonsson NF, Marsh JA, Lindorff-Larsen K. Disagreement among variant effect predictors guides experimental prioritization of target proteins. bioRxiv [preprint]. 2026. doi:10.64898/2026.03.18.712765.

Kennedy WB. HistoryBasedFeatureSelection. Source code reviewed in the source analysis at commit c4cc869e0995135facfb63f73b0a5eb12b7527a5. https://github.com/Brett-Kennedy/HistoryBasedFeatureSelection.

Kovacs AS, Portelli S, Silk M, Rodrigues CHM, Ascher DB. MTR3D-AF2: expanding the coverage of spatially derived missense tolerance scores across the human proteome using AlphaFold2. Protein Science. 2024;33:e5112. doi:10.1002/pro.5112.

Kyte J, Doolittle RF. A simple method for displaying the hydropathic character of a protein. Journal of Molecular Biology. 1982;157:105-132. doi:10.1016/0022-2836(82)90515-0.

Lindquist M, Darrah S, Stafie ST, Mustafi D. Benchmarking AlphaMissense against ClinVar for diagnostic interpretation of missense variants in inherited retinal diseases. Ophthalmology Science. 2026;6:100997. doi:10.1016/j.xops.2025.100997.

Liu F, Lee J, Chen J. Molecular structures of the eukaryotic retinal importer ABCA4. eLife. 2021;10:e63524. doi:10.7554/eLife.63524.

Livesey BJ, Marsh JA. Why variant effect predictors and multiplexed assays agree and disagree. Nature Communications. 2026;17:10295. doi:10.1038/s41467-026-77211-x.

Lundberg SM, Lee SI. A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems. 2017;30. https://proceedings.neurips.cc/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html.

Matarage Don NNJ, Biswas SB, Biswas-Fiss EE. Pathogenic impact of ABCA4 missense variants in the structurally uncharacterized ECD1 region: implications for Stargardt disease. bioRxiv [preprint]. 2026. doi:10.64898/2026.06.25.734683.

Pejaver V, Byrne AB, Feng BJ, et al. Calibration of computational tools for missense variant pathogenicity classification and ClinGen recommendations for PP3/BP4 criteria. American Journal of Human Genetics. 2022;109:2163-2177. doi:10.1016/j.ajhg.2022.10.013.

Saito T, Rehmsmeier M. The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. PLOS ONE. 2015;10:e0118432. doi:10.1371/journal.pone.0118432.

Walsh I, Fishman D, Garcia-Gasulla D, et al. DOME: recommendations for supervised machine learning validation in biology. Nature Methods. 2021;18:1122-1127. doi:10.1038/s41592-021-01205-4.

Xie T, Zhang Z, Fang Q, Du B, Gong X. Structural basis of substrate recognition and translocation by human ABCA4. Nature Communications. 2021;12:3853. doi:10.1038/s41467-021-24194-6.
