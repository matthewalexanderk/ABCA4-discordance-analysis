"""Compare the ESM1b export with the recomputed scores for ABCA4.

The export is a manual copy of the catalogue on the Hugging Face space;
the recomputed table comes from ``recompute_esm1b.py`` (the authors'
method on the model weights).

The tolerance and the call cutoff are fixed here, before the comparison
is looked at:

* ``TOLERANCE = 0.005``: ten times the largest rounding error of a
  score given to three decimals (0.0005). A row whose absolute
  difference exceeds it is reported as differing.
* ``CUTOFF = -7.5``: the ESM1b pathogenic cutoff (Brandes et al. 2023).
  A variant whose call (score at or below the cutoff) differs between
  the two tables is reported separately, because such a variant would
  change the outcome label.

Identity rows (reference equal to alternative) are compared like all
others. Exit status is 0 only if both tables have the same variants and
no row differs by more than the tolerance and no call differs. A
non-finite score in either table raises an error.

Reported but never failing, and never changing a call:

* ``strict_flips``: the variants whose call would differ if the cutoff
  were applied as a strict inequality (score below the cutoff) instead
  of at or below it.
* ``hardware_sensitive``: variants whose recomputed score lies within
  ``BAND`` of the cutoff. ``BAND = 0.0006`` was set after the
  comparison, from the largest observed difference (0.000598), so it is
  a post hoc flag. Scores that close to the cutoff depend on the
  hardware and library versions.

Run from the repository root with
``python3 -I data_pipeline/crosscheck_esm1b.py``.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# csv reads the score tables.
import csv

# math checks that scores are finite.
import math

# sys gives the exit status.
import sys

# Path handles file locations independently of the operating system.
from pathlib import Path

# The catalogue export and the recomputed table.
EXPORT = Path("data/raw/esm1b_hf_export/esm1b_P78363_hf_export.csv")
RECOMPUTED = Path("data/derived/esm1b_recomputed_P78363.csv")
# Largest difference in score that is treated as agreement.
TOLERANCE = 0.005
# ESM1b pathogenic cutoff (score at or below).
CUTOFF = -7.5
# Scores this close to the cutoff are flagged as hardware-sensitive.
BAND = 0.0006


def read_scores(path: Path) -> dict[str, float]:
    """Return {variant: score}; raise on a repeat or non-finite."""
    # Scores by variant name.
    scores: dict[str, float] = {}
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            # Each variant may appear only once.
            if row["variant"] in scores:
                raise ValueError(f"{path}: repeated variant {row['variant']}")
            # Scores must be finite numbers.
            value = float(row["score"])
            if not math.isfinite(value):
                raise ValueError(f"{path}: non-finite score for "
                                 f"{row['variant']}")
            scores[row["variant"]] = value
    return scores


def compare(export: dict[str, float], recomputed: dict[str, float],
            tolerance: float = TOLERANCE, cutoff: float = CUTOFF) -> dict:
    """Return a summary of the differences between two score tables."""
    # Variants present in only one table, and in both.
    only_export = sorted(set(export) - set(recomputed))
    only_recomputed = sorted(set(recomputed) - set(export))
    common = sorted(set(export) & set(recomputed))
    # Absolute score difference of each shared variant.
    diffs = {v: abs(export[v] - recomputed[v]) for v in common}
    # Variants above the tolerance, largest difference first.
    over = sorted((v for v, d in diffs.items() if d > tolerance),
                  key=lambda v: -diffs[v])
    # Variants whose call differs between the tables.
    flips = [v for v in common
             if (export[v] <= cutoff) != (recomputed[v] <= cutoff)]
    # Variants whose call would differ with a strict inequality.
    strict_flips = [v for v in common
                    if (export[v] < cutoff) != (recomputed[v] < cutoff)]
    # Recomputed scores within BAND of the cutoff.
    sensitive = sorted(v for v in recomputed if abs(recomputed[v] - cutoff)
                       <= BAND)
    # Quantiles of the differences.
    ordered = sorted(diffs.values())

    def quantile(q):
        """Return the q-quantile of the differences (NaN if none)."""
        # Index into the sorted differences.
        if not ordered:
            return float("nan")
        return ordered[int(q * (len(ordered) - 1))]

    # Summary of the comparison.
    return {
        "rows_export": len(export), "rows_recomputed": len(recomputed),
        "only_export": only_export, "only_recomputed": only_recomputed,
        "max_diff": ordered[-1] if ordered else float("nan"),
        "median_diff": quantile(0.5), "p99_diff": quantile(0.99),
        "over_tolerance": over, "call_flips": flips,
        "strict_flips": strict_flips, "hardware_sensitive": sensitive,
        "passed": not (only_export or only_recomputed or over or flips),
    }


def main() -> int:
    """Compare the two tables, print the summary, return the status."""
    # Compare the export with the recomputed table.
    result = compare(read_scores(EXPORT), read_scores(RECOMPUTED))
    print(f"rows: export {result['rows_export']}, recomputed "
          f"{result['rows_recomputed']}; only in export "
          f"{len(result['only_export'])}, only in recomputed "
          f"{len(result['only_recomputed'])}")
    print(f"absolute difference: median {result['median_diff']:.5f}, "
          f"99th percentile {result['p99_diff']:.5f}, "
          f"max {result['max_diff']:.5f}")
    print(f"rows above tolerance {TOLERANCE}: {len(result['over_tolerance'])}"
          f"; examples {result['over_tolerance'][:5]}")
    print(f"variants whose call at {CUTOFF} differs: "
          f"{len(result['call_flips'])}; examples {result['call_flips'][:5]}")
    print(f"variants whose call would differ at a strict cutoff (<): "
          f"{result['strict_flips']}")
    print(f"variants within {BAND} of the cutoff (hardware-sensitive): "
          f"{len(result['hardware_sensitive'])}; "
          f"{result['hardware_sensitive']}")
    print("COMPARISON PASSED" if result["passed"] else "COMPARISON FAILED")
    return 0 if result["passed"] else 1


# Run only when executed as a script.
if __name__ == "__main__":
    # Pass the exit status to the shell.
    sys.exit(main())
