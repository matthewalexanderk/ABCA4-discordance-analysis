# Combined notebook: saved-fit reproduction

Verified on 16 October 2026 using Python 3.12.11 and the pinned analysis requirements.

- Source execution commit: `99e45c9dbc7a472f0121eb4e4befd0133cd3d79b`.
- [Successful GitHub Actions run](https://github.com/matthewalexanderk/ABCA4-discordance-analysis/actions/runs/38856662325).
- All 36 code cells executed successfully.
- All 21 regenerated CSV tables matched their frozen counterparts byte for byte: 16 modelling tables and 5 descriptive ECD1 tables.
- No tracked source files changed during execution.
- Mean outer-fold ROC-AUC: 0.8670352564102565; fold SD: 0.0833570284590936.
- Pooled average precision: 0.5354548710659428; MCC: 0.5926861651887413.

The executed notebook and machine-readable verification summary are preserved here. The run also produced the report plots and a downloadable workflow artifact. The comparison checks CSV values and byte hashes; it does not establish byte-identical PDF/PNG rendering. The manuscript figures were redrawn from the corresponding saved aggregate tables.

## Scope and limits

This verifies complete notebook execution from the existing frozen fitted models, including their cache and input checks, report generation, and the descriptive ECD1 follow-up. Model selection and model fitting were not repeated from scratch. This is not independent validation of the biological finding and does not remove the exploratory design limitations.

The executed notebook preserves the manuscript text at the source execution commit, including its then-current preparation statement that execution had not yet occurred. This record supersedes that execution-status statement; the manuscript should be updated in the later revision stage. Original analysis notebooks, inputs, fits and reports remain unchanged.

## Reproduce

In a fresh repository checkout with Python 3.12.11:

```bash
python -m pip install -r requirements.txt
python -m ipykernel install --user --name abca4-repro
python verification/verify_combined.py
```

The verifier requires that `report_combined/` does not already exist. It writes regenerated reports there and execution evidence to `verification_output/`, without refitting models.
