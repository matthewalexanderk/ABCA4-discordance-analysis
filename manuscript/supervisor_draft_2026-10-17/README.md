# Supervisor review draft - 17 October 2026

Start with **ABCA4_supervisor_draft.pdf**. The separate supplement retains detailed methods, all supporting model comparisons and the robustness summaries. Markdown sources and a renderer accompany the PDFs.

This editorial edition uses source commit `65bab8b51192e8e254c40a90ad97f69d7f90f4bb`. It adds no analyses, changes no inputs, models, thresholds or outcomes, and does not create a formal analysis-freeze tag. The primary 148-candidate subset-search designation is unchanged. The regional discordance finding leads the main text; search mechanics, VESM comparisons and expanded supporting details are in the supplement. The primary/supporting distinction and candidate counts remain explicit.

## Supervisor decisions and missing author facts

1. Confirm the central interpretation and whether the balance of main text/supplement suits the assessment.
2. Check the source and clinical-label descriptions against original exports; provide recoverable accessions, dates, source precedence and feature-generator records, especially DDMut.
3. Supply authorship/order, affiliations, corresponding author, contributions, funding, conflicts, ethics applicability and data permissions. Missing facts have not been replaced with declarations of no funding, no conflicts or exemption.
4. Confirm required submission format and any specific assessment requirement for formal hypothesis testing. None has been added here.
5. Review the reference list and thresholds against the cited original sources before submission.

Remaining limitations are reported, including prior exploratory ECD1 selection, small positive-position count, weak within-region ranking, structural-coverage imbalance, missing external validation and absence of a full primary-search refit or primary block-search experiment. The draft does not claim these have been eliminated.

## Render

From the repository root, install the repository `requirements.txt` and `revision/requirements_manuscript.txt`, then run:

```bash
python manuscript/supervisor_draft_2026-10-17/build_supervisor_pdfs.py
```

The renderer requires DejaVu fonts in the usual Linux font directory. Original figure snapshots are read from manuscript/figures/. Numeric checks use the existing saved report tables. Document-source and PDF hashes are recorded in document_manifest.json. This is an editorial provenance record, not a new scientific run manifest.

## Final editorial additions

The main draft now includes the whole-ECD1 AM-only score distributions, the supporting VESM selection result and a bounded practical curation interpretation. AM-only is defined on first use, abstract wording is simplified and references are alphabetised. The whole-ECD1 score summary must not be described as a N-terminal-half estimate. The ECD1 figure is redrawn from the same saved counts with external callouts for one-count segments; values are unchanged. No new analytical result or model fit is introduced.

The editable main source on this PR branch is manuscript/supervisor_draft_2026-10-17/ABCA4_supervisor_draft.md; the renderer in the same directory rebuilds both PDFs and the figure. The branch is writing/supervisor-draft-2026-10-17, not master.

## DOME table and PDF refresh - 18 October 2026

Supplementary Table S5 incorporates the four sections of manuscript/dome_summary_table.md unchanged, including all six visible [to complete: ...] markers. The main Methods cites the table; both reference lists include Walsh et al. (2021). The two optional standalone sentences in the source table file remain for supervisor review and have not been added to the main text.

The supervisor PDFs and the full-length manuscript PDF were rebuilt from their current Markdown sources, including the Kovacs AS correction. The full-length PDF also incorporates the earlier threshold citations, Kyte-Doolittle reference and ECD1-bin count wording. The writing branch named above describes the original preparation history; it was merged and deleted before this update.

The supervisor renderer now runs verify_dome_summary.py before building, recording checks against the saved reports, input counts and frozen settings in document_manifest.json. No analysis or model fit is executed. The frozen ECD1 figure is reused for editorial rebuilds. On systems with DejaVu fonts outside the default Linux directory, set ABCA4_FONT_DIR to their directory; both renderers honour this setting. The manifest records the document-build runtime separately from the original analysis environment.
