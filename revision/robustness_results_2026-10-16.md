# Exploratory robustness results - 16 October 2026

The dated specification was committed at `b98e3811e11f3c998538037f2bb87d7394beefda` before execution. This revision follows the original and historical exploratory results; it is not independent preregistration.

## Execution and reproducibility

GitHub Actions [run 38858710800](https://github.com/matthewalexanderk/ABCA4-discordance-analysis/actions/runs/38858710800) successfully executed implementation commit `57bf157dc30df5b541cb84f023a0a4a7067ce357` using Python 3.12.11 and pinned repository packages. All five scientific-rule tests passed; all 44 scenarios and all 31 block offsets completed. Frozen scientific source/family digests, original input digests, contact-table provenance and complete original cohort identity/positions/outcomes passed their gates. Inputs remained unchanged. No scientific specification deviations were recorded. The parameter file's historical status remains unchanged; the execution manifest records completion.

An earlier local development run used Python 3.12.14 and was disclosed in its local manifest. All 20 CSV tables agreed with the final exact-environment run within rtol=1e-10 and atol=1e-12; 19 were byte-identical, while the simple-model prediction CSV had small floating-point serialization differences. The archived evidence is the final Python 3.12.11 run. No full primary model-search refit was performed.

## Regional contrasts and weighting

| Contrast | Variant-weighted difference | Position-cluster interval | Position-equal difference | Position-cluster interval |
| --- | --- | --- | --- | --- |
| ECD1 minus outside | 0.477 | 0.311 to 0.627 | 0.400 | 0.268 to 0.547 |
| ECD1 N-terminal minus C-terminal | 0.771 | 0.570 to 0.922 | 0.746 | 0.561 to 0.903 |

ECD1 contained 35 AM-only and 34 ESM1b-only variants; outside it were five and 163. Within ECD1 the N-terminal half contained 32 and five, and the C-terminal half three and 29. The corresponding uncorrected odds ratios were 33.56 and 61.87. Intervals use the specified 2,000 position-cluster draws, retain repeated position occurrences and all substitutions, and condition on the previously explored design. No p-values or significance-based decision rules were used.

Across all 44 scenarios, both contrasts retained positive point estimates under both weighting schemes. ECD1-minus-outside variant-weighted differences ranged 0.153-0.638 and position-equal differences 0.137-0.536. N-terminal-minus-C-terminal differences ranged 0.335-0.826 and 0.375-0.799. All 88 contrasts met interval position-count gates. Direction persistence coexists with substantial effect-size dependence; it is not evidence of invariant magnitude or 44 independent replications.

## Cohort composition

| Scope at original thresholds | Variants | Positions | AM-only | ESM1b-only | Added relative to B0 |
| --- | --- | --- | --- | --- | --- |
| B0: exclude gnomAD and VUS | 237 | 190 | 40 | 197 | 0 |
| B1: include gnomAD | 740 | 570 | 82 | 658 | 503 |
| B2: include VUS | 466 | 386 | 64 | 402 | 229 |
| B3: include both | 969 | 703 | 106 | 863 | 732 |

COSMIC is excluded throughout. Across all threshold/cohort/ambiguous-band settings, the discordant cohort ranged from 131 to 1,269 variants at 110-880 positions. The complete joint-call denominators, predictor call rates, prevalence, gained/lost identities and region/position counts are archived. Changes in a selected discordant cohort should not be interpreted as changes in clinical accuracy.

## Primary prediction limits

| Region | AM-only / total | Pooled primary OOF AUC | Pooled AP | Prevalence |
| --- | --- | --- | --- | --- |
| All | 40 / 237 | 0.857 | 0.535 | 0.169 |
| ECD1 | 35 / 69 | 0.607 | 0.578 | 0.507 |
| Outside ECD1 | 5 / 168 | 0.400 | 0.029 | 0.030 |

These are pooled metrics, distinct from historical mean-fold AUC 0.867. Outside ECD1 only five positive variants at five positions limit precision. Global ranking provides limited evidence of useful within-region ranking. The fixed regional score has pooled AUC 0.851 and AP 0.465 globally; within either region its constant value has AUC 0.5 and AP equal to prevalence. No saved predictions were relabelled at alternative thresholds or called held out on newly eligible variants.

Deleting one original position at a time caused no regional direction reversals. Variant-weighted ECD1 differences ranged 0.439-0.493 and N-terminal differences 0.750-0.832; position-equal ranges were 0.389-0.409 and 0.738-0.782. Fixed-prediction pooled AUC ranged 0.842-0.878 and AP 0.481-0.590. All 190 deletions and top ten absolute changes per estimand are supplied. This does not measure refitting stability.

## Sequence blocks and coverage

All 31 block offsets were feasible for the fixed one-feature regional model. Across offsets, mean-fold AUC median was 0.848, range 0.838-0.857, compared with 0.851 under exact-position grouping. Pooled AP median was 0.401, range 0.371-0.441, compared with 0.432 under exact-position grouping and prevalence 0.169. Every fold and offset, group/outcome count, confusion count and prediction is retained. The offsets are dependent sensitivity settings, not independent replicates. This experiment applies only to the simple regional model, not the primary selection pipeline; sequence blocks can split nearby residues and do not address three-dimensional dependence.

Structural restriction removed 16 variants: 11 AM-only inside ECD1 and five ESM1b-only outside. No ECD1 contact/RSA missingness discrepancies were found. Resolved-only variant-weighted differences were 0.383 for ECD1 minus outside and 0.714 for N minus C; position-equal values were 0.339 and 0.701. Direction persisted, but unequal coverage changed composition and magnitude. The resolved subset is not independent replication.

## Provenance and manuscript implications

The 148-feature inventory records missingness on the original primary cohort and all 3,915 input variants, overall and by region. Saved scripts and provenance document the added region, MTR3D-AF2 and structural annotations. Older generator conventions, DDMut sign, source-assignment criteria, clinical freeze/reassessment dates and predictor training overlap remain unresolved. Annotation acquisition dates do not establish a clinical time split. No external variants, functional assays or clinical calibration were evaluated.

The supportable claim is a persistent exploratory regional direction over the specified perturbations, with variable magnitude and limited within-region ranking. The revised manuscript incorporates these results without replacing the original primary analysis. Independent evaluation, fuller upstream provenance and publication metadata/permissions remain necessary before submission.

## Evidence map

All final run outputs, including the model bundle, are durably archived in `revision/results/`. Their execution manifest records original run-relative paths and SHA-256 hashes. The manuscript source/PDF and two figure snapshots are in `manuscript/`. The revised combined notebook retains all 36 original code cells unchanged; robustness reproduction is a separate script. Original inputs, notebooks, reports and model caches remain unchanged.

Large inventory CSVs are archived with lossless gzip compression (`.csv.gz`). Decompress those three inventories before checking their run-manifest SHA-256 values; table content is unchanged. Other evidence files retain their original bytes.
