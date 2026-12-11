"""Compare AlphaMissense scores from two independent retrieval routes.

Route A is the Zenodo release file (extracted by
``fetch_alphamissense.py``); route B is MissenseDB's per-position
records (``fetch_missensedb.py``). MissenseDB lists its AlphaMissense
source as the 2023-10-01 Google Cloud release, so agreement shows the
two routes carry the same numbers, not that either is free of upstream
error.

Reads scores only. Reports the number of rows and repeated variants in
each route, those unique to one route, and those whose scores differ.
For context it also prints the released class counts and the rows that
display exactly 0.34 or 0.564; it does not recompute the class from the
score.

Run from the repository root with
``python3 -I data_pipeline/crosscheck_alphamissense.py``. Exit status 1
if any substitution is unique to one route, a variant is repeated within
a route, a score lies outside [0, 1], or any score differs.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# csv reads the two tables.
import csv

# sys gives the exit status.
import sys

# Counter tallies classes and boundary scores.
from collections import Counter

# Path handles file locations independently of the operating system.
from pathlib import Path

# Route A: the Zenodo extract for ABCA4.
ZENODO = Path("data/derived/alphamissense_P78363.tsv")
# Route B: scores taken from the MissenseDB position records.
MISSENSEDB = Path("data/derived/missensedb_am_scores_P78363.tsv")
# The two AlphaMissense class boundaries.
LOWER, UPPER = 0.34, 0.564


def read_zenodo() -> list[tuple[str, float, str]]:
    """Return (variant, score, class) rows from the Zenodo extract."""
    with ZENODO.open(newline="", encoding="utf-8") as handle:
        # Tab-separated table with a header row.
        reader = csv.DictReader(handle, delimiter="\t")
        return [(r["protein_variant"], float(r["am_pathogenicity"]),
                 r["am_class"]) for r in reader]


def read_missensedb() -> list[tuple[str, float]]:
    """Return (variant, score) rows from the MissenseDB table."""
    with MISSENSEDB.open(newline="", encoding="utf-8") as handle:
        # Tab-separated table with a header row.
        reader = csv.DictReader(handle, delimiter="\t")
        return [(r["protein_variant"], float(r["am_score"])) for r in reader]


def duplicates(variants: list[str]) -> int:
    """Return the number of rows beyond the first for repeats."""
    # Rows minus distinct variants.
    return len(variants) - len(set(variants))


def main() -> int:
    """Compare the two routes and return the exit status."""
    # Read both routes.
    zenodo_rows = read_zenodo()
    mdb_rows = read_missensedb()
    # Repeated variants within each route.
    dup_zenodo = duplicates([r[0] for r in zenodo_rows])
    dup_mdb = duplicates([r[0] for r in mdb_rows])
    # Scores outside the valid range [0, 1].
    bad_range = [r for r in zenodo_rows if not 0 <= r[1] <= 1] + [
        r for r in mdb_rows if not 0 <= r[1] <= 1]
    print(f"rows: Zenodo {len(zenodo_rows)}, MissenseDB {len(mdb_rows)}; "
          f"repeated variants: Zenodo {dup_zenodo}, MissenseDB {dup_mdb}; "
          f"scores outside [0, 1]: {len(bad_range)}")
    # Lookup tables by variant name.
    zenodo = {v: (s, c) for v, s, c in zenodo_rows}
    mdb = {v: s for v, s in mdb_rows}
    # Variants in only one route, and variants whose scores differ.
    only_zenodo = set(zenodo) - set(mdb)
    only_mdb = set(mdb) - set(zenodo)
    differ = [v for v in set(zenodo) & set(mdb)
              if abs(zenodo[v][0] - mdb[v]) > 1e-9]
    print(f"Zenodo substitutions {len(zenodo)}; MissenseDB {len(mdb)}")
    print(f"only in Zenodo: {len(only_zenodo)}; only in MissenseDB: "
          f"{len(only_mdb)}; score differences: {len(differ)}")
    if differ:
        print("examples:", [(v, zenodo[v][0], mdb[v]) for v in differ[:5]])

    # Released classes, and rows that display exactly a boundary.
    classes = Counter(c for _, c in zenodo.values())
    print("released classes in the Zenodo extract:", dict(classes))
    boundary = Counter(
        (s, c) for s, c in zenodo.values() if s in (LOWER, UPPER))
    print("rows displaying exactly 0.34 or 0.564 (score, class):",
          dict(boundary))
    # The cross-check passes only if all five conditions hold.
    ok = (not only_zenodo and not only_mdb and not differ
          and not dup_zenodo and not dup_mdb and not bad_range)
    print("CROSS-CHECK PASSED" if ok else "CROSS-CHECK FAILED")
    return 0 if ok else 1


# Run only when executed as a script.
if __name__ == "__main__":
    # Pass the exit status to the shell.
    sys.exit(main())
