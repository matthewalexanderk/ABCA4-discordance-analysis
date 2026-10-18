# Publication work packet - 17 October 2026

This is the historical provenance and planning packet. The current journal-neutral article and
supplement are in [`manuscript/publication_draft_2026-10-18/`](../manuscript/publication_draft_2026-10-18/).
Use its [readiness checklist](../manuscript/publication_draft_2026-10-18/submission_readiness.md)
alongside the unresolved provenance records below. The packet and proposed protocols are retained;
they do not establish that the proposed work was carried out.

PR #1 was merged into master at `17b82cb5b4a70cc0a95d604fe236f4cfb69ee29d` after checking the unchanged PR head, file scope, absence of review objections, and successful saved-report and robustness workflows. This is repository integration, not scientific peer review or journal acceptance.

## Completed

- The original saved-fit report reproduction passed in Python 3.12.11, with all 21 CSV reports byte-identical.
- The dated exploratory robustness revision completed all 44 scenarios and all 31 offsets of the fixed simple regional model.
- The revised manuscript PDF/source, notebook and complete evidence are in master.
- A further repository audit checked all eight original notebooks, the literature notes, supplied input columns and existing provenance records. Its findings and unresolved items are recorded in `provenance_handoff.md` and `input_source_audit.csv`.
- `external_validation_protocol.md` records the proposed independent-evaluation design and its release gates. No new cohort has been selected or scored.

## Information needed from the research team

Please supply the original clinical/source export with stable accessions, true export/freeze date, classification/reassessment dates, review status and source-precedence rules; the original feature-generation scripts or job exports (especially DDMut); and the authorship, funding, competing-interest, ethics and data-permission details listed in `author_details_template.json`. Dates and generator settings cannot be recovered from a column name, bibliography, file modification time or fitted coefficient.

A target journal has not been chosen. Journal-specific formatting, declarations and a public archival release remain open. The current manuscript is an exploratory research draft and does not establish clinical correctness, predictor mechanism or independent validation.

## Full primary refit

The full primary 148-candidate nested subset/penalty search has not been refitted from scratch. Existing evidence verifies saved fits and newly fits the simple regional model only. The full-search execution requirements and separation from sensitivity/external evaluation are in `primary_refit_plan.md`; no new primary-fit outcome is asserted.

## Files

- `provenance_handoff.md`: evidence-backed findings and exact records needed to close each gap.
- `input_source_audit.csv`: supplied source/label counts and informative-annotation counts.
- `external_validation_protocol.md`: proposed protocol; blocked until source and dates are established.
- `primary_refit_plan.md`: reproducibility execution scope and comparison criteria.
- `author_details_template.json`: unfilled author-supplied submission facts; null is unresolved.

The historical robustness JSON remains frozen. These documents do not amend its thresholds, feature set or results, and do not designate a replacement primary model.
