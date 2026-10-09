# ABCA4 analysis: review and reproduction

The complete scientific analysis is in **ABCA4_discordance_analysis_reviewable.ipynb**. Its HTML export provides the same explanations, executable code and saved outputs for reading without Jupyter. The current PowerPoint is `ABCA4_AMvsESM_Matthew_revised_hbfs.pptx`. SPEAKER_NOTES.md is copied from its notes. The notebook is the authoritative scientific source.

The outcome remains disagreement direction: **AlphaMissense-only = 1; ESM1b-only = 0**. It does not determine clinical pathogenicity, resolve VUS or identify which tool is correct.

## What to review

Follow the notebook's contents list through A–I. It includes curation, the complete 133-feature family definitions, frozen settings, training-only preprocessing, deterministic Pearson/VIF filtering, HBFS-style search, nested validation, metrics, held-out SHAP and all seven family ablations. Scientific functions appear beside their explanations. No external analysis module is imported.

The `inputs/`, `results/` and `report/` directories contain data, trusted fitted caches and calculated outputs. They accompany the notebook for execution; a reviewer need not inspect these files to find scientific logic. The compatibility adapter only resolves cache class names using the classes already defined in the notebook.

## Reproduction

Extract the complete delivery archive, then run from its `ABCA4_reviewable_analysis` directory. Keep the notebook's filename unchanged because its provenance checks inspect the tagged source cells in that file. Use Python 3.12 and the supplied `requirements-reviewable.txt`; package versions are checked in the notebook. These are the existing tested versions, not dependency upgrades.

For a new environment:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-reviewable.txt
.venv/bin/python -m ipykernel install --user --name abca4-reviewable
.venv/bin/jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=abca4-reviewable --ExecutePreprocessor.timeout=-1 ABCA4_discordance_analysis_reviewable.ipynb
```

Alternatively, open the notebook in Jupyter, select that environment and restart the kernel before running all cells. Execution updates only the extracted working notebook. The supplied HTML is suitable for review without executing anything.

Default switches in B1 are `RECOMPUTE_MODELS=False` and `REBUILD_REPORT=False`. The notebook verifies model-cache digests, input hashes, scientific definitions, settings, splits and cached predictions. It also checks report contents against their hashes. It reuses completed fits and verified reports; it does not rerun model selection.

Set `REBUILD_REPORT=True` to recompute tables, SHAP, plots and conditional bootstrap ranges from the saved fits. This does not refit the models. Set `RECOMPUTE_MODELS=True` to repeat the complete scientific procedure with the visible notebook functions. That writes separate `reproduced_results/` and `reproduced_report/` directories and refuses to reuse an existing reproduction destination. Full fitting is substantially slower; it was not repeated for this organisational revision. Seeds, search budgets and settings remain frozen.

Only load the accompanying project-generated caches. Their stored classes and files are checked before use. A generated companion module is retained in the working project for testing; it is not required by this delivery.

## Principal results and interpretation

The primary cohort has 237 variants at 190 positions; 40 variants at 28 positions are AM-only. Joint inner selection gives mean outer ROC-AUC **0.833 ± 0.090 sample SD**, with pooled AP **0.559** versus prevalence **0.169**. At 0.5: sensitivity 87.5%, specificity 83.2%, precision 51.5%, F1 0.648, MCC 0.586 and balanced accuracy 85.4%.

L1, L2, elastic net and unpenalised restricted results are descriptive comparisons of the same inner trial histories. Outer scores do not select a winning penalty. The separately fitted full-cohort model selects elastic net, C=1, with five retained inputs and four nonzero coefficients; it has no independent evaluation estimate.

ECD1 membership is retained and active in all five outer fits. DDMut is retained and active in one. Retention, proposed subsets and nonzero coefficients are reported separately. No individual-DDMut ablation was repeated.

Raw-tool curves use 2,648 reference-labelled variants: AM ROC-AUC/AP 0.799/0.622 and ESM1b 0.764/0.576, versus positive prevalence 0.319. ESM1b is negated for ranking direction. These are discrimination measures, without probability mappings or Brier/calibration analysis.

## Compliance and verification

| Requirement | Delivery and check |
|---|---|
| Complete reviewer-visible scientific code | All scientific definitions and reporting calculations are inline in the A–I notebook; no external scientific imports |
| Preserve tested methods and library use | Scientific definitions match the frozen implementation by canonical AST; eight synthetic tests pass against the generated notebook export |
| Preserve inputs, settings and completed fits | Pinned input/model hashes, configuration checks and training boundaries; completed fits reused |
| Leakage, grouping and failure handling | Inline synthetic tests cover ECD1 endpoints, grouped splits, training-only fitting, VIF singular fallback and rejected convergence failures; all cached inner/outer grouping and held-out predictions checked |
| Reporting safeguards | Counts calculated from curated data; model/report provenance checked; proposed, retained and active inputs separated |
| Metrics and interpretation | 65 independent metric comparisons; all seven family deltas checked; SHAP reconstruction error below 1e-7 |
| Presentation and notes | 24 slides, three substantive methodology slides; the fourteen updated slides rendered and inspected; every new number on them traced to the report tables or the input files; SPEAKER_NOTES.md generated from the deck's notes |
| Design preservation | The 10 slides the analysis does not touch are identical to the presenter's deck, notes included (canonical XML); updated slides use the deck's own layout, fonts, colours and native tables |
| Clean execution and portability | The notebook executes without cell errors from a fresh extraction of this archive, reusing the saved fits; every extracted file matches DELIVERY_MANIFEST.json |
| Protect checkpoints | Original notebook, the presenter's decks, requirements and earlier plan entries unchanged |

The notes contain 1,913 words, approximately 14.7 minutes at 130 words/minute. Pause and rehearsal time are additional. Slides were checked through LibreOffice rendering, not by opening Microsoft PowerPoint.

## Feedback and unresolved limitations

1. **Independent validation matters most.** ECD1 inclusion and the broader design were informed by this dataset. Position-grouped nested CV prevents computational leakage but does not undo human adaptation. The work remains exploratory.
2. **Confirm provenance before a stronger biological interpretation.** Verify the original gnomAD benign-selection criteria, source overlap/precedence and descriptor generators/sign conventions. HP:7.00 and related shorthand should not be given a more specific biological story without that information. The CSV's “Cornelis et al., 2022” source label remains distinct from the published 2023 compendium citation pending clarification.
3. **Treat uncertainty according to its construction.** Fold SD is descriptive, not a confidence interval. Conditional position bootstraps hold fitted predictions fixed and exclude refitting/selection uncertainty. SHAP follows the fitted coefficients and training background; it is not independent confirmation or a causal explanation. Family removals allow replacement inputs and repeat a finite search, so positive deltas do not establish that a family is harmful.
4. **Generalisation is limited.** Only 28 AM-only positions are available, neighbouring residues can remain dependent and all variants come from one protein. Balanced weights do not produce established clinical probabilities. Tool comparisons depend on supplied reference labels and population-data overlap.
5. **Optional presentation refinement.** The repeated disagreement matrix on slides 8–9 could be condensed if rehearsal needs more time. It was retained to preserve the requested 24-slide structure and existing design. The supervisor's paper informed the explanatory progression; its different scientific selection/validation settings were not substituted into this analysis.

## Change log — private review

- Reorganised the compact analysis into a detailed, executable A–I notebook with visible scientific functions, settings and family definitions.
- Added deterministic provenance checks and a documented class-name adapter for trusted completed fits; retained meaningful boundary/failure tests and a separate full-reproduction option.
- Removed private baseline/version comparisons from reviewer-facing notebook results and audience slides/notes. They remain in a separate private comparison document.
- Updated model comparison, selection stability, raw-tool ROC/PR, SHAP interpretation, all family removals, ECD1 and conclusions from checked outputs; corrected source-count denominators and a background citation year.
- Kept the original files and frozen fitted settings intact. No favourable seed, larger search budget or additional fitting was introduced for this reorganisation.

Detailed execution and validation records are retained privately in the working project. They are not required to understand the scientific analysis.

- Restored the original title and its formatting, then restored the original native source table on slide 5, including its PowerPoint style reference. Only the verified non-COSMIC total label and counts were changed in that table. Scientific results remain unchanged.
- Replaced the presentation with `ABCA4_AMvsESM_Matthew_revised_hbfs.pptx`, built on the presenter's own deck: ten slides updated from the report tables, two corrected to state the AlphaMissense call rule exactly, two updated to cite Lindquist et al. by its 2026 issue, and 10 slides unchanged from the presenter's deck. The notebook's explanations were reorganised to follow the paper's order, with methods explained before results; its code cells and saved outputs are unchanged.
