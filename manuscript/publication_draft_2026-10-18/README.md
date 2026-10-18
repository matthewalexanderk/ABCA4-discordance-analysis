# ABCA4 publication manuscript

Start with `ABCA4_manuscript.pdf`; detailed methods, supporting results and the machine-learning summary are in `ABCA4_supplement.pdf`. Both have editable Markdown sources. This is a journal-neutral research-article package based on the audited documents at commit `5e49207e78662c514d91f2e8101dd0399a119d01`.

The manuscript describes the direction of disagreement among selected discordant variants. It does not estimate disagreement rates across all scored variants, determine pathogenicity or establish either predictor's internal mechanism. Earlier exploratory selection of ECD1 remains explicit. The 148-candidate subset search remains primary; penalised regressions and other comparators remain supporting analyses.

## Performance reporting

Table 2 compares the same four procedures in two panels:

- **Table 2A:** mean outer-fold ROC-AUC with fold SD, and pooled average precision (AP).
- **Table 2B:** pooled held-out Matthews correlation coefficient (MCC), F1 score, sensitivity (recall), specificity, precision and balanced accuracy at the fixed model-score threshold of 0.5.

Sensitivity measures recovery of AlphaMissense-only variants; specificity measures recognition of ESM1b-only variants. Positive-class prevalence is 0.169. The primary procedure remains the 148-candidate subset search. No additional folds, threshold optimisation or model fits were introduced.

The 24 numerical cells added in Table 2B are checked directly against the saved joint rows in `report/performance.csv` and `report_extended/performance.csv`, and the candidate-count rows in `report_penalised/penalised_performance.csv`. The original Table 2A values, regional tables and supplement remain unchanged.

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
