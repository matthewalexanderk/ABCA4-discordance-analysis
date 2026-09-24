#!/usr/bin/env python3
"""Pre-registered sensitivities 3 and 4: do the confirmed signs survive at EPV 5.6?

The cohort redefined on 2026-09-24 leaves 28 AM-direction positions for five features. The
budget was kept rather than cut, because cutting it would have dropped a feature because of what
it showed, and two checks on small-sample distortion were committed beforehand instead
(analysis_plan.md, "Cohort redefinition — 2026-09-24", commit 096f6be):

  3. the primary specification with C restricted to C_GRID_SHRINK, strong shrinkage only;
  4. an unweighted Firth-penalised fit, which removes the first-order small-sample bias of
     maximum likelihood and needs no C at all.

All three bootstraps share RANDOM_STATE, so they refit the same 1,000 position resamples and
differ only in the estimator. Neither analysis replaces the primary or touches the fingerprint.

    python sensitivity_small_sample.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import abca4_core as core

# The recomputed primary bootstrap must reproduce the fingerprint, so the comparison below is
# against the headline result rather than a near-copy of it. 1e-4 is the gate's own tolerance
# for bootstrap means, which absorbs cross-platform BLAS drift and nothing larger.
MEAN_TOLERANCE = 1e-4


def fmt(r: pd.Series) -> str:
    """mean [95% interval], starred when the interval excludes zero."""
    return (f"{r['mean']:+.3f} [{r['CI_2.5%']:+.3f},{r['CI_97.5%']:+.3f}]"
            f"{'*' if r['excludes_0'] else ' '}")


def report() -> int:
    cohort = core.build_cohorts(core.load_inputs())["selection"]
    features = list(core.select_features(cohort)["primary"])
    am = cohort["direction"] == "AM_direction"
    am_pos = cohort.loc[am, "position"].nunique()
    print("Pre-registered sensitivities 3 and 4: small-sample robustness\n")
    print(f"  cohort   : {len(cohort)} variants, {int(am.sum())} AM-direction at {am_pos} "
          f"positions -> EPV {am_pos / len(features):.1f} with {len(features)} features")
    print(f"  features : {features}")
    print(f"  grids    : primary C in {core.C_GRID_EXTENDED}")
    print(f"             sensitivity 3 C in {core.C_GRID_SHRINK}")
    print(f"             sensitivity 4 (Firth) has no C\n")

    prim_cv = core.nested_cv(cohort, features)
    prim = core.bootstrap_coefficients(cohort, features, n_boot=core.N_BOOT)
    fp = json.loads(Path("reference_fingerprint.json").read_text())
    drift = {f: abs(float(prim.loc[f, "mean"]) - fp["bootstrap_mean"][f]) for f in features}
    assert max(drift.values()) <= MEAN_TOLERANCE, \
        f"the primary bootstrap does not reproduce the fingerprint's means: {drift}"

    shr_cv = core.nested_cv(cohort, features, c_grid=core.C_GRID_SHRINK)
    shr = core.bootstrap_coefficients(cohort, features, n_boot=core.N_BOOT,
                                      c_grid=core.C_GRID_SHRINK)
    fir_cv = core.firth_cv(cohort, features)
    fir = core.bootstrap_coefficients(cohort, features, n_boot=core.N_BOOT, estimator="firth")

    _, prim_C, prim_point = core.fit_final(cohort, features)
    _, shr_C, shr_point = core.fit_final(cohort, features, c_grid=core.C_GRID_SHRINK)
    X, y, _ = core.build_xy(cohort, features)
    firth_full = core.make_firth_pipeline().fit(X, y).named_steps["clf"]
    fir_point = pd.Series(firth_full.coef_[0], index=features)

    print("1. Discrimination — cross-validated ROC-AUC, the same outer split for all three\n")
    for label, cv in [("primary", prim_cv), ("restricted C (3)", shr_cv), ("Firth (4)", fir_cv)]:
        chosen = cv.get("chosen_C")
        counts = {float(k): int(n) for k, n in pd.Series(chosen).value_counts().sort_index().items()} \
            if chosen else {}
        extra = (f"   C chosen by outer fold: {counts}" if chosen else "   no C to choose")
        print(f"  {label:<18} {cv['mean']:.3f} +/- {cv['sd']:.3f}{extra}")

    print("\n2. Point estimates — one fit to the whole cohort\n")
    notes = [f"(C = {prim_C:g})", f"(C = {shr_C:g})", f"({firth_full.n_iter_} iter)"]
    print(f"  {'feature':<18} {'primary':>14} {'restricted C':>14} {'Firth':>10}")
    print(f"  {'':<18} {notes[0]:>14} {notes[1]:>14} {notes[2]:>10}")
    for f in features:
        print(f"  {f:<18} {prim_point[f]:>+14.3f} {shr_point[f]:>+14.3f} {fir_point[f]:>+10.3f}")

    print("\n3. Bootstrap — mean [95% interval], 1,000 position resamples, "
          "* = interval excludes zero\n")
    boots = {"primary": prim, "restricted C (3)": shr, "Firth (4)": fir}
    print(f"  {'feature':<18}" + "".join(f"{k:>28}" for k in boots))
    for f in features:
        print(f"  {f:<18}" + "".join(f"{fmt(b.loc[f]):>28}" for b in boots.values()))
    used = [f"{b.attrs['n_success']:,} of {core.N_BOOT:,}" for b in boots.values()]
    print(f"  {'resamples used':<18}" + "".join(f"{u:>28}" for u in used))

    print("\n4. Verdict against the rule declared before running\n")
    primary_verdicts = core.verdicts(prim)
    tested = {f: core.PREDICTED_SIGN[f] for f, v in primary_verdicts.items() if v == "CONFIRMED"}
    if not tested:
        print("  The primary confirms no feature, so the rule has nothing to test.")
        print("  Sections 1-3 are descriptive.")
    for f, want in tested.items():
        # "Sign" is the sign of the bootstrap mean, the estimate every verdict in this project
        # uses; the whole-cohort fits in section 2 are checked against it below.
        rows = [shr.loc[f], fir.loc[f]]
        if any(np.sign(r["mean"]) != want for r in rows):
            outcome = "REVERSED"
        elif all(bool(r["excludes_0"]) for r in rows):
            outcome = "SURVIVES"
        else:
            outcome = "ATTENUATED"
        print(f"  {f:<18} restricted C {fmt(shr.loc[f])}   Firth {fmt(fir.loc[f])}   -> {outcome}")
    if tested:
        print("\n  Declared rule, per confirmed feature: SURVIVES if the sign holds and the interval")
        print("  excludes zero under both; ATTENUATED if the sign holds but either interval spans")
        print("  zero; REVERSED if either estimate changes sign.")

    disagree = [f for f in features
                if len({np.sign(prim_point[f]), np.sign(shr_point[f]), np.sign(fir_point[f]),
                        np.sign(prim.loc[f, "mean"]), np.sign(shr.loc[f, "mean"]),
                        np.sign(fir.loc[f, "mean"])}) > 1]
    if disagree:
        print(f"\n  Estimates differ in sign across fits or bootstraps for: {disagree}")

    promoted = [f for f, v in primary_verdicts.items() if v != "CONFIRMED"
                and (bool(shr.loc[f, "excludes_0"]) or bool(fir.loc[f, "excludes_0"]))]
    if promoted:
        print("\n  Not confirmed in the primary, yet an interval excludes zero under a sensitivity.")
        print("  Reported descriptively: a sensitivity cannot promote a feature.")
        for f in promoted:
            print(f"    {f:<18} primary: {primary_verdicts[f]}")
    return 0


def main() -> int:
    return report()


if __name__ == "__main__":
    sys.exit(main())
