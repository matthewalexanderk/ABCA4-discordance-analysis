# ABCA4 presentation speaker notes

Copied from the notes in `ABCA4_AMvsESM_Matthew_revised_hbfs.pptx`. If the two differ, the deck is right.

## Slide 1

Hi guys, I am Matthew and today I will be talking about what decides which AI VEP tool calls an ABCA4 variant pathogenic.

## Slide 2

This section introduces the biological and computational context for the project.

## Slide 3

First a little background.

ABCA4 is an ABC transporter in the photoreceptor cells of the retina.

It moves a by-product of the visual cycle across the disc membrane, helping it to be cleared. When ABCA4 function is impaired, waste material called lipofuscin can build up in the supporting cells of photoreceptors. This contributes to retinal degeneration found in Stargardt disease.

Here we can see main domains of the protein

First are the exocytoplasmic domains, or ECDs. Which extend into the lumen of the photoreceptor and helps bind the by-product for transport into the cell.

Then we have the nucleotide binding domains, or NBDs. Which use ATP to power this transport.

## Slide 4

Many variants are difficult to interpret. Predictors can provide computational evidence, but they do not always agree. I use VUS to motivate the question; not as part of the modelling cohort.

A variant of uncertain significance, or VUS, has insufficient or conflicting evidence, so it can be called neither pathogenic nor benign, and the guidelines say it should not be used in clinical decisions. ABCA4 has many.

Predictors such as AlphaMissense and ESM1b score every possible missense variant, and the weight of that evidence depends on the tool and on whether its threshold is calibrated. Two predictors can disagree, and a laboratory uses one tool, so the tool chosen changes the evidence a variant gets.

In my data, 229 of the 812 ClinVar VUS, 28%, get exactly one pathogenic call. The model does not use them.

## Slide 5

With that background, here’s the dataset I used. The table shows where each group comes from, with percentages adding up to 100% down each column.

Almost all the benign reference labels come from gnomAD, most pathogenic labels come from ClinVar, and all the VUS come from ClinVar.

I left out the COSMIC variants because they relate to somatic cancer, and the VUS because their classification is uncertain. That left 2,648 labelled variants to compare the tools against.

## Slide 6

Because population data plays such a big role in how these variants are labelled, it’s useful to understand how the prediction tools themselves work.

A variant effect predictor estimates how likely an amino-acid substitution is to be pathogenic. ESM1b uses protein sequence information. AlphaMissense uses predicted 3D structure and was trained with population frequency data.

ESM1b is called pathogenic at a score of −7.5 or lower. AlphaMissense’s published likely-pathogenic threshold is above 0.564; the analysis implemented 0.564 or higher. No annotated variant scores exactly 0.564, and the implemented calls match the released AlphaMissense classes for all 3,915 variants. Ambiguous variants are counted as not called pathogenic, which does not mean benign.

On our labelled dataset, ESM1b classifies 54% of the variants pathogenic, while AlphaMissense classifies 33% pathogenic.

## Slide 7

Having explained how the tools work, I’ll now explain why I chose them.

Both have performed strongly in independent tests. In a study comparing 24 predictors across two biobanks, AlphaMissense ranked first for human traits, with ESM1b also among the top performers. ClinGen has also calibrated both tools for use as clinical evidence.

AlphaMissense has been tested on inherited retinal disease genes, where it reached 94.1% specificity and 79.4% sensitivity after ambiguous predictions were excluded. However, it called only one of nine ABCA4 hypomorphic variants likely pathogenic. These are variants that reduce protein function rather than completely removing it.

So both tools perform well overall, but their different approaches may pick up different kinds of variants. That motivates asking whether a variant’s features can help predict which tool makes the pathogenic call.

## Slide 8

The two predictors disagree on 740 or, 28% of the labelled variants. The split is uneven: 658 are called pathogenic by ESM1b only, and 82 by AlphaMissense only.

## Slide 9

The two tools disagree on 28% (740 of the 2,648) of labelled variants. I wanted to see whether a variant’s biophysical features could predict which tool would call it pathogenic.

This matters because using a different predictor can give a variant different computational evidence. But predicting the direction of disagreement does not tell us which tool is right.

## Slide 10

No speaker notes on this slide.

## Slide 11

I removed 455 COSMIC variants and 812 VUS, and called each remaining variant at the published cutoffs. 740 get exactly one pathogenic call. I removed the 503 from gnomAD, because AlphaMissense was trained on population data and they could give the model a route through population frequency. That leaves 237 variants at 190 positions.

The outcome is 1 when only AlphaMissense calls the variant pathogenic and 0 when only ESM1b does. It says which tool made the call. It does not say which call is right.

## Slide 12

Every step happens inside each training set. I start with 133 candidate features: the 132 numeric columns plus ECD1 membership, which says whether a variant lies in the first extracellular domain.

An HBFS-style subset search, my own implementation of Kennedy's history-based feature selection, proposes sets of 1, 2, 3, 5 or 8 features and scores each with an inner cross-validation. It learns from the sets already scored to suggest the next, up to 213 in all. It only suggests sets; it is not the model.

Within each set, mutual information only orders correlated alternatives for the correlation filter, which drops near copies. Then high-VIF features go and a logistic regression is fitted. The held-out variants never help choose the features.

## Slide 13

The outer loop is five-fold cross-validation grouped by residue position. Inside each training part, an inner cross-validation chooses the feature set and the logistic regression together by ROC-AUC.

I compare L1, L2, elastic net and no penalty, with C of 0.1, 1 or 10. L1 can set coefficients to zero, L2 shrinks them, elastic net mixes the two, and a smaller C shrinks more.

The whole pipeline is then refitted on the training part and tested on the held-out fold. ROC-AUC is the main measure. A final model fitted on all 237 variants is reported separately.

## Slide 14

No speaker notes on this slide.

## Slide 15

Before presenting the model results, I'll first compare the two predictors with our reference labels. This comparison uses all 2,648 labelled variants, rather than the 237 the model uses.

AlphaMissense has more false negatives than ESM1b, 307 against 159. It misses more of the variants labelled pathogenic.

ESM1b has more false positives, 756 against 328. It more often calls variants labelled benign pathogenic.

at these cutoffs, AlphaMissense is the stricter tool and ESM1b the more liberal.

## Slide 16

Before presenting the model results, I'll first compare the two predictors with our reference labels. This comparison uses all 2,648 labelled variants, rather than the 237 the model uses.

ESM1b has higher sensitivity, at 81% compared with 64% for AlphaMissense. AlphaMissense has higher specificity, at 82% compared with 58%, and higher precision, at 62% compared with 48%.

ESM1b calls 1,442 variants pathogenic, while AlphaMissense calls 866. Against the reference labels, ESM1b therefore finds more of the variants labelled pathogenic, but also flags more of the variants labelled benign. MCC is 0.45 for AlphaMissense and 0.37 for ESM1b, while F1 is similar, at 0.63 and 0.60.

This is not a fair head-to-head test. 97% of the benign labels, 1,743 of 1,803, come from gnomAD, and AlphaMissense was trained using population-frequency information. This could favour its specificity, precision, MCC and F1.

Sensitivity uses only the variants labelled pathogenic, so gnomAD's benign labels aren't part of it.

## Slide 17

I compare the tools with the reference labels. These curves need only rankings, so I use the raw AlphaMissense score and the negated ESM1b score, with no fitted mapping.

AlphaMissense has a ROC-AUC of 0.799 and an average precision of 0.622. ESM1b has 0.764 and 0.576. A random score would give 0.5 and 0.319, the share labelled pathogenic.

Most benign labels come from gnomAD, and AlphaMissense was trained on population data and calibrated on ClinVar, one of our label sources. So the comparison may favour it, and it does not show which tool is right.

## Slide 18

AlphaMissense-only is the positive class and ESM1b-only the negative class, so this is about which tool calls a variant pathogenic, not whether it really is.

The held-out ROC-AUC is 0.833. The folds run from 0.75 to 0.98, so every fold is above 0.5, but with only 40 AlphaMissense-only variants the spread is wide and is not a confidence interval.

The four penalties give 0.80 to 0.83 from the same search histories. I did not use the outer scores to pick one, and the differences are small against the spread.

## Slide 19

A tick means that fold's model gave the input a non-zero coefficient. A circle means the filters kept it but its coefficient was zero. ECD1 was kept in all five folds. Apart from ECD1 the choices barely overlap: 20 different inputs in five folds, with a mean Jaccard similarity of 0.21. So which inputs are chosen depends on which variants are in the training set, and the list should not be read as fixed.

DDmut_score, the destabilisation feature, was chosen in one fold, with a negative coefficient. That is an association within that model, not proof that it matters on its own.

## Slide 20

Each dot is a held-out variant, explained by its own fold's model. Moving right pushes the call towards AlphaMissense-only, moving left towards ESM1b-only. Red is a higher input value and blue a lower one. A zero means the input was unused, had a zero coefficient, or sat at its background value.

ECD1 membership has by far the largest effect, and it pushes towards AlphaMissense-only in all five folds. HP:7.00 and Aro push the same way in the two folds that used them.

SHAP restates the fitted coefficients. It is not independent evidence and not causal.

## Slide 21

Ablation asks what each family adds. I remove all the features in one family, repeat the whole search on the same folds, and compare held-out ROC-AUC with the complete set's 0.833.

Only removing ECD1 lowers the mean, to 0.760. Two of the five folds score higher without it, and with the predictions held fixed the range for the pooled difference, minus 0.16 to plus 0.04, includes zero. Removing any other family raises the mean. That does not mean those features are harmful: the search re-selects, the families differ in size, and inputs can stand in for each other.

## Slide 22

This observation comes from exploring this dataset. ECD1 holds 23 of the 28 positions with an AlphaMissense-only variant: 23 of its 52 positions in our cohort, against 5 of the 138 elsewhere.

That is why ECD1 is an eligible input, and why the held-out scores evaluate the procedure but cannot independently confirm ECD1. Without ECD1, using only the supplied columns, the search reaches 0.760. The final model is fixed, so later ClinVar variants can test it.

## Slide 23

Can a variant's biophysical features predict which tool calls it pathogenic? Partly. In this cohort they distinguish the direction of disagreement on held-out positions, with a ROC-AUC of 0.83 and an average precision of 0.56, but the choices vary across folds and need independent validation.

But ECD1 dominates the fitted models, yet removing it costs only 0.07, so I do not attribute the result to one family. A simple ECD1 rule produces very similar overall classification counts. The multifeature procedure has higher observed pooled average precision, but its additional value needs a matched-fold comparison.

With 40 AlphaMissense-only variants and an ECD1 choice drawn from the same data, this is exploratory.

This matters because a laboratory uses one tool. The analysis shows what kinds of variant fall on each side, not which tool is right.

## Slide 24

Thank you to Professor Ascher, Ms Choudhary and the Biosig group. I'm happy to take questions.
