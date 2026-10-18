# ABCA4 arXiv review edition

Open `ABCA4_arxiv_review.pdf`: the article and supplement form one 23-page review document. This is a draft for author review, not a submission-ready manuscript. Author information is deferred at the user's request. No paper has been submitted and no repository visibility or permissions have changed.

The sources and two figures were copied from the preserved publication checkpoint. Editorial corrections clarify feature counts, uncalibrated model scores, pooled ranking and conditional uncertainty. Unsupported historical cohort counts for residues 138–271 were omitted; the supported structural observation remains. Tables 2A and 2B use matching procedure rows and candidate-count columns. All result values, figures, analysis inputs, models and analysis notebooks are unchanged.

## Review records

- `audit_report.md`: findings, remedies and computational verification scope.
- `submission_readiness.md`: remaining source, release and author-controlled work.
- `citation_audit.md` and `sources.json`: targeted source checks, including the supplied original Shrake–Rupley paper; copyrighted papers are not included.
- `claims.csv`: sentence/row inventory bound to source hashes. This replaces the use of the old numeric inventory for this edition. It is explicitly pending claim-level and human review, not a certificate that every statement is verified.
- `arxiv_metadata.json`: ASCII portal metadata draft; author/licence/endorsement fields remain unresolved.
- `document_manifest.json`: source/PDF hashes and mechanical verification results.

## Build and verify

Use the bundled document Python runtime for rendering and PDF inspection (`reportlab==4.4.9`, `pdfplumber`, `pypdf`, Pillow). Use the pinned analysis environment for computational checks; do not upgrade it to match a generic skill example.

From the repository root:

```bash
python manuscript/arxiv_draft_2026-10-18/verify_arxiv.py
python manuscript/arxiv_draft_2026-10-18/build_claim_registry.py
# With the document runtime:
python manuscript/arxiv_draft_2026-10-18/build_arxiv_pdf.py
# With the pinned analysis runtime:
python manuscript/arxiv_draft_2026-10-18/test_training_boundaries.py -v
python manuscript/arxiv_draft_2026-10-18/verify_saved_models.py
```

After any source edits, regenerate the registry, rebuild the PDF, repeat source and PDF checks, inspect the rendered pages and refresh the manifest. The old publication verifier remains intact; edition-specific checks do not force preservation of old placeholders or unsupported claims.

Only the final approved combined PDF is intended for the PDF-only arXiv upload route. Local Markdown, audit records, metadata JSON, code, data and copyrighted papers are not ancillary uploads. Permission-cleared code/data release is a separate activity. Current official requirements are recorded in the metadata and readiness checklist.
