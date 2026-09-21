# Working in this repository

A masters research project modelling the **direction** of disagreement between two
variant-effect predictors, AlphaMissense and ESM1b, on ABCA4 missense variants. When the two
tools disagree about a variant, which one called it pathogenic, and what predicts that?

Read this before changing anything, and before summarising the project to anyone.

## The one fact most often got wrong

Reproduction is **not bit-perfect across platforms**, and saying so inverts the project's
main reproducibility finding. A CI run on Linux/OpenBLAS against a reference recorded on
macOS/Accelerate **failed**: five of 36 fields differed, all `bootstrap_mean`, by up to
1.2e-5. Everything deterministic matched exactly. The tolerance is therefore `1e-6`, with
`1e-4` for `bootstrap_mean` alone, and the honest claim is:

> identical on both platforms for every deterministic field and every confidence-interval
> verdict; bootstrap means agree to 1.2e-5.

It is bit-identical on the recorded platform only.

## Before you change anything

```bash
python test_equivalence.py          # structural, ~1 min
python test_equivalence.py --full   # + bootstrap and permutation, ~3 min
```

Run it **before and after**. `reference_fingerprint.json` locks 52 numbers; a change that
moves one and is not intended is a bug. If a change is intended, the reference is updated in
the same commit so the diff records both.

The gate also checks two things beyond the numbers: hardcoded values in
`figures/figure_descriptions.json` against the fingerprint, and the parameters declared in
`analysis_plan.md` against the constants in `abca4_core.py`. If you change a constant, change
its declaration too, or the gate fails.

## Coordination — read this first

Another agent (Claude Code) works in this same tree, and notebook executions here run for
**25 to 50 minutes** each.

* **Do not edit any `.py` or `.ipynb` while a `jupytext` or `nbconvert` process is running.**
  Check with `pgrep -af nbconvert`. Editing mid-run corrupts the output silently — the
  notebook completes, looks fine, and no longer corresponds to its source.
* **Do not commit or push without being asked.** Say what you would commit and wait.
* **Prefer reading to writing.** The highest-value use of a second agent here is independent
  review, not parallel editing.

## Architecture

`abca4_core.py` holds every analytical function. Three notebook editions import from it:
publication, teaching, beginner. They differ only in narration.

**The `.ipynb` files are generated from the `.py` files by jupytext.** Edit the `.py`.
Anything written directly into a notebook is destroyed on the next regeneration.

```bash
jupytext --to notebook --set-kernel abca4 -o NAME.ipynb NAME.py
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=abca4 NAME.ipynb
```

## Traps

**`EXCLUDED_SOURCES` matches literal strings in the data, not citations.** It contains
`"Cornelis et al., 2022"`. The paper is Cornelis et al. **2023**. These are not inconsistent
and must not be harmonised — the string is the value in the dataset's `Source` column, and
changing it silently stops the filter removing 506 rows.

**The dataset is fixed.** The feature table was curated by the project supervisor. Do not
propose adding, removing, reweighting or re-deriving variants.

**Thresholds are published cutoffs, not tuning parameters.** AlphaMissense ≥ 0.564,
ESM1b ≤ −7.5. Fixed by the source papers.

**`penalty="l2"` was removed in scikit-learn 1.10.** This codebase uses `l1_ratio=0`, which
is equivalent. Do not "modernise" it back.

**Confirmatory and exploratory are kept apart deliberately.** The pre-registered plan, its
original TBDs and a superseded (wrong) sign table are all preserved uncorrected, with
corrections recorded beside them. Do not tidy these into agreement — the record of what was
predicted in advance is the point.

## Reviewing this code

Several external reviews have run. Most of what they produced was not actionable, in three
recurring ways. Avoid all three:

1. **Reporting a hazard without checking whether it fired.** A bare `except`, a merge without
   `validate=` — the data is here, so check whether the failure actually occurs. Repeatedly,
   it did not.
2. **Restating a documented limitation.** If the evidence for a finding is the file where the
   limitation is disclosed, the disclosure is working.
3. **Asserting things about the data without computing them.** One tool stated "7 of the 9
   hypomorphic variants fall in the ESM-direction cohort". There are five, and three do.

Name the command that produced any claim you make about the numbers. If there isn't one, say
you are inferring.

## Conventions

British spelling in prose. Comments explain **why**. The teaching editions assume no coding,
statistics or biology background — keep that register if you touch their narration.
