# Remaining work before submission

This working edition implements the supported editorial and tooling actions from the six-lens audit. See `action_status.json` for completed, partial and author-dependent items. The earlier review editions are preserved.

Status: prepared for author review; not submission-ready. Author details are deferred by the user. Removing visible DOME placeholders does not resolve the unknown facts they described.

## Scientific and source review

- Complete accountable human review of the claim inventory and source support. Automated transcription, source hashes and successful model checks are narrower than full claim verification.
- Recover original clinical exports/accessions, freeze and reassessment dates, source memberships and precedence/deduplication rules. Establish the actual meaning of the Cornelis et al., 2022 source literal and supplied reference-label criteria.
- Recover original descriptor generator/job records, especially DDMut version, transformation and sign convention, IUPred/ANCHOR versions and the exact supplied ESM1b source. Papers and column names cannot establish these facts. If unrecoverable, retain explicit limitations and narrow claims accordingly.
- Exact calibration and structural-method passage locators remain incompletely checked by the independent citation review. The earlier targeted review reported: the user supplied Shrake–Rupley and its original method passage has been checked. Preprint status checks are bounded to retrieved primary records.
- A full primary-search refit and independent validation have not been performed by this revision. The bounded audit found no material defect requiring a refit. Neither is silently claimed complete or required solely for editorial preparation.

## Permissions and author-controlled decisions

- Agree the manuscript licence after checking relevant rights and requirements; this does not license the underlying datasets or code.
- Plan a permission-cleared persistent release. The repository is private; do not make it public or redistribute original inputs before source-specific permissions are established.
- When ready, supply author order, affiliations, corresponding author, contributions, funding, interests, ethics/consent basis and acknowledgements. These remain unknown, not negative declarations.
- Review the actual software/AI assistance record and decide the appropriate author-approved disclosure. The audit used six Scientific Agent Skills; the verified software citation is recorded in [`citation_audit.md`](../arxiv_draft_2026-10-18/citation_audit.md) of the arXiv review edition.
- Confirm category and account endorsement. `q-bio.QM` is a proposed fit, not a moderation guarantee.
- Approve the exact final PDF and metadata; remove the review footer only after human approval and reverify the resulting document. No submission has been authorised or performed by this package.

## Packaging rules checked 18 October 2026

The non-TeX route uses one searchable PDF including the textual supplement, embedded outline fonts and no JavaScript. PDF-only submissions cannot carry ancillary files. Portal metadata uses ASCII or supported TeX equivalents; it must match the final document. See the official [PDF instructions](https://info.arxiv.org/help/submit_pdf.html), [ancillary-file instructions](https://info.arxiv.org/help/ancillary_files.html), [metadata instructions](https://info.arxiv.org/help/prep.html), [licensing](https://info.arxiv.org/help/license/index.html) and [endorsement guidance](https://info.arxiv.org/help/endorsement.html).
