# ABCA4 presentation speaker notes

## Slide 1

My project asks whether biophysical features can predict which of two tools makes the pathogenic call when AlphaMissense and ESM1b disagree about an ABCA4 missense variant. The outcome is disagreement direction. It does not tell us which tool is correct or whether the variant causes disease.

## Slide 2

I will briefly introduce ABCA4, the variant-interpretation problem and the two predictors before describing the analysis.

## Slide 3

ABCA4 is a 2,273-residue transporter in photoreceptor outer-segment discs. It helps move N-retinylidene-phosphatidylethanolamine across the membrane. Loss of function contributes to lipofuscin accumulation in the retinal pigment epithelium, and variants in both gene copies can cause Stargardt disease. The map shows the two large exocytoplasmic domains, ECD1 and ECD2, and two nucleotide-binding domains. Exocytoplasmic here means facing the disc lumen. This structure provides context for the biophysical descriptors and domain membership used later. Source: UniProt P78363.

## Slide 4

A variant of uncertain significance is one for which the available evidence cannot support a pathogenic or benign classification. A VUS should not itself guide clinical decisions. Predictors supply computational evidence where other evidence is scarce, but their outputs can differ. In this dataset, 229 of 812 ClinVar VUS receive exactly one pathogenic call. Those VUS illustrate the motivation; they are not included in model training, evaluation or any claim of clinical resolution. The LOVD number on this slide is a published snapshot, not a current database count. Sources: Cornelis et al. 2023; Richards et al. 2015; Pejaver et al. 2022.

## Slide 5

This table describes the non-COSMIC records, including VUS. The percentage in each label column is a share of that label’s total across sources: it is not a percentage within the source row. The rows sum to 3,460 variants. Removing 812 VUS leaves 2,648 reference-labelled variants. Most benign labels come from gnomAD. Their original benign-selection criteria and cross-database precedence are not documented in the supplied data, so I cannot equate population presence with established benignity. Each supplied variant is assigned to one source.

## Slide 6

ESM1b is a protein language model that scores substitutions from sequence context; more negative scores indicate less plausible substitutions. The published pathogenic cutoff is minus 7.5. AlphaMissense uses sequence and structural context and was trained using population information. Its score ranges from zero to one, with a pathogenic cutoff of 0.564. Its ambiguous range is 0.34 to below 0.564. Here that range is included in not called pathogenic, which is not the same as benign. AlphaMissense does not directly take this regression’s biophysical descriptors as inputs. Sources: Brandes et al. 2023; Cheng et al. 2023.

## Slide 7

These tools are widely used and perform strongly in published comparisons. They also provide scores and released cutoffs that can be applied consistently to ABCA4. Their approaches differ: ESM1b uses sequence context, while AlphaMissense also draws on structural context and population-derived training labels. That motivates looking for patterns in their disagreement. It does not establish that our features reveal what the tools internally read. Reported retinal-disease performance depends on the benchmark labels and exclusion of ambiguous AM predictions, so it should be interpreted in that context. Sources: Tabet et al. 2024; Lindquist et al. 2025; Bergquist et al. 2025.

## Slide 8

Among 2,648 labelled variants, the tools disagree on 740, about 28 percent. Most discordance is ESM1b-only: 658 variants, compared with 82 AlphaMissense-only. This is a description of the released calls at fixed cutoffs. Neither agreement nor disagreement establishes clinical correctness.

## Slide 9

The question is whether biophysical features can predict the direction of this disagreement. Characterising such patterns makes the consequences of predictor choice clearer. Our positive class is AlphaMissense-only, and our negative class is ESM1b-only. A useful model would identify reproducible associations with those calls. It would not resolve VUS, predict clinical pathogenicity or decide which tool should be trusted. All following model metrics refer to this direction outcome.

## Slide 10

The methodology has three parts: cohort and outcome, feature selection, and model validation.

## Slide 11

We start with 3,915 annotated ABCA4 variants, remove 455 COSMIC variants and 812 VUS, and retain 2,648 labelled variants. At the published score cutoffs, 740 are discordant. Removing 503 gnomAD discordant variants gives the primary cohort: 237 variants at 190 residue positions. There are 40 AlphaMissense-only variants across 28 positions and 197 ESM1b-only variants. The gnomAD exclusion limits one possible population-data route related to AlphaMissense training. The database labels do not define the regression outcome and are excluded from its predictors.

## Slide 12

The eligible pool has 133 features, including ECD1 membership. Identifiers, clinical labels, sources, raw positions and AM or ESM scores and calls are excluded. A bounded HBFS-style search offers subsets of one, two, three, five or eight inputs. It evaluates every feature alone, then uses a random forest trained on the search history to prioritise further masks. This forest is only a search device. Within each training split, we fit median filling, remove unusable columns, and use mutual information to prioritise correlated features inside the proposed subset. Pearson filtering requires absolute correlation below 0.90; VIF pruning removes one highest-VIF predictor at a time above 10. Scaling and LR then fit on training rows. A low-MI feature remains eligible for a joint subset. Source: Kennedy, HistoryBasedFeatureSelection, reviewed commit c4cc869e0995135facfb63f73b0a5eb12b7527a5.

## Slide 13

LR describes a linear relationship with the log-odds of AM-only direction. L1 may set coefficients to zero, L2 shrinks them, elastic net combines both, and unpenalised LR applies neither penalty. The candidate strengths and elastic-net mixing are fixed. All options use balanced class weights. Five outer folds keep each residue position together. Within each outer training set, grouped inner CV chooses the subset and LR configuration using ROC-AUC, with three folds if five cannot provide the specified class coverage. We then refit on that outer training set and predict its untouched positions. The joint procedure is primary; penalty-restricted rows are descriptive comparisons, not an outer-test winner selection. A separate final fit uses all 237 variants. Conditional bootstrap ranges do not repeat fitting or selection.

## Slide 14

I will first describe the tools against the reference labels, then the disagreement-direction model and its interpretation.

## Slide 15

At their published cutoffs, AlphaMissense has 307 false negatives and ESM1b has 159 against the reference labels. ESM1b has more false positives: 756 versus 328. Here positive means a pathogenic reference label, unlike the model’s AM-only outcome. These counts depend on the source labels, most benign examples being from gnomAD.

## Slide 16

At these fixed cutoffs, ESM1b is more sensitive, while AlphaMissense has higher specificity and precision against the supplied reference labels. These are cohort-dependent measurements. The benign-label composition and AlphaMissense population-data training limit their interpretation; they do not establish clinical superiority. Raw-score curves next examine discrimination across thresholds, without fitting score mappings.

## Slide 17

ROC and precision–recall curves need rankings, not calibrated probabilities. I use raw AlphaMissense and negative raw ESM1b, so higher scores favour the pathogenic reference label. AlphaMissense has ROC-AUC 0.799 and AP 0.622; ESM1b has 0.764 and 0.576. The PR prevalence reference is 0.319. No mapping or recalibration is fitted. These results describe this reference-labelled cohort, rather than independent clinical performance, calibration or which tool is correct.

## Slide 18

The primary result is the joint procedure that selects a subset and LR configuration inside each training set. Mean outer ROC-AUC is 0.833, with fold SD 0.090. Pooled AP is 0.559, compared with AM-only prevalence 0.169. At 0.5, it correctly calls 35 of the 40 AM-only variants and 164 of 197 ESM1b-only variants. Precision is 51.5%, reflecting the imbalance. The penalty-restricted rows use the same trial histories. Their outer values do not choose the winner; L1’s slightly higher mean does not establish superiority. The fold SD is not a confidence interval, and pooled predictions are from different fold models.

## Slide 19

The table separates the proposed subset, inputs surviving filtering and active nonzero coefficients. For example, L1 retains eight inputs in folds two and three but only two and three coefficients are active. Twenty different inputs are retained across outer fits and mean Jaccard overlap is 0.21. ECD1 is retained and active in all five. DDMut is retained and active in one fold, with a negative coefficient; that is a conditional association, not proof of its independent importance. Its MI rank does not prevent joint consideration. The final full-cohort fit separately chooses elastic net with five retained inputs and four active coefficients. It supplies no independent performance estimate.

## Slide 20

Each dot represents a variant that was held out from the fold model being explained. Moving right increases AM-only log-odds; moving left favours ESM1b-only. Red means a higher original feature value and blue a lower value. Missing inputs use the training median internally. Zero contributions can mean the feature was unused or its coefficient was zero. ECD1 has the largest overall mean absolute contribution and a positive coefficient in all five models: membership favours AM-only relative to each training background. HP:7.00, a structural packing descriptor, and Aro, an amino-acid chemistry descriptor, also have positive coefficients where active, each in two folds. Their overall contributions are diluted by zero values from other folds. Exact generator definitions should be confirmed before telling a more detailed biological story. For linear LR, SHAP follows the coefficient and deviation from the background mean; the reconstruction is checked numerically. It is not independent confirmation of coefficients, a causal explanation or evidence about the tools’ internals.

## Slide 21

Each row removes all candidates in one predefined biological family and repeats the complete nested search on the same outer positions. The horizontal axis is reduced minus complete ROC-AUC: negative values mean lower performance after removal. The small dots are five fold differences, the large dot their mean, and the line is sample SD, not a confidence interval. Removing ECD1 gives mean minus 0.072, with substantial fold variation. The other mean changes are positive, including plus 0.043 for structure and stability. This does not mean those features are harmful or biologically irrelevant: retraining changes the chosen subset, families differ greatly in size, inputs can substitute for one another and the search is finite. All seven families are reported, with no individual-DDMut ablation.

## Slide 22

ECD1 membership uses canonical UniProt residues 43 through 646, inclusive. Thirty-five of the forty AM-only variants are in this domain, and 23 of the 28 positions with an AM-only variant are there. Among modelled positions, that is 23 of 52 in ECD1 versus five of 138 elsewhere. These counts motivated ECD1’s inclusion as an eligible predictor, and it is active in all five outer models. That inclusion is informed by this dataset, so it remains exploratory. Position-grouped nested CV limits computational leakage but cannot undo the human decision informed by the same data. Independent variants are needed for validation. Source: UniProt P78363.

## Slide 23

Returning to the aim, the joint procedure discriminates disagreement direction with mean held-out ROC-AUC 0.833 and AP 0.559. ECD1 is consistently active, while other selected inputs vary. The study has only forty AM-only variants at twenty-eight positive positions. The design and ECD1 inclusion were informed by exploration, reference-label and feature provenance are incomplete, and all variants come from one protein. The next steps are to confirm those provenance details and evaluate the fixed procedure on independent data. The result does not determine clinical pathogenicity, resolve VUS or decide which tool is correct.

## Slide 24

Thank you to my supervisors and the BioSig team for their guidance and support. I am happy to take questions.
