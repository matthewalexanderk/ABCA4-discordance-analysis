#!/usr/bin/env python3
"""Acceptance test: does the analysis still produce the numbers it is supposed to?

This is a verification gate, not a sanity check. It compares a machine-readable fingerprint
of headline results against a locked reference and **exits non-zero on any mismatch**, so a
divergence stops a pipeline rather than relying on someone noticing.

It guards against five failure modes that are otherwise silent:

  1. Code drift          - a refactor changes a number without anyone intending it
  2. Environment drift   - a different library version or platform changes a result
  3. Notebook divergence - the three editions stop agreeing with each other
  4. Parameter drift     - a constant in abca4_core.py no longer matches the value declared
                           in analysis_plan.md, or is not declared there at all
  5. Stale prose values  - a number hardcoded in figures/figure_descriptions.json no longer
                           matches the fingerprint

Usage
-----
    python test_equivalence.py                 # fast structural check (~1 min)
    python test_equivalence.py --full          # adds bootstrap, permutation, circularity (~3.5 min)
    python test_equivalence.py --update --full # regenerate the reference (use deliberately);
                                               # --full, or the full-only fields are dropped
    python test_equivalence.py --notebooks     # also compare fingerprints emitted by the notebooks

Exit codes
----------
    0  all compared fields match
    1  at least one mismatch, or the reference is missing
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import re
from datetime import datetime, timezone
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
# Except the one that matters. bootstrap_coefficients warns when it discards resamples; the
# reference was recorded with all 1,000 succeeding, so any discard means the intervals rest on
# something different and the run must fail rather than scroll past a suppressed warning.
warnings.filterwarnings("error", message=r"bootstrap: .* discarded", category=RuntimeWarning)

REFERENCE = Path("reference_fingerprint.json")
# The band-excluded cohort (131 without gnomAD, 477 with), the primary definition until
# 2026-09-28 and now a pre-declared comparison. Frozen when it was replaced: --update never
# writes it, so any change to how the old cohort computes fails here instead of drifting.
FROZEN_REFERENCE = Path("reference_fingerprint_band_excluded.json")

import abca4_core as _core     # after the warning filters above, so they apply to its imports

# Floating-point fields are compared to an absolute tolerance. Everything else must match
# exactly. The tolerance exists for cross-platform arithmetic, not to excuse real drift.
TOLERANCE = 1e-6

# One family of fields needs more room. A bootstrap mean aggregates 1,000 independently
# refitted models, each with C re-selected by an inner grid search, whereas a deterministic
# field does not drift at all. Measured between macOS/Accelerate and Linux/OpenBLAS:
#
#   superseded cohort (CI run 35523105269): largest discrepancy 1.2e-5, from lbfgs converging
#     fractionally differently under another BLAS.
#   redefined cohort, 2026-09-24 (CI run 36067967095): 1.9e-4, on DDmut_score. The inner
#     search scores C by ROC-AUC, which depends only on rankings, and with inner folds this
#     small different C values often rank identically: in 75 of 1,000 resamples the best C
#     ties exactly with another and in 4 more they differ by under 1e-12. A rounding difference
#     between platforms can break such a tie the other way, so a few resamples refit with a
#     different C.
#
# Every confidence-interval verdict in bootstrap_excludes_0 matched exactly both times, and
# those are compared exactly. 1e-3 absorbs the tie mechanism with headroom; it is still far
# below anything that would change a reported verdict or the second decimal of a coefficient.
# The value lives in abca4_core as BOOTSTRAP_MEAN_TOLERANCE, because sensitivity_small_sample.py
# makes the same comparison and a second copy here went stale once already.
#
# Keyed by the top-level fingerprint field. Raising TOLERANCE globally instead would weaken
# the check on the deterministic fields, which currently match exactly on both platforms.
FIELD_TOLERANCE = {"bootstrap_mean": _core.BOOTSTRAP_MEAN_TOLERANCE}


def tolerance_for(key: str) -> float:
    """Absolute tolerance for a flattened field name, e.g. bootstrap_mean.DDmut_score."""
    return FIELD_TOLERANCE.get(key.split(".", 1)[0], TOLERANCE)


PLAN = Path("analysis_plan.md")

# Uppercase list constants in abca4_core that are vocabularies or harness bookkeeping rather than
# analysis parameters, so they are exempt from the must-be-declared rule. The tolerance governs
# how results are compared, never how they are computed.
NOT_PARAMETERS = {"ARPEGGIO_TYPES", "PHARMACOPHORES", "FULL_ONLY_FIELDS",
                  "BOOTSTRAP_MEAN_TOLERANCE"}


def check_declared_parameters(core_mod) -> list[str]:
    """Compare the parameters declared in analysis_plan.md against the code.

    Every other check in this file verifies that numbers agree with each other. None of them
    verifies that the code matches the sentence describing it — which is how a sensitivity
    analysis came to run 1,000 resamples against a design that said "unchanged", caught by a
    human reading two files rather than by anything here.

    So the plan carries a machine-readable block and this compares it, both ways: a declared
    value that disagrees with the code fails, and a constant the code defines but the plan
    never declares is reported. The second half matters as much as the first — an
    undeclared parameter cannot drift from its specification because it has none.
    """
    if not PLAN.exists():
        return []
    text = PLAN.read_text()
    m = re.search(r"## Declared parameters.*?```yaml\n(.*?)```", text, re.S)
    if not m:
        return [f"PARAM     {PLAN}: no 'Declared parameters' block found"]

    declared: dict[str, object] = {}
    for line in m.group(1).splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        k, v = (x.strip() for x in line.split(":", 1))
        try:
            declared[k] = ast.literal_eval(v)
        except (ValueError, SyntaxError):
            declared[k] = v

    problems = []
    for name, want in sorted(declared.items()):
        if not hasattr(core_mod, name):
            problems.append(f"PARAM     {name} declared in the plan but absent from abca4_core")
            continue
        got = getattr(core_mod, name)
        if isinstance(got, (list, tuple)):
            same = isinstance(want, (list, tuple)) and list(got) == list(want)
        elif isinstance(want, float) or isinstance(got, float):
            same = abs(float(got) - float(want)) <= 1e-12
        else:
            same = got == want
        if not same:
            problems.append(f"PARAM     {name}: plan declares {want!r}, code has {got!r}")

    # Lists count as parameters too: EXCLUDED_SOURCES and the C grids shape every result, and
    # checking scalars only let them change without the plan noticing. The exemptions are not
    # analysis settings: two are feature-name vocabularies (their effect is already locked by
    # features_primary in the fingerprint) and one is this gate's own bookkeeping.
    in_code = {n for n in dir(core_mod)
               if n.isupper() and not n.startswith("_") and n not in NOT_PARAMETERS
               and isinstance(getattr(core_mod, n), (int, float, str, list, tuple))}
    for name in sorted(in_code - set(declared)):
        problems.append(f"PARAM     {name} = {getattr(core_mod, name)!r} is used by the "
                        f"analysis but is not declared in {PLAN}")
    return problems


DESCRIPTIONS = Path("figures/figure_descriptions.json")


def check_prose_values(reference: dict) -> list[str]:
    """Check hardcoded numbers in figure_descriptions.json against the locked fingerprint.

    This project has been bitten three times by the same thing: a number is recomputed, the
    code is updated, and a hardcoded copy of it in prose is not. It happened with the
    permutation p-value, with the README's circularity wording, and figure_descriptions.json
    holds ten more such copies — five bootstrap means and five excludes-zero verdicts, quoted
    in text that gets substituted into every export a reader or a model actually sees.

    Catching that needs no computation, only comparison, so it runs on every invocation
    including the fast one.
    """
    if not DESCRIPTIONS.exists():
        return []
    spec = json.loads(DESCRIPTIONS.read_text())
    # The panel is named by its cohort size, so the name comes from the reference, not from a
    # typed string. A typed "n=301" would stop matching the day the cohort changed, and a missing
    # panel used to return no problems at all — switching this check off without a word.
    panel = f"without gnomAD (primary, n={reference.get('counts', {}).get('primary')})"
    rows = (spec.get("forest_primary_gnomad.png", {})
                .get("values", {})
                .get(panel, []))
    means = reference.get("bootstrap_mean", {})
    excl = reference.get("bootstrap_excludes_0", {})
    if not means:
        return []           # a structural reference has no bootstrap to check against
    if not rows:
        return [f"PROSE     {DESCRIPTIONS}: no {panel!r} panel to check against the fingerprint"]

    problems = []
    for row in rows:
        parts = row.split()
        feature = parts[0]
        if feature not in means:
            problems.append(f"PROSE     {DESCRIPTIONS}: describes unknown feature {feature!r}")
            continue
        try:
            quoted = float(parts[1])
        except (IndexError, ValueError):
            problems.append(f"PROSE     {DESCRIPTIONS}: cannot read a value for {feature}")
            continue
        # The prose rounds to 3 dp, so allow half a unit in the last place quoted.
        if abs(quoted - means[feature]) > 5e-4:
            problems.append(f"PROSE     {DESCRIPTIONS}: {feature} quoted {quoted:+.3f}, "
                            f"fingerprint has {means[feature]:+.6f}")
        said = "excludes zero" in row
        if said != excl.get(feature):
            problems.append(f"PROSE     {DESCRIPTIONS}: {feature} described as "
                            f"{'excluding' if said else 'spanning'} zero, fingerprint says "
                            f"{'excludes' if excl.get(feature) else 'spans'}")
    return problems


def provenance(full: bool) -> dict:
    """Describe the machine and commit that produced a reference.

    Checksums prove the inputs were the same; this proves what ran over them. Without it a
    future mismatch is unattributable — you cannot tell whether the code changed or the
    platform did. Recorded under a leading underscore so it is never itself compared.
    """
    import platform, subprocess, numpy, sklearn, scipy, pandas

    def git(*a: str) -> str:
        try:
            return subprocess.run(["git", *a], capture_output=True, text=True,
                                  timeout=10).stdout.strip() or "unknown"
        except Exception:
            return "unknown"

    try:
        blas = numpy.__config__.show(mode="dicts")["Build Dependencies"]["blas"]["name"]
    except Exception:
        blas = "unknown"

    return {
        "recorded_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_commit": git("rev-parse", "HEAD"),
        "git_dirty": bool(git("status", "--porcelain")),
        "mode": "full" if full else "structural",
        "platform": platform.platform(),
        "python": platform.python_version(),
        "blas": blas,
        "numpy": numpy.__version__, "scipy": scipy.__version__,
        "pandas": pandas.__version__, "scikit_learn": sklearn.__version__,
    }


def flatten(d: dict, prefix: str = "") -> dict:
    """Turn a nested fingerprint into flat dotted keys, so mismatches can be named precisely."""
    out = {}
    for k, v in d.items():
        if not prefix and k.startswith("_"):
            continue            # metadata (e.g. _provenance) is recorded, never compared
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(flatten(v, f"{key}."))
        elif isinstance(v, list):
            out[key] = tuple(v)
        else:
            out[key] = v
    return out


def compare(expected: dict, actual: dict, allow_new: bool = False) -> list[str]:
    """Return a list of human-readable mismatches. Empty list means equivalent.

    allow_new=True ignores fields the expected side does not hold. Used only for the frozen
    band-excluded reference, which cannot gain fields when later analyses are added; a field it
    does hold must still be present and equal.
    """
    exp, act = flatten(expected), flatten(actual)
    problems = []

    for key in sorted(set(exp) | set(act)):
        if key not in act:
            problems.append(f"MISSING   {key}: reference has {exp[key]!r}, result has nothing")
            continue
        if key not in exp:
            if not allow_new:
                problems.append(f"NEW       {key}: result has {act[key]!r}, not in reference")
            continue
        e, a = exp[key], act[key]
        # NaN first: abs(e - nan) > tol is False, so without this a field that collapsed to NaN
        # would be reported as matching.
        if any(isinstance(x, float) and math.isnan(x) for x in (e, a)):
            problems.append(f"NAN       {key}: expected {e!r}, got {a!r}")
        elif isinstance(e, float) and isinstance(a, (int, float)):
            tol = tolerance_for(key)
            if abs(e - a) > tol:
                problems.append(f"DIFFERS   {key}: expected {e!r}, got {a!r}  "
                                f"(delta {a - e:+.3g}, tolerance {tol:g})")
        elif e != a:
            problems.append(f"DIFFERS   {key}: expected {e!r}, got {a!r}")
    return problems


def notebook_fingerprints() -> dict[str, dict | None]:
    """Extract fingerprints emitted by executed notebooks.

    A notebook participates by printing a line `FINGERPRINT_JSON:` followed by the JSON.
    A notebook that emits none, or malformed JSON, maps to None and fails the check: silently
    skipping it would let an edition drop out of the three-way comparison unnoticed.
    """
    found = {}
    for nb_path in sorted(Path(".").glob("*.ipynb")):
        try:
            nb = json.loads(nb_path.read_text())
        except Exception as exc:
            print(f"  ! could not read {nb_path.name}: {exc}")
            found[nb_path.name] = None
            continue
        found.setdefault(nb_path.name, None)    # None = no fingerprint emitted
        for cell in nb.get("cells", []):
            for out in cell.get("outputs", []):
                text = "".join(out.get("text", []))
                if "FINGERPRINT_JSON:" in text:
                    blob = text.split("FINGERPRINT_JSON:", 1)[1].strip()
                    try:
                        found[nb_path.name] = json.loads(blob)
                    except json.JSONDecodeError as exc:
                        print(f"  ! {nb_path.name} emitted malformed JSON: {exc}")
                        found[nb_path.name] = None
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--full", action="store_true",
                    help="include bootstrap, permutation and the frozen comparison arm (slow, ~7 min)")
    ap.add_argument("--update", action="store_true",
                    help="overwrite the reference with current results")
    ap.add_argument("--notebooks", action="store_true",
                    help="also compare fingerprints emitted by executed notebooks")
    args = ap.parse_args()
    # A fast reference has no bootstrap fields, and check_prose_values reads the bootstrap means,
    # so a fast --update would switch the prose check off without any message.
    if args.update and not args.full:
        ap.error("--update rewrites the reference and needs --full; a fast reference would "
                 "silently switch off the prose check")

    import abca4_core as core

    mode = "FULL (with bootstrap and permutation)" if args.full else "STRUCTURAL (fast)"
    print(f"Computing fingerprint — {mode}\n")
    actual = core.results_fingerprint(".", full=args.full)

    if args.update:
        payload = {"_provenance": provenance(args.full), **actual}
        REFERENCE.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
        print(f"Reference written to {REFERENCE} ({len(flatten(actual))} fields).")
        print("\n  Only do this when a change to the numbers is INTENDED. Commit the")
        print("  reference alongside the change that caused it, so the diff records both.")
        return 0

    if not REFERENCE.exists():
        print(f"FAIL: {REFERENCE} not found. Create it with --update once results are trusted.")
        return 1

    expected = json.loads(REFERENCE.read_text())

    meta = expected.get("_provenance")
    if meta:
        print(f"Reference recorded {meta.get('recorded_utc', '?')} "
              f"at commit {meta.get('git_commit', '?')[:8]}"
              f"{' (dirty)' if meta.get('git_dirty') else ''}\n"
              f"  on {meta.get('platform', '?')}, Python {meta.get('python', '?')}, "
              f"BLAS {meta.get('blas', '?')}\n")
    else:
        print("Reference carries no provenance record — regenerate it with --update.\n")

    # A fast run legitimately lacks the bootstrap and permutation fields, so drop those from
    # the reference by NAME. Comparing only the intersection — the previous behaviour — meant a
    # field that vanished from the results was excluded from the comparison along with it, so a
    # dropped output passed as a clean run.
    if not args.full:
        expected = {k: v for k, v in expected.items() if k not in core.FULL_ONLY_FIELDS}

    problems = compare(expected, actual)
    if FROZEN_REFERENCE.exists():
        frozen = json.loads(FROZEN_REFERENCE.read_text())
        if not args.full:
            frozen = {k: v for k, v in frozen.items() if k not in core.FULL_ONLY_FIELDS}
        old_arm = core.results_fingerprint(".", full=args.full, arm="band_excluded")
        problems += [f"{p}   [band-excluded comparison, {FROZEN_REFERENCE}]"
                     for p in compare(frozen, old_arm, allow_new=True)]
    else:
        problems.append(f"MISSING   {FROZEN_REFERENCE}: the frozen band-excluded reference")
    prose = check_prose_values(json.loads(REFERENCE.read_text()))
    prose += check_declared_parameters(core)
    n_fields = len(flatten(actual))

    if problems or prose:
        bits = []
        if problems:
            bits.append(f"{len(problems)} of {n_fields} fields differ from the reference")
        if prose:
            bits.append(f"{len(prose)} declared value(s) disagree with the code")
        print(f"MISMATCH — {'; '.join(bits)}:\n")
        problems = problems + prose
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
            print("  (no .ipynb files found — skipped)")
        else:
            # Compare against the REFERENCE, not against `actual`. `actual` omits the
            # full-only fields on a fast run, so intersecting with it silently excused a
            # notebook's bootstrap and circularity values from ever being checked unless
            # --full happened to be passed too.
            ref_all = flatten(json.loads(REFERENCE.read_text()))
            failed = False
            for name, fp in fps.items():
                if fp is None:
                    failed = True
                    print(f"  MISMATCH  {name} — no readable FINGERPRINT_JSON block")
                    continue
                # compare() reports reference fields the notebook omits as MISSING. The
                # previous intersection let a notebook that stopped emitting a field pass.
                probs = compare(ref_all, flatten(fp))
                if probs:
                    failed = True
                    print(f"  MISMATCH  {name} — {len(probs)} field(s) differ:")
                    for p in probs[:10]:
                        print(f"      {p}")
                else:
                    print(f"  OK        {name} (all {len(ref_all)} reference fields "
                          f"emitted and matching)")
            if failed:
                print("\nTwo notebook editions disagree. They must produce identical numbers.")
                return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
