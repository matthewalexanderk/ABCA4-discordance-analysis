#!/usr/bin/env python3
"""Pre-registered sensitivity 2: does swapping the group-5 representative move the result?

The plan claimed this was reported when it had never been run. Design committed in cbde20a
before execution.

Group 5 has no valid predicted sign, so this tests nothing about group 5. It is a robustness
check on the other four features: `Envision_deltavolume` is the FIRST preference for the
group and was displaced only by falling marginally above the 5.0 VIF cutoff. If the confirmed
coefficients are indifferent to which Envision delta occupies the slot, that marginal call
did not determine the result.

Re-run unchanged on the cohort redefined on 2026-09-24. The findings under test are whichever
ones the primary confirms, read from its bootstrap rather than typed in.

    python sensitivity_envision_substitution.py
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

import abca4_core as core

SWAP_OUT, SWAP_IN = "Envision_deltaPI", "Envision_deltavolume"


def report() -> int:
    cohort = core.build_cohorts(core.load_inputs())["selection"]
    primary = list(core.select_features(cohort)["primary"])
    # If selection ever picks a different group-5 representative, the swap below would replace
    # nothing, fit the same model twice, and report that the findings "survive" a test that
    # never ran.
    assert SWAP_OUT in primary, \
        f"{SWAP_OUT} is not a selected primary feature {primary}: the substitution would be a no-op"
    assert SWAP_IN not in primary, \
        f"{SWAP_IN} is already a primary feature {primary}: the substitution would duplicate it"
    substituted = [SWAP_IN if f == SWAP_OUT else f for f in primary]
    shared = [f for f in primary if f != SWAP_OUT]

    a = pd.to_numeric(cohort[SWAP_OUT], errors="coerce")
    b = pd.to_numeric(cohort[SWAP_IN], errors="coerce")
    print("Pre-registered sensitivity 2: group-5 representative substituted\n")
    print(f"  out : {SWAP_OUT}")
    print(f"  in  : {SWAP_IN}")
    print(f"  correlation between them: {a.corr(b):+.3f}\n")

    out = {}
    for label, feats in [("primary", primary), ("substituted", substituted)]:
        cv = core.nested_cv(cohort, feats)
        boot = core.bootstrap_coefficients(cohort, feats, n_boot=core.N_BOOT)
        out[label] = {"cv": cv, "boot": boot}
        print(f"  {label:<12} ROC-AUC {cv['mean']:.3f} +/- {cv['sd']:.3f}")

    print("\n1. The four shared features — do they move?\n")
    pb, sb = out["primary"]["boot"], out["substituted"]["boot"]
    fmt = lambda r: f"{r['mean']:+.3f} [{r['CI_2.5%']:+.3f},{r['CI_97.5%']:+.3f}]"
    print(f"  {'feature':<20} {'primary':>26} {'substituted':>26} {'shift':>8}")
    for f in shared:
        r1, r2 = pb.loc[f], sb.loc[f]
        print(f"  {f:<20} {fmt(r1):>26} {fmt(r2):>26} {r2['mean'] - r1['mean']:>+8.3f}")

    print("\n2. The group-5 slot itself — descriptive, tests nothing\n")
    for lab, bt, f in [("primary", pb, SWAP_OUT), ("substituted", sb, SWAP_IN)]:
        r = bt.loc[f]
        print(f"  {lab:<12} {f:<22} {r['mean']:+.3f} "
              f"[{r['CI_2.5%']:+.3f},{r['CI_97.5%']:+.3f}] "
              f"{'excludes 0' if r['excludes_0'] else 'spans 0'}")

    print("\n3. Verdict against the rule declared before running\n")
    # The findings under test are the ones the primary confirms, read from the primary bootstrap
    # just computed — the cohort was redefined on 2026-09-24 after this was first written.
    tested = {f: core.PREDICTED_SIGN[f] for f, v in core.verdicts(pb).items() if v == "CONFIRMED"}
    if not tested:
        print("  The primary confirms no feature, so the rule has nothing to test.")
        print("  Sections 1 and 2 are descriptive.")
        print("  RESULT: no confirmed finding to test")
        return 0
    allheld = True
    for f, want in tested.items():
        r = sb.loc[f]
        held = (np.sign(r["mean"]) == want) and bool(r["excludes_0"])
        allheld &= held
        print(f"  {f:<20} {r['mean']:+.3f} [{r['CI_2.5%']:+.3f},{r['CI_97.5%']:+.3f}]   "
              f"{'HOLDS' if held else 'FAILS'}")
    print(f"\n  Declared rule: every confirmed sign holds, interval excluding zero,")
    print(f"  under the substitution.")
    print(f"  RESULT: {'the confirmed findings survive the substitution' if allheld else 'the rule is not met'}")
    return 0


def main() -> int:
    return report()


if __name__ == "__main__":
    sys.exit(main())
