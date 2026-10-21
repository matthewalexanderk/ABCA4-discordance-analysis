# Manuscript editions

| Edition | Status and use |
| --- | --- |
| [Audit implementation, 18 October 2026](audit_revision_2026-10-18/README.md) | Current working edition: statistical wording, durable human-review ledger, figure exporters and accessible figure-data companion. Author verification, provenance and permissions remain unresolved. |
| [arXiv review edition, 18 October 2026](arxiv_draft_2026-10-18/README.md) | Separate combined article/supplement PDF with audit records; author details deferred and submission readiness unresolved. |
| [Publication manuscript, 18 October 2026](publication_draft_2026-10-18/README.md) | Preserved journal-neutral article and separate supplement checkpoint, with its original [readiness checklist](publication_draft_2026-10-18/submission_readiness.md). |
| [17 October 2026 edition](supervisor_draft_2026-10-17/README.md) | Historical audited editorial checkpoint, including sources, PDFs, renderer and verification records. |
| [Full-length manuscript, 16 October 2026](ABCA4_discordance_manuscript_robustness_2026-10-16.md) and [PDF](ABCA4_discordance_manuscript_robustness_2026-10-16.pdf) | Historical full-length account, including the expanded robustness write-up. Built with `revision/build_manuscript.py` from the repository root. |

Historical sources and PDFs have not been rewritten or relocated. The publication verifier reads
the 17 October edition's sources, the historical DOME source (`dome_summary_table.md`) and original figure
snapshots (`figures/` and that edition's figure). These files remain required dependencies even
when a figure also appears in the publication package.

Each editorial package retains its own document manifest and build instructions. The publication
DOME source is paired with its own supplement; the historical DOME source remains paired with
the 17 October edition's supplement. Keep each pair intact.

The [provenance packet](../publication/README.md) records unresolved source information and
proposed evaluation protocols. None of these editions establishes independent validation,
clinical correctness or predictor mechanisms.
