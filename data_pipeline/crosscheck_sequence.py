"""Check that every variant table agrees with the P78363 sequence.

It reads only variant names and positions, never labels, outcome
columns or scores, from:

* the variant table (columns ``Variant`` and ``Position``),
* the AlphaMissense extract (column ``protein_variant``),
* the ESM1b export (columns ``variant`` and ``pos``).

For each source it reports how many entries have a reference residue
that differs from the UniProt sequence, a position that is out of
range, or (for the variant table) a ``Position`` that differs from the
number in ``Variant``. It also checks that the genome-wide sources
cover every substitution once. Exit status is 1 if any check fails.

Run from the repository root with
``python3 -I data_pipeline/crosscheck_sequence.py``.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# csv reads the tables; re parses variant names.
import csv
import re

# sys gives the exit status.
import sys

# Counter tallies residues per position.
from collections import Counter

# Path handles file locations independently of the operating system.
from pathlib import Path

# The sequence and the three variant tables.
FASTA = Path("data/derived/uniprot_P78363.fasta")
SUPPLIED = Path("inputs/ABCA4_mutations_annotated_with_features.csv")
ALPHAMISSENSE = Path("data/derived/alphamissense_P78363.tsv")
ESM1B = Path("data/raw/esm1b_hf_export/esm1b_P78363_hf_export.csv")
# The twenty standard amino acids.
AMINO_ACIDS = set("ACDEFGHIKLMNPQRSTVWY")
# A variant name: reference residue, position, alternative residue.
VARIANT = re.compile(r"^([A-Z])(\d+)([A-Z])$")


def read_sequence(path: Path) -> str:
    """Return the sequence from a single-record FASTA file."""
    # Join every line that is not the header.
    lines = path.read_text(encoding="utf-8").splitlines()
    return "".join(line.strip() for line in lines if not line.startswith(">"))


def column_values(path: Path, names: list[str], delimiter: str) -> list[tuple]:
    """Return tuples of the named columns; others stay unread."""
    with path.open(newline="", encoding="utf-8") as handle:
        # Locate the wanted columns from the header.
        reader = csv.reader(handle, delimiter=delimiter)
        header = next(reader)
        index = [header.index(name) for name in names]
        return [tuple(row[i] for i in index) for row in reader]


def check_names(label: str, names: list[str], sequence: str,
                numbers: list[int] | None = None,
                allow_identity: bool = False) -> dict:
    """Compare each variant name with the sequence; return a summary.

    Residues must be one of the twenty standard amino acids and, unless
    ``allow_identity`` is set (ESM1b has one identity row per position),
    the reference must differ from the alternative.
    """
    # Counters of each kind of problem.
    result = {"entries": len(names), "unparsed": 0, "ref_mismatch": 0,
              "out_of_range": 0, "position_column_mismatch": 0,
              "non_standard_residue": 0, "ref_equals_alt": 0}
    for i, name in enumerate(names):
        # The name must have the form <ref><position><alt>.
        match = VARIANT.match(name)
        if not match:
            result["unparsed"] += 1
            continue
        ref, pos, alt = match.group(1), int(match.group(2)), match.group(3)
        # Both residues must be standard amino acids.
        if ref not in AMINO_ACIDS or alt not in AMINO_ACIDS:
            result["non_standard_residue"] += 1
            continue
        # A variant that leaves the residue unchanged is suspect.
        if ref == alt and not allow_identity:
            result["ref_equals_alt"] += 1
        # The position must lie within the sequence.
        if not 1 <= pos <= len(sequence):
            result["out_of_range"] += 1
            continue
        # The reference residue must equal the sequence there.
        if sequence[pos - 1] != ref:
            result["ref_mismatch"] += 1
        # The Position column, if any, must equal the name number.
        if numbers is not None and numbers[i] != pos:
            result["position_column_mismatch"] += 1
    print(label, result)
    return result


def coverage(label: str, names: list[str], sequence: str,
             with_identity: bool) -> bool:
    """Check each position has each of the 19 (or 20) residues once."""
    # Alternative residues expected per position.
    wanted = 20 if with_identity else 19
    # Alternative residues seen at each position.
    per_position: dict[int, list[str]] = {}
    for name in names:
        match = VARIANT.match(name)
        if match:
            per_position.setdefault(int(match.group(2)), []).append(
                match.group(3))
    # How many distinct residues each position has, and repeats.
    counts = Counter(len(set(v)) for v in per_position.values())
    duplicates = sum(len(v) - len(set(v)) for v in per_position.values())
    # Every position must be present, with the expected residues.
    covered = set(per_position) == set(range(1, len(sequence) + 1))
    ok = covered and counts == {wanted: len(sequence)} and duplicates == 0
    print(f"{label} coverage: positions covered={covered}, distinct residues "
          f"per position={dict(counts)}, duplicates={duplicates}, ok={ok}")
    return ok


def main() -> int:
    """Run all checks and return the exit status."""
    # The UniProt sequence is the reference.
    sequence = read_sequence(FASTA)
    print(f"UniProt P78363 sequence length {len(sequence)}")
    failures = 0

    # Check 1: the variant table (names and position column only).
    rows = column_values(SUPPLIED, ["Variant", "Position"], ",")
    names = [r[0] for r in rows]
    numbers = [int(r[1]) for r in rows]
    res = check_names("supplied table", names, sequence, numbers)
    failures += sum(v for k, v in res.items() if k != "entries")
    print(f"supplied table: {len(set(names))} distinct variant names of "
          f"{len(names)} rows; {len(set(numbers))} distinct positions")

    # Check 2: the AlphaMissense extract, and its coverage.
    rows = column_values(ALPHAMISSENSE, ["protein_variant"], "\t")
    names = [r[0] for r in rows]
    res = check_names("AlphaMissense extract", names, sequence)
    failures += sum(v for k, v in res.items() if k != "entries")
    failures += 0 if coverage("AlphaMissense", names, sequence, False) else 1

    # Check 3: the ESM1b export, with identity rows, and its coverage.
    rows = column_values(ESM1B, ["variant", "pos"], ",")
    names = [r[0] for r in rows]
    numbers = [int(r[1]) for r in rows]
    res = check_names("ESM1b export", names, sequence, numbers,
                      allow_identity=True)
    failures += sum(v for k, v in res.items() if k != "entries")
    failures += 0 if coverage("ESM1b", names, sequence, True) else 1

    # Report and return the exit status.
    print("ALL CHECKS PASSED" if failures == 0 else f"FAILED: {failures}")
    return 0 if failures == 0 else 1


# Run only when executed as a script.
if __name__ == "__main__":
    # Pass the exit status to the shell.
    sys.exit(main())
