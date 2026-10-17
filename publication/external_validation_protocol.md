# Proposed independent-evaluation protocol - 17 October 2026

**Status: design prepared; not executable or registered.** Source release/accessions, a valid original clinical freeze date, eligible-cohort size and independence evidence are unresolved. No candidate external cohort or its discordance directions have been inspected under this protocol. A complete, dated source-specific specification must replace this proposal before extraction/scoring. The proposal does not claim prospective registration of the earlier exploratory work.

## Question and fixed target

Does the observed ECD1 association with AlphaMissense-versus-ESM1b discordance direction recur in independently assembled ABCA4 substitutions at previously unseen residue positions? The primary endpoint is the AM-only share among discordant substitutions inside ECD1 minus that outside it, with variant weighting. Position-equal weighting is a companion estimand. The N-terminal-versus-C-terminal comparison is secondary and reflects an already explored hypothesis.

This evaluates a pattern of disagreement. It does not determine which predictor is clinically correct or establish a molecular mechanism. Clinical accuracy, functional validation or probability calibration would need their own reference standard and analysis specification.

## Eligibility and independence gates

1. Identify the clinical/functional source, stable release/accessions, licence, true source freeze/export date and record-level assessment dates. Establish the original project's clinical freeze/export date from original records. Do not infer it from git history, article year, annotation-download date or file timestamps.
2. Freeze how independent records are assembled, whose assessments qualify, review-status criteria, reference-label treatment, conflicts and source precedence before inspecting score directions. A later reassessment of an old variant does not make the substitution or position unseen.
3. Canonically map missense substitutions to human ABCA4 P78363, verify sequence/reference residues and resolve transcript/isoform differences. Retain a flow table of duplicates, mismatches, missing scores and exclusions. Do not impute missing predictor scores.
4. Compare against all 3,915 current input variant keys and every documented earlier project dataset, including variants previously excluded from the primary model. Keep (a) previously seen substitutions, (b) unseen substitutions at previously represented positions and (c) substitutions at entirely unseen positions separate. Group (c) is the intended primary external evaluation; group (b) is secondary. Group (a) cannot count as novel substitution validation.
5. A temporal claim requires actual time eligibility and an identified baseline freeze. If dates remain unavailable, describe a source-held-out evaluation only if its source independence is defensible; do not call it temporal validation. If substantial prior overlap remains, report feasibility failure.
6. Record known predictor pretraining, fine-tuning, population-data and clinical-data overlap, and explicit unknowns. Later observation alone does not prove absence from predictor training or independence of clinical labels from computational evidence.

## Frozen analysis choices

- Use AM >=0.564 and ESM1b <=-7.5, with direction AM-only=1 and ESM1b-only=0, retaining only exclusive disagreement for the regional estimand. These remain the original study definitions and are not clinical evidence-strength calibrations.
- Use inclusive ECD1 residues 43-646 and the previously defined halves 43-344/345-646. Do not choose new boundaries, cutoffs, seeds or a preferred comparator from external results.
- Report eligible denominators, both concordant outcomes, predictor call rates and missing-score counts before conditioning on disagreement. Report all variant/position/outcome counts and both weighting schemes, including mixed-direction positions.
- Carry forward the position-cluster bootstrap definition (2,000 draws, seed 42; independent resampling within the two contrast regions; retain all substitutions and repeated sampled-position occurrences). Withhold intervals for fewer than ten positions in either region or fewer than five distinct positions for either outcome across the contrast. Retain undefined and sparse cases. External interval precision must be evaluated against the identified cohort's expected size before the design is released; no size/power claim is possible yet.
- Fixed ECD1-score pooled AUC/AP may be described alongside prevalence, with one-class metrics undefined. Do not compare unadjusted AP across populations as though prevalence were identical. Distinguish pooled values from historical mean-fold AUC.
- Do not tune or select the full primary model on the external cohort. Any evaluation of its saved full-cohort fit needs a separately frozen scoring specification, feature-generation compatibility checks and no overlap. Do not call in-sample primary predictions held out.
- Report all predeclared strata and failures. A repeated direction, interval excluding zero or favourable AUC is not a universal acceptance criterion. The final source-specific specification must state the inferential scope and multiplicity handling if testing is planned; this proposal adds no p-values.

## Release checklist before execution

Commit the exact release/accessions, dated eligibility rules, label/duplicate rules, baseline and external overlap manifests, primary/secondary populations, expected sample-size/precision assessment, score provenance and software/input hashes. Document any earlier exposure to candidate results. Only then unlock cohort scoring. Retain the final specification and excluded-record flow with the results regardless of outcome.
