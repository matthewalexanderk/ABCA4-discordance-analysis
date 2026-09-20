# Working in this repository

A masters research project modelling the **direction** of disagreement between two
variant-effect predictors, AlphaMissense and ESM1b, on ABCA4 missense variants. When the two
tools disagree about a variant, which one does the biophysics side with, and what predicts that?

Read this before proposing any change.

## The reproducibility contract

`reference_fingerprint.json` locks 36 headline numbers. `test_equivalence.py` recomputes them
and exits non-zero if any moves. **Every change is number-neutral unless it is deliberately
not**, and a change that moves a number must update the reference in the same commit so the
diff records both.

```
python test_equivalence.py            # structural, ~1 min
python test_equivalence.py --full     # with bootstrap and permutation, ~3 min
python test_equivalence.py --notebooks  # all three editions agree
```

Run the gate before claiming a change is safe. Do not reason about whether a change is
number-neutral when you can measure it.

## Architecture

`abca4_core.py` holds every analytical function. Three notebook editions import from it:
publication, teaching, and beginner. They differ only in narration.

**The `.ipynb` files are generated from the `.py` files by jupytext.** Edit the `.py`. Anything
written directly into a notebook is destroyed on the next regeneration.

```
jupytext --to notebook --set-kernel abca4 -o NAME.ipynb NAME.py
```

## Traps

**`EXCLUDED_SOURCES` matches literal strings in the data, not citations.** It contains
`"Cornelis et al., 2022"`. The paper is Cornelis et al. **2023**, *Human Mutation*. These are
not inconsistent and must not be harmonised: the string is the value in the dataset's `Source`
column, and changing it silently stops the filter removing 506 rows. Flag any proposal to
"fix" this as a defect.

**The dataset is fixed.** The variant feature table was curated by the project supervisor. Do
not propose adding, removing, reweighting or re-deriving variants, or substituting another
data source.

**Thresholds are published cutoffs, not tuning parameters.** AlphaMissense ≥ 0.564,
ESM1b ≤ −7.5. They are fixed by the source papers and are not to be optimised.

**`penalty="l2"` is removed in scikit-learn 1.10.** This codebase uses `l1_ratio=0`, which is
equivalent and not deprecated. Do not "modernise" it back.

## Reviewing this code

Two external reviews have already run. Roughly two thirds of what they produced was not
actionable, in three recurring ways. Avoid all three:

1. **Reporting a hazard without checking whether it fired.** A bare `except` or a merge
   without `validate=` is worth knowing about, but the data is in the repo — check whether
   duplicates or failures actually occur before calling it a defect. They did not.
2. **Restating a documented limitation.** If the evidence for a finding is the file where the
   limitation is disclosed, the disclosure is working. Not a finding.
3. **Pattern-matching on consistency.** See the Cornelis trap above.

Say when you cannot verify something from this repository, and stop there. Do not supply
outside knowledge about ABCA4 or these predictors as if it were checked.

## Conventions

British spelling in prose. Comments explain **why**, not what. The teaching editions are
written for a reader with no coding, stats or biology background — keep that register if you
touch their narration.
