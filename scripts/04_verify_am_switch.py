#!/usr/bin/env python3
"""Check the AlphaMissense source switch against the rule written before it was made.

analysis_plan.md, "AlphaMissense source changed — 2026-09-28", commits three checks that must
pass before the new reference fingerprint is written:

1. The `selection` and `with_gnomad` cohort frames are exactly equal under the old and new
   AlphaMissense files at ESM1b cutoffs of -7.5, -8.0, -8.5 and -9.0.
2. At -7.0 the only difference is M1L and M1V.
3. A full fingerprint on the new file differs from the current reference only in the five
   listed counts and the circularity fields. Any excludes-zero flag that changes is printed.

The old file is no longer in the working tree, so it is read from git history. Run from the
repository root:

    python scripts/04_verify_am_switch.py          # checks 1 and 2, under a minute
    python scripts/04_verify_am_switch.py --full   # adds check 3 (bootstrap and permutation), ~4 min
"""

from __future__ import annotations

import argparse
import io
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
from pandas.testing import assert_frame_equal

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import abca4_core as core                     # noqa: E402
import test_equivalence as gate               # noqa: E402

OLD_COMMIT = "c5ae641"                        # last commit that tracked the search export
OLD_FILE = "AlphaMissense-Search-P78363.tsv"
EXPECTED_COUNT_CHANGES = {                    # from the plan entry: field -> (before, after)
    "counts.dual_scored": (3911, 3915),
    "counts.after_source_exclusion": (3456, 3460),
    "counts.analysis_cohort": (2644, 2648),
    "counts.discordant": (739, 740),
    "counts.ambiguous_band": (262, 263),
}


def old_inputs() -> dict[str, pd.DataFrame]:
    """The three inputs with the old AlphaMissense file, reshaped to the new file's columns.

    Only the key and the score are used downstream, so rebuilding those two columns the way the
    old loader did is enough for build_cohorts to treat both files identically.
    """
    text = subprocess.run(["git", "show", f"{OLD_COMMIT}:{OLD_FILE}"], cwd=ROOT,
                          check=True, capture_output=True, text=True).stdout
    am = pd.read_csv(io.StringIO(text), sep="\t")
    am.columns = [c.lstrip("# ").strip() for c in am.columns]   # its header line began with '#'
    am["protein_variant"] = am["a.a.1"] + am["position"].astype(str) + am["a.a.2"]
    am = am.rename(columns={"pathogenicity score": "am_pathogenicity"})
    raw = core.load_inputs(ROOT)
    raw["am"] = am[["protein_variant", "am_pathogenicity"]]
    return raw


def cohorts_at(raw: dict, threshold: float) -> dict:
    # The same override sensitivity_esm_threshold.py uses, restored whatever happens.
    original = core.ESM_PATHOGENIC
    try:
        core.ESM_PATHOGENIC = threshold
        return core.build_cohorts(raw)
    finally:
        core.ESM_PATHOGENIC = original


def check_frames() -> list[str]:
    old_raw, new_raw = old_inputs(), core.load_inputs(ROOT)
    problems = []
    for t in (-7.5, -8.0, -8.5, -9.0):
        old, new = cohorts_at(old_raw, t), cohorts_at(new_raw, t)
        for arm in ("selection", "with_gnomad"):
            try:
                # check_exact: equal to the bit, index and column order included.
                assert_frame_equal(old[arm], new[arm], check_exact=True)
                print(f"  {t:>5}  {arm:<12} identical ({len(new[arm])} rows)")
            except AssertionError as e:
                problems.append(f"{t} {arm}: {str(e).splitlines()[0]}")
    old, new = cohorts_at(old_raw, -7.0), cohorts_at(new_raw, -7.0)
    for arm in ("selection", "with_gnomad"):
        added = sorted(set(new[arm]["key"]) - set(old[arm]["key"]))
        lost = sorted(set(old[arm]["key"]) - set(new[arm]["key"]))
        print(f"   -7.0  {arm:<12} {len(old[arm])} -> {len(new[arm])}, added {added}, lost {lost}")
        if added != ["M1L", "M1V"] or lost:
            problems.append(f"-7.0 {arm}: added {added}, lost {lost}; expected only M1L, M1V")
    return problems


def check_fingerprint() -> list[str]:
    reference = json.loads((ROOT / "reference_fingerprint.json").read_text())
    reference.pop("_provenance", None)
    actual = core.results_fingerprint(ROOT, full=True)
    before, after = gate.flatten(reference), gate.flatten(actual)
    problems = []
    for key in sorted(set(before) | set(after)):
        b, a = before.get(key), after.get(key)
        tol = gate.tolerance_for(key)
        same = (b == a) or (isinstance(b, float) and isinstance(a, float) and abs(a - b) <= tol)
        if same:
            continue
        if key in EXPECTED_COUNT_CHANGES:
            if (b, a) != EXPECTED_COUNT_CHANGES[key]:
                problems.append(f"{key}: {b} -> {a}, expected {EXPECTED_COUNT_CHANGES[key]}")
            else:
                print(f"  expected  {key}: {b} -> {a}")
        elif key.startswith("circularity"):
            flag = "   <- excludes-zero flag changed" if isinstance(b, bool) else ""
            print(f"  allowed   {key}: {b} -> {a}{flag}")
        else:
            problems.append(f"{key}: {b} -> {a} (not allowed to change)")
    # A listed count that did not move at all never reaches the loop above, so check it here.
    problems += [f"{k}: stayed at {before.get(k)}, expected {v[1]}"
                 for k, v in EXPECTED_COUNT_CHANGES.items() if before.get(k) == after.get(k)]
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--full", action="store_true", help="also compare the full fingerprint")
    args = ap.parse_args()
    print("Checks 1 and 2: cohort frames under the old and new AlphaMissense files")
    problems = check_frames()
    if args.full:
        print("\nCheck 3: full fingerprint against reference_fingerprint.json")
        problems += check_fingerprint()
    if problems:
        print("\nSTOP. The switch does not meet the rule in analysis_plan.md:")
        print("\n".join("  " + p for p in problems))
        return 1
    print("\nPASS. Every difference is one the plan entry listed in advance.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
