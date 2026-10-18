# ABCA4 publication manuscript

Start with `ABCA4_manuscript.pdf`; detailed methods, supporting results and the machine-learning summary are in `ABCA4_supplement.pdf`. Both have editable Markdown sources. This is a journal-neutral research-article package based on the audited documents at commit `5e49207e78662c514d91f2e8101dd0399a119d01`.

The manuscript describes the direction of disagreement among selected discordant variants. It does not estimate disagreement rates across all scored variants, determine pathogenicity or establish either predictor's internal mechanism. Earlier exploratory selection of ECD1 remains explicit. The 148-candidate subset search remains primary; penalised regressions and other comparators remain supporting analyses.

## Build

From the repository root, use the pinned document dependencies and ReportLab 4.4.9:

```bash
python manuscript/publication_draft_2026-10-18/build_publication_pdfs.py
```

Set `ABCA4_FONT_DIR` if the four DejaVu Serif/Sans regular and bold fonts are outside `/usr/share/fonts/truetype/dejavu`. The builder runs the existing, unchanged saved-record/DOME verifier against the historical checkpoint, then publication-specific document checks. No fits, notebook execution, figure regeneration or new analyses occur. Both figures are byte-identical copies of frozen displays; missing figures cause a build failure.

The publication's `dome_summary_table.md` is the paired source for Supplementary Table S5. It is versioned separately so the historical document pair remains reproducible. All 21 rows and six unresolved fields are retained. The standalone table includes its three cited references.

## Evidence and status

- `document_manifest.json`: source/PDF/figure hashes, original analysis provenance, document runtime and verification results.
- `numeric_evidence.csv`: per-passage numerical source locations and verification limits.
- `editorial_changes.md`: content movement and preservation decisions.
- `submission_readiness.md`: missing author facts, permissions and remaining source checks. This package is not represented as submission-ready.

The earlier documents and scientific files are preserved. Journal choice, author approval, declarations and archival release remain separate decisions. No public availability, ethics exemption, absence of funding or absence of conflicts has been inferred.
