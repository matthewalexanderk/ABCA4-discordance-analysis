"""List the ESM1b score and call of every variant in the table.

For each variant in the variant table it writes the recomputed (source
of record) and exported scores, the call at or below the cutoff under
each, whether the two calls agree, and the recomputed score's distance
from the cutoff, so the claim that no variant lies near the cutoff can
be checked from the repository.

Only the ``Variant`` column of the variant table is read; no label or
outcome column is opened. Run from the repository root with
``python3 -I data_pipeline/list_esm1b_calls.py``.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# csv reads and writes the tables; sys gives the exit status.
import csv
import sys

# Path handles file locations independently of the operating system.
from pathlib import Path

# Make the sibling module importable when run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Comparison constants and reader; manifest helpers (imported after the
# path edit, hence noqa).
from crosscheck_esm1b import BAND, CUTOFF, EXPORT, RECOMPUTED, read_scores  # noqa: E402
from manifest_utils import append_rows, digest, utc_now  # noqa: E402

# Input variant table and output call table.
SUPPLIED = Path("inputs/ABCA4_mutations_annotated_with_features.csv")
OUT = Path("data/derived/esm1b_calls_supplied_variants.csv")
# Output columns, in order.
COLUMNS = ["variant", "score_recomputed", "score_export", "call_recomputed",
           "call_export", "calls_agree", "distance_from_cutoff",
           "hardware_sensitive"]


def read_variants(path: Path) -> list[str]:
    """Return the Variant column only, leaving others unread."""
    with path.open(newline="", encoding="utf-8") as handle:
        # Find the column by name and read only that one.
        reader = csv.reader(handle)
        index = next(reader).index("Variant")
        return [row[index] for row in reader]


def build_rows(variants: list[str], recomputed: dict[str, float],
               export: dict[str, float], cutoff: float = CUTOFF,
               band: float = BAND) -> list[dict]:
    """Return one row per variant; a missing score is a KeyError."""
    # One result row per variant.
    rows = []
    for variant in variants:
        # Both scores and the call each one gives.
        new, old = recomputed[variant], export[variant]
        call_new, call_old = new <= cutoff, old <= cutoff
        rows.append({
            "variant": variant,
            "score_recomputed": repr(new), "score_export": repr(old),
            "call_recomputed": int(call_new), "call_export": int(call_old),
            "calls_agree": int(call_new == call_old),
            "distance_from_cutoff": repr(abs(new - cutoff)),
            "hardware_sensitive": int(abs(new - cutoff) <= band),
        })
    return rows


def main() -> int:
    """Write the call table and record it in the manifest."""
    # Variant names and both score tables.
    variants = read_variants(SUPPLIED)
    rows = build_rows(variants, read_scores(RECOMPUTED), read_scores(EXPORT))
    # Write the table.
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS,
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    # Summary of the table.
    disagree = sum(1 for r in rows if not r["calls_agree"])
    sensitive = sum(r["hardware_sensitive"] for r in rows)
    nearest = min(rows, key=lambda r: float(r["distance_from_cutoff"]))
    pathogenic = sum(r["call_recomputed"] for r in rows)
    print(f"{len(rows)} variants; ESM1b pathogenic call (recomputed): "
          f"{pathogenic}; calls that differ between tables: {disagree}; "
          f"hardware-sensitive: {sensitive}")
    print(f"nearest to the cutoff: {nearest['variant']} at "
          f"{float(nearest['distance_from_cutoff']):.4f}")

    # Record the file in the manifest.
    data = OUT.read_bytes()
    md5, sha = digest(data)
    append_rows([{
        "file": str(OUT),
        "source": f"derived from {RECOMPUTED} and {EXPORT} for the supplied "
                  "variant names",
        "accessed_utc": utc_now(), "bytes": len(data), "md5": md5,
        "sha256": sha, "licence": "derived; ESM1b catalogue is cc-by-nc-4.0",
        "version": "derived", "script": "data_pipeline/list_esm1b_calls.py",
        "note": f"{len(rows)} variants; variant names and scores only",
    }])
    return 0


# Run only when executed as a script.
if __name__ == "__main__":
    # Pass the exit status to the shell.
    sys.exit(main())
