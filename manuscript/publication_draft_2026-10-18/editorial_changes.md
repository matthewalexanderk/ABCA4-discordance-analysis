# Editorial changes and evidence preservation

Baseline: `5e49207e78662c514d91f2e8101dd0399a119d01`. The audited sources and scientific tree are unchanged. The new package preserves numerical results, cohort definitions, primary/supporting designations and the exploratory interpretation.

| Area | Publication treatment | Where retained evidence can be found |
| --- | --- | --- |
| Title and abstract | Specific disagreement-direction title and a single unstructured abstract under 250 words | Main Abstract; detailed counts and caveats remain in Methods and Results |
| Research question | Biological context, related work and the conditional outcome are made explicit | Introduction and Methods 2.1 |
| Cohort and calibration | Source counts, reference-label composition, cutoffs and calibration overlap retained | Methods 2.1; Supplementary S6/S8; numeric map |
| Primary search and interpretation | Region-led presentation; primary designation, candidate counts, unstable features and SHAP caveat retained | Methods 2.2-2.3; Results 3.2; Supplementary S1-S4/S7 |
| Model comparison | Original three main table bodies unchanged; Table 2 expanded with a second panel; comparison plot promoted to main Figure 2 | Main Table 2 and Figure 2; Supplementary Table S1 and text |
| Threshold-based performance | Table 2B reports saved MCC, F1, sensitivity/recall, specificity, precision and balanced accuracy for the same four procedures, with pooled held-out predictions at the fixed 0.5 threshold; classification counts remain in Results prose | Results 3.2; Methods 2.3; Supplementary S7; joint rows of report/performance.csv and report_extended/performance.csv; candidate rows of report_penalised/penalised_performance.csv; no new threshold selection or fold comparisons |
| Original supplement Figure S1 | Image duplication removed; cross-reference points to main Figure 2 | Frozen comparison image copied without regeneration |
| Fixed score versus fitted regional model | Pooled and mean-fold definitions, AP distinction and binary-ranking block-check limitation retained | Results 3.2-3.4; Supplementary S7/S9; DOME redundancy row |
| Abstract numerical detail | Selected headline results retained in the abstract; omitted detail is not discarded | Full ECD1 half counts and intervals: Results 3.1/Table 1; all model results: Tables 2/S1; block settings: Methods 2.4/S6/S9 |
| Sensitivity and structural coverage | All primary regional ranges, score summaries and structural-coverage findings retained | Results 3.4-3.5; Supplementary S6/S8/S9 |
| Repeated limitations | Recast as one focused limitations/implications subsection | Discussion 4.1; detailed qualifications remain in the supplement |
| VESM cutoff chronology | Timing and rationale preserved, including the earlier observed run | Supplementary S4; distinct comparator cohorts remain explicit |
| Build and revision history | Removed from reader-facing narrative where it does not describe methods | Manifest and this record; scientific dates and methodological chronology remain in S6/S10 |
| Supplied data description | Meeting-role language replaced with supplied curated table | Methods 2.1 and DOME Provenance; no claim that curation provenance is complete |
| DOME | Version-specific paired sources; six original unresolved markers retained | Publication DOME source and Supplementary Table S5 |
| Prediction licence | Historical release-specific assertion removed pending confirmation; no replacement licence inferred | DOME availability row and readiness checklist |
| References | Main and supplement bibliographies preserved exactly; standalone DOME source lists the three references already cited in its table | Reference lists and refreshed local citation index |

## Verification boundaries

The numeric map binds every number-bearing narrative or table unit to source locations. Literature claims, settings, saved results, documented historical checks and provenance identifiers are distinguished. Basic arithmetic descriptions such as the 2.82 score offset and the 228/213 search-budget caps are identified as arithmetic explanations of existing values, not new fitted results.

Previously documented source/label counts and the approved 138-271 cohort check are not recalculated. The latter lacks a separately archived aggregate report in the frozen result directories. Its published structural boundary and its project-specific counts have different evidence sources; the manuscript does not attribute the counts to Liu. The exact-0.564 check is archived at commit `b08773e` and is not rerun.

The original 42 saved-record/DOME checks are run unchanged against the checkpoint. Publication-specific checks separately bind the new DOME pair, numerical tables, preserved result anchors, figure hashes and abstract/cross-reference requirements. This verifies document transcription and preservation; it does not reproduce the complete primary analysis or resolve missing provenance.
