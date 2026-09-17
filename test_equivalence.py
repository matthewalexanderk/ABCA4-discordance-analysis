#!/usr/bin/env python3
"""Acceptance test: does the analysis still produce the numbers it is supposed to?

This is a verification gate, not a sanity check. It compares a machine-readable fingerprint
of headline results against a locked reference and **exits non-zero on any mismatch**, so a
divergence stops a pipeline rather than relying on someone noticing.

It guards against three failure modes that are otherwise silent:

  1. Code drift          - a refactor changes a number without anyone intending it
  2. Environment drift   - a different library version changes a result
  3. Notebook divergence - the two editions stop agreeing with each other

Usage
-----
    python test_equivalence.py                 # fast structural check (~1 min)
    python test_equivalence.py --full          # includes bootstrap + permutation (~20 min)
    python test_equivalence.py --update        # regenerate the reference (use deliberately)
    python test_equivalence.py --notebooks     # also compare fingerprints emitted by notebooks

Exit codes
----------
    0  all compared fields match
    1  at least one mismatch, or the reference is missing
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

REFERENCE = Path("reference_fingerprint.json")

# Floating-point fields are compared to this absolute tolerance. Everything else must match
# exactly. The tolerance exists for cross-platform arithmetic, not to excuse real drift.
TOLERANCE = 1e-6


def flatten(d: dict, prefix: str = "") -> dict:
    """Turn a nested fingerprint into flat dotted keys, so mismatches can be named precisely."""
    out = {}
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(flatten(v, f"{key}."))
        elif isinstance(v, list):
            out[key] = tuple(v)
        else:
            out[key] = v
    return out


def compare(expected: dict, actual: dict) -> list[str]:
    """Return a list of human-readable mismatches. Empty list means equivalent."""
    exp, act = flatten(expected), flatten(actual)
    problems = []

    for key in sorted(set(exp) | set(act)):
        if key not in act:
            problems.append(f"MISSING   {key}: reference has {exp[key]!r}, result has nothing")
            continue
        if key not in exp:
            problems.append(f"NEW       {key}: result has {act[key]!r}, not in reference")
            continue
        e, a = exp[key], act[key]
        if isinstance(e, float) and isinstance(a, (int, float)):
            if abs(e - a) > TOLERANCE:
                problems.append(f"DIFFERS   {key}: expected {e!r}, got {a!r}  (delta {a - e:+.3g})")
        elif e != a:
            problems.append(f"DIFFERS   {key}: expected {e!r}, got {a!r}")
    return problems


def notebook_fingerprints() -> dict[str, dict]:
    """Extract fingerprints emitted by executed notebooks.

    A notebook participates by printing a line `FINGERPRINT_JSON:` followed by the JSON.
    Notebooks that do not emit one are reported as skipped rather than failing.
    """
    found = {}
    for nb_path in sorted(Path(".").glob("*.ipynb")):
        try:
            nb = json.loads(nb_path.read_text())
        except Exception as exc:
            print(f"  ! could not read {nb_path.name}: {exc}")
            continue
        for cell in nb.get("cells", []):
            for out in cell.get("outputs", []):
                text = "".join(out.get("text", []))
                if "FINGERPRINT_JSON:" in text:
                    blob = text.split("FINGERPRINT_JSON:", 1)[1].strip()
                    try:
                        found[nb_path.name] = json.loads(blob)
                    except json.JSONDecodeError as exc:
                        print(f"  ! {nb_path.name} emitted malformed JSON: {exc}")
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--full", action="store_true",
                    help="include bootstrap and permutation (slow, ~20 min)")
    ap.add_argument("--update", action="store_true",
                    help="overwrite the reference with current results")
    ap.add_argument("--notebooks", action="store_true",
                    help="also compare fingerprints emitted by executed notebooks")
    args = ap.parse_args()

    import abca4_core as core

    mode = "FULL (with bootstrap and permutation)" if args.full else "STRUCTURAL (fast)"
    print(f"Computing fingerprint — {mode}\n")
    actual = core.results_fingerprint(".", full=args.full)

    if args.update:
        REFERENCE.write_text(json.dumps(actual, indent=2, sort_keys=True) + "\n")
        print(f"Reference written to {REFERENCE} ({len(flatten(actual))} fields).")
        print("\n  Only do this when a change to the numbers is INTENDED. Commit the")
        print("  reference alongside the change that caused it, so the diff records both.")
        return 0

    if not REFERENCE.exists():
        print(f"FAIL: {REFERENCE} not found. Create it with --update once results are trusted.")
        return 1

    expected = json.loads(REFERENCE.read_text())

    # When running the fast path against a full reference, compare only shared fields.
    if not args.full:
        shared = set(flatten(expected)) & set(flatten(actual))
        exp_f, act_f = flatten(expected), flatten(actual)
        expected = {k: exp_f[k] for k in shared}
        actual = {k: act_f[k] for k in shared}

    problems = compare(expected, actual)
    n_fields = len(flatten(actual))

    if problems:
        print(f"MISMATCH — {len(problems)} of {n_fields} fields differ from the reference:\n")
        for p in problems:
            print(f"  {p}")
        print("\nThe analysis no longer reproduces the recorded result. Either a change was")
        print("unintended, or the reference needs updating deliberately with --update.")
        return 1

    print(f"PASS — all {n_fields} fields match the reference.")

    if args.notebooks:
        print("\nChecking notebook-emitted fingerprints...")
        fps = notebook_fingerprints()
        if not fps:
            print("  (no notebook emitted a FINGERPRINT_JSON block — skipped)")
        else:
            failed = False
            for name, fp in fps.items():
                shared = set(flatten(fp)) & set(flatten(actual))
                a = {k: flatten(actual)[k] for k in shared}
                b = {k: flatten(fp)[k] for k in shared}
                probs = compare(a, b)
                if probs:
                    failed = True
                    print(f"  MISMATCH  {name} — {len(probs)} field(s) differ:")
                    for p in probs[:10]:
                        print(f"      {p}")
                else:
                    print(f"  OK        {name} ({len(shared)} shared fields)")
            if failed:
                print("\nTwo notebook editions disagree. They must produce identical numbers.")
                return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
