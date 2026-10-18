# Publication-audit implementation

Working edition, 18 October 2026. Open `ABCA4_arxiv_review.pdf` for the combined article and supplement. The earlier arXiv/publication editions and every scientific input, notebook and saved result are preserved. This edition remains for author review, not submission-ready.

## Implemented

- Regional ranges explicitly name the 2.5th/97.5th bootstrap percentiles. Performance ranges explicitly concern pooled held-out AUC/AP, not the primary mean-fold AUC.
- The supplement reports the bounded saved-cache exclusion counts without calling them distinct optimiser failures or claiming a new fit.
- DDMut has software attribution, with its supplied-column version/transformation/sign still unresolved. `citation_followup.json` records correction history and outstanding exact-source locators.
- `build_claim_registry.py` reads a separate `human_reviews.json` and never rewrites it. Exact text keys preserve review through inventory rebuilding; changed wording returns to pending. Human verification is not inferred from assistant checks. `test_review_ledger.py` exercises persistence, changed-text invalidation and incomplete-approval rejection.
- `export_figures.py` produces both charts directly from unchanged saved summary tables, with darker light-segment outlines, PNG/vector PDF/SVG versions, exact figure-data CSVs and a semantic HTML data/description companion. Searchable figure descriptions are also printed beside the charts in the PDF. The PDF remains untagged; no PDF/UA or WCAG conformance is claimed.
- `feature_dictionary.csv` contains all 148 feature provenance rows with the frozen discrete MI flags. Unknown generator/units fields remain unknown. `evidence_index.json` links private source records and their hashes; this is not a public release or redistribution clearance.

## Build and verify

Run from the repository root. Use the existing pinned analysis Python for plotting, and the bundled document Python for PDF rendering. No dependencies need upgrading.

```bash
python manuscript/audit_revision_2026-10-18/prepare_evidence.py
python manuscript/audit_revision_2026-10-18/export_figures.py
python manuscript/audit_revision_2026-10-18/build_claim_registry.py
python manuscript/audit_revision_2026-10-18/test_review_ledger.py -v
# Optional read-only summary of trusted hash-checked cached execution records:
python manuscript/audit_revision_2026-10-18/summarise_fit_records.py
# With the bundled document runtime:
python manuscript/audit_revision_2026-10-18/build_arxiv_pdf.py
python manuscript/audit_revision_2026-10-18/verify_revision.py --pdf
```

These scripts do not fit models or execute notebooks. Figure exports reproduce source values, not the historical PNG pixels. Verification checks checkpoint/source hashes and unchanged result tables, and accepts documented human review states rather than requiring everything to remain pending.

## Human review workflow

Review keys are `document:SHA256(exact claim text)`, using `document` and `text_sha256` from `claims.csv`. Add an entry in `human_reviews.json` only after an accountable human checks the proposition. An entry needs `status`, `reviewer`, `date`, `rationale` and, for verified claims, an `evidence` list with exact source locators. Valid states are `pending`, `verified`, `needs_revision` and `not_applicable`. The verifier does not determine whether an asserted human review really occurred or whether its evidence is scientifically sufficient.

Preserve the ledger in version history or a separate backup. Changed evidence also requires renewed human review; current automation invalidates changed claim text, but does not automatically track every external source revision. Never copy sign-off from one proposition to another or substitute assistant status for human approval.

## Remaining work and access

See `action_status.json` and `submission_readiness.md`. Original clinical records, descriptor-generation records, redistribution permissions, author declarations, venue policy, exact-source passage checks and human approval remain open. No author has been contacted, repository made public, licence granted or submission performed. The complete primary search and an independent validation cohort have not been run by this revision. The HTML companion is a local author-review artefact, not permission to publish the source values.

## Software assistance

The installed scientific-writing, statistical-analysis, citation-management, scientific-visualization and PDF skill instructions were used for this implementation. Scientific Agent Skills materially supported preparation: Kassis T, Agarwal V, He Y, Patel D, Brueckner AM. *Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents*. 2026. [doi:10.48550/arXiv.2609.00065](https://doi.org/10.48550/arXiv.2609.00065). Current arXiv record checked 18 October 2026. Final author-approved AI disclosure remains outstanding.
