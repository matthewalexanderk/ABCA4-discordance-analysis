#!/usr/bin/env python3
"""Pre-registered sensitivity 1: does the result survive a change in the ESM1b threshold?

Declared in analysis_plan.md as sensitivity 4 and never run. The design — grid, exclusions,
fixed specification, decision rule, and a confound that limits what the test can show — was
written into analysis_plan.md and committed BEFORE this was executed. It is re-run unchanged on
the cohort redefined on 2026-09-24; the findings under test are whichever ones the primary
confirms, read from its bootstrap rather than typed in.

Why it matters: -7.5 was chosen as the intersection of the pathogenic and benign ESM1b
distributions on a cross-gene benchmark. On ABCA4 alone that intersection sits at -8.5, so
the published cutoff lies inside this protein's benign tail, and the class balance changes
substantially across the grid.

    python sensitivity_esm_threshold.py
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

import abca4_core as core

GRID = [-7.0, -7.5, -8.0, -8.5, -9.0]
PUBLISHED, ABCA4_SPECIFIC = -7.5, -8.5


def cohort_at(threshold: float) -> tuple[pd.DataFrame, dict]:
    """Rebuild the primary cohort with ESM1b thresholded at `threshold`.

    Mutates the module constant rather than reimplementing the filtering, so the cohort comes
    from exactly the same code path as the headline analysis.
    """
    original = core.ESM_PATHOGENIC
    try:
        core.ESM_PATHOGENIC = threshold
        co = core.build_cohorts(core.load_inputs())
        return co["selection"], dict(co["counts"])
    finally:
        core.ESM_PATHOGENIC = original


def report() -> int:
    base, _ = cohort_at(PUBLISHED)
    features = core.select_features(base)["primary"]
    print("Pre-registered sensitivity: ESM1b threshold\n")
    print(f"  feature set fixed on the published cohort, not re-selected per threshold:")
    print(f"    {list(features)}\n")

    rows, boots = [], {}
    for thr in GRID:
        c, _ = cohort_at(thr)
        y = (c["direction"] == "AM_direction")
        pos = c.loc[y, "position"].nunique()
        cv = core.nested_cv(c, features)
        # 1,000, matching the primary analysis, per the committed design. Not N_BOOT_ROBUST:
        # the project uses 500 for sensitivity runs, but the design here says 1,000.
        b = core.bootstrap_coefficients(c, features, n_boot=core.N_BOOT)
        boots[thr] = b
        rows.append({"threshold": thr, "n": len(c), "AM_dir": int(y.sum()),
                     "AM_positions": pos, "EPV": round(pos / len(features), 1),
                     "AUC": round(cv["mean"], 3),
                     # would selection have changed here? disclosure only, never a trigger
                     "same_features": list(core.select_features(c)["primary"]) == list(features)})
    flow = pd.DataFrame(rows)
    flow["anchor"] = ["published" if t == PUBLISHED else
                      "ABCA4-specific" if t == ABCA4_SPECIFIC else "" for t in flow.threshold]
    print("1. Cohort and performance at each threshold\n")
    print(flow.to_string(index=False), "\n")

    # The findings under test are the ones the primary confirms. -7.5 IS the primary cohort and
    # this is the headline bootstrap call, so these are the headline verdicts — read from the
    # result, because the cohort was redefined on 2026-09-24 after this was first written.
    tested = {f: core.PREDICTED_SIGN[f] for f, v in core.verdicts(boots[PUBLISHED]).items()
              if v == "CONFIRMED"}
    print(f"2. Coefficients — the findings the primary confirms: {list(tested) or 'none'}\n")
    verdicts = {f: [] for f in tested}
    if tested:
        print(f"  {'threshold':>10}  " + "  ".join(f"{f:>34}" for f in tested))
        for thr in GRID:
            b = boots[thr]
            cells = []
            for f in tested:
                r = b.loc[f]
                held = (np.sign(r["mean"]) == tested[f]) and bool(r["excludes_0"])
                verdicts[f].append(held)
                cells.append(f"{r['mean']:+.3f} [{r['CI_2.5%']:+.3f},{r['CI_97.5%']:+.3f}] "
                              f"{'HOLDS' if held else 'fails'}")
            print(f"  {thr:>10.1f}  " + "  ".join(f"{c:>34}" for c in cells))

    print("\n3. All five features, sign and significance\n")
    grid_tbl = pd.DataFrame(
        {thr: {f: f"{boots[thr].loc[f,'mean']:+.3f}"
                  f"{'*' if boots[thr].loc[f,'excludes_0'] else ' '}" for f in features}
         for thr in GRID})
    print(grid_tbl.to_string(), "\n  (* = bootstrap CI excludes zero)\n")

    print("4. The confound, measured: how far the cohort moves along each feature\n")
    ref = cohort_at(PUBLISHED)[0]
    for f in features:
        v0 = pd.to_numeric(ref[f], errors="coerce")
        shifts = []
        for thr in GRID:
            v = pd.to_numeric(cohort_at(thr)[0][f], errors="coerce")
            shifts.append((v.mean() - v0.mean()) / v0.std())
        print(f"  {f:<20} " + "  ".join(f"{s:+.2f}" for s in shifts) + "   SD from the -7.5 cohort")

    print("\n5. Verdict against the rule declared before running\n")
    if not tested:
        print("  The primary confirms no feature, so the rule has nothing to test.")
        print("  Sections 1, 3 and 4 are descriptive.")
        print("  RESULT: no confirmed finding to test")
        return 0
    allheld = True
    for f, v in verdicts.items():
        ok = all(v)
        allheld &= ok
        print(f"  {f:<20} holds at {sum(v)}/{len(v)} thresholds   "
              f"{'SURVIVES' if ok else 'DOES NOT SURVIVE'}")
    print(f"\n  Declared rule: every confirmed sign holds, CI excluding zero, at all five thresholds.")
    print(f"  RESULT: {'the confirmed findings survive' if allheld else 'the rule is not met'}")
    return 0


def main() -> int:
    return report()


if __name__ == "__main__":
    sys.exit(main())
