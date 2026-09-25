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
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

import abca4_core as core

# The recomputed primary bootstrap must reproduce the fingerprint, so the comparison below is
# against the headline result rather than a near-copy of it. The tolerance is the gate's own,
# read from the core: a private copy of it here went stale when the gate was widened.
MEAN_TOLERANCE = core.BOOTSTRAP_MEAN_TOLERANCE


def fmt(r: pd.Series) -> str:
    """mean [95% interval], starred when the interval excludes zero."""
    return (f"{r['mean']:+.3f} [{r['CI_2.5%']:+.3f},{r['CI_97.5%']:+.3f}]"
            f"{'*' if r['excludes_0'] else ' '}")


def report() -> int:
    cohorts = core.build_cohorts(core.load_inputs())
    cohort, counts = cohorts["selection"], cohorts["counts"]
    features = list(core.select_features(cohort)["primary"])
    am_pos = counts["primary_am_positions"]          # the count EPV is defined on, from the core
    print("Pre-registered sensitivities 3 and 4: small-sample robustness\n")
    print(f"  cohort   : {len(cohort)} variants, {counts['primary_am_direction']} AM-direction at "
          f"{am_pos} positions -> EPV {am_pos / len(features):.1f} with {len(features)} features")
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
        if "chosen_C" in cv:                  # Firth's CV has no C, so no chosen_C entry
            tally = dict(sorted(Counter(float(c) for c in cv["chosen_C"]).items()))
            extra = f"   C chosen by outer fold: {tally}"
        else:
            extra = "   no C to choose"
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
    tested = core.confirmed_signs(prim)
    if not tested:
        print("  The primary confirms no feature, so the rule has nothing to test.")
        print("  Sections 1-3 are descriptive.")
    for f, want in tested.items():
        # "Sign" is the sign of the bootstrap mean, the estimate every verdict in this project
        # uses; the whole-cohort fits in section 2 are checked against it below.
        # SURVIVES is the project's CONFIRMED verdict under both sensitivities; REVERSED looks
        # at the sign alone, interval or not, so it cannot reuse the verdict.
        if any(np.sign(b.loc[f, "mean"]) != want for b in (shr, fir)):
            outcome = "REVERSED"
        elif all(core.verdicts(b)[f] == "CONFIRMED" for b in (shr, fir)):
            outcome = "SURVIVES"
        else:
            outcome = "ATTENUATED"
        print(f"  {f:<18} restricted C {fmt(shr.loc[f])}   Firth {fmt(fir.loc[f])}   -> {outcome}")
    if tested:
        print("\n  Declared rule, per confirmed feature: SURVIVES if the sign holds and the interval")
        print("  excludes zero under both; ATTENUATED if the sign holds but either interval spans")
        print("  zero; REVERSED if either estimate changes sign.")

    estimates = [prim_point, shr_point, fir_point, prim["mean"], shr["mean"], fir["mean"]]
    disagree = [f for f in features if len({np.sign(e[f]) for e in estimates}) > 1]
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
