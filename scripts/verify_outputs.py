"""Check the result tables against the recorded SHA-256 hashes.

Reads ``results/output_hashes.csv`` (one row per CSV: file name,
SHA-256), recomputes the hash of every CSV in ``results/`` and reports
any file that is missing, unlisted or different. The exit status is 0
only if all agree.

Usage: python3 -I scripts/verify_outputs.py [results_directory]
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# csv reads the hash list.
import csv

# hashlib computes the SHA-256 of each file.
import hashlib

# sys gives the command-line arguments and the exit status.
import sys

# Path handles file locations independently of the operating system.
from pathlib import Path

# The hash list is a CSV with an empty first header and "sha256".
HASH_FILE = "output_hashes.csv"
# Files are read in blocks so that large files do not fill memory.
BLOCK = 1 << 20


def sha256_of(path: Path) -> str:
    """Return the SHA-256 hex digest of the file at ``path``."""
    # Start an empty hash object.
    digest = hashlib.sha256()
    # Open the file in binary mode so that bytes are hashed unchanged.
    with path.open("rb") as handle:
        # Read the file block by block until it is exhausted.
        for block in iter(lambda: handle.read(BLOCK), b""):
            # Feed each block into the running hash.
            digest.update(block)
    # Return the digest as lower-case hexadecimal text.
    return digest.hexdigest()


def read_recorded(results: Path) -> dict[str, str]:
    """Return the recorded ``{file name: sha256}`` mapping."""
    # Open the hash list as text.
    with (results / HASH_FILE).open(newline="") as handle:
        # Read the rows as lists so the empty first header is harmless.
        rows = list(csv.reader(handle))
    # Skip the header row and map each file name to its hash.
    return {row[0]: row[1] for row in rows[1:]}


def compare(results: Path) -> dict[str, list[str]]:
    """Compare the recorded hashes with the files on disk."""
    # Hashes written when the results were produced.
    recorded = read_recorded(results)
    # Every CSV on disk except the hash list itself.
    on_disk = {
        path.name: path
        for path in results.glob("*.csv")
        if path.name != HASH_FILE
    }
    # Listed but absent from disk.
    missing = sorted(set(recorded) - set(on_disk))
    # Present on disk but not listed.
    unlisted = sorted(set(on_disk) - set(recorded))
    # Present in both but with a different hash.
    different = sorted(
        name
        for name in set(recorded) & set(on_disk)
        if sha256_of(on_disk[name]) != recorded[name]
    )
    # Return the three problem lists and the number of files checked.
    return {
        "missing": missing,
        "unlisted": unlisted,
        "different": different,
        "checked": sorted(set(recorded) & set(on_disk)),
    }


def main(argv: list[str]) -> int:
    """Print the comparison and return the process exit status."""
    # Use the given directory or the results folder next to this script.
    default = Path(__file__).resolve().parents[1] / "results"
    results = Path(argv[1]) if len(argv) > 1 else default
    # Run the comparison.
    outcome = compare(results)
    # Report each kind of problem on its own line.
    for kind in ("missing", "unlisted", "different"):
        # Print every affected file name.
        for name in outcome[kind]:
            print(f"{kind}: {name}")
    # A run is clean when none of the three lists has an entry.
    clean = not any(outcome[kind] for kind in ("missing", "unlisted",
                                               "different"))
    # Print a one-line summary.
    print(f"{len(outcome['checked'])} files compared; "
          f"{'all match' if clean else 'MISMATCH'}")
    # Exit status 0 for a clean run and 1 otherwise.
    return 0 if clean else 1


# Run only when executed as a script.
if __name__ == "__main__":
    # Pass the exit status to the shell.
    sys.exit(main(sys.argv))
