# Full primary-search reproducibility execution plan

Status: prepared, not executed. This work is distinct from the successful saved-fit report check and the newly fitted one-feature block experiment.

## Target

Re-execute the original primary 148-candidate nested subset/penalty procedure in Python 3.12.11 with the repository's pinned packages, fixed source/input hashes, seed, folds, candidate definitions, preprocessing and search budget. No threshold or feature changes, seed rescue, selection of a replacement primary procedure, or outcome-based budget changes are allowed.

The combined notebook's existing `reproduce_all()` entry point fits the primary and supporting family-ablation caches and the final-cohort model. It is a substantially broader job than loading those caches. Calling it without understanding that scope is not a bounded verification check.

## Execution requirements

- Use a fresh isolated checkout of the scientific source and a separate results destination. Preserve every historical cache, manifest, notebook and report.
- Validate the original 237-variant/190-position/40-positive identity, source AST, candidate families and input hashes before fitting.
- Identify the target cache set explicitly: the original full reproduction includes supporting ablations, not just the primary outer fits. Record hardware/BLAS, threads, package versions and the exact entry point.
- Determine a time/resource budget from existing job logs or an explicitly designated implementation-only timing pilot before starting the complete job. Retain incomplete/failed fold logs and checkpoints if the limit is reached; never call a partial refit complete or reduce the scientific search budget to fit the allocation.
- Complete all intended outer fits and final fit, regenerate the model manifests and reports, and compare fold membership, selected/retained features, hyperparameters, convergence/failure traces, OOF probabilities and all primary metrics with the original run.
- Distinguish exact agreement from tolerance-based numerical agreement; state tolerances before the comparison and retain raw differences. A completed run does not automatically demonstrate exact cache-byte reproducibility across hardware.
- Report any discrepancy, including search-path divergence, rather than retaining only a run matching the original. Updating the manuscript requires review of the full result, not replacing the original reports silently.

This plan does not rerun primary selection under neighbouring-residue blocks or every sensitivity threshold. Those are new validation experiments requiring their own dated design and resources. No full-search-refit result is claimed by this document.
