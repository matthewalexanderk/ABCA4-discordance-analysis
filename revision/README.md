# Dated exploratory robustness revision

The specification and parameters were committed at `b98e3811e11f3c998538037f2bb87d7394beefda` before these new results were computed. This is a transparent exploratory revision after the original results and historical sensitivity work were seen, not independent preregistration or external validation.

From a clean repository checkout with Python 3.12.11:

```bash
python -m pip install -r requirements.txt
python -m pip check
python -m unittest discover -s revision -p test_robustness.py -v
python revision/run_robustness.py
```

The script reads the dated JSON, validates frozen scientific-source/family digests, original input digests and complete original cohort identity/outcomes, and writes new report/model directories. Existing output directories cause an error. Original notebooks, data, reports and saved primary fits are not modified. The specification JSON retains its historical `specified_not_executed` status; the execution manifest records actual completion and any environment deviation.

All 44 scenarios are reported. Position bootstrap sampling retains all substitutions and repeated position occurrences. Both weighting schemes and sparse cases are explicit. Pooled AUC/AP are distinguished from mean-fold AUC. The simple block model uses the fixed feature/penalty/settings in the specification; its results do not validate the primary 148-candidate selection pipeline. Fold AUC SD uses sample SD (ddof=1). All 31 offsets, including failures, are retained, with no rescue folds or seeds. Model serialization is for reproducibility in the pinned environment; load only trusted repository artifacts.

CSV files use an empty field for undefined values and `inf` for an infinite uncorrected odds ratio. No continuity correction or p-values are added. Per-feature provenance distinguishes documented added features from unresolved older generator records. No new external cohort is scored. Input-level inventories remain subject to their original source permissions and the repository's access controls.

GitHub Actions runs the same tests and analysis in the exact specified Python patch environment, retaining complete tables, figures, models and their execution manifest as a downloadable artifact. Durable snapshots are archived under `revision/results/`, leaving the default root output directories absent in a fresh checkout. Manifest output paths describe the original execution locations; strip the archive prefix when checking their hashes. The results narrative is `revision/robustness_results_2026-10-16.md`. The revised manuscript source, PDF and figure snapshots are in `manuscript/`, with a revised notebook in `revision/`. The original combined notebook remains unchanged. Render the PDF with `python revision/build_manuscript.py` after installing `revision/requirements_manuscript.txt`; the renderer requires DejaVu fonts at the usual Linux font path.

Large inventory CSVs are archived with lossless gzip compression (`.csv.gz`). Decompress those three inventories before checking their run-manifest SHA-256 values; table content is unchanged. Other evidence files retain their original bytes.
