"""Build the per-residue domain indicators for ABCA4 (P78363).

Reads the UniProt feature table produced by ``fetch_uniprot.py`` and
writes ``data/derived/domain_flags_P78363.csv`` with one row per residue
and seven pre-specified indicators:

* ``ECD1``, ``ECD2``: the two large extracellular topological domains
  (UniProt "Extracellular" segments longer than 100 residues; the other
  extracellular segments are short loops).
* ``TMD``: all twelve UniProt "Transmembrane" helices.
* ``NBD1``, ``NBD2``: UniProt "ABC transporter 1" and "ABC transporter
  2".
* ``RD1``, ``RD2``: the regulatory domains, which UniProt does not
  annotate. Source of record is Xie et al. 2021 Figure 1a (claims
  register C26), a figure-based transcription: RD1 1155-1279, RD2
  2166-2252.

Alternative regulatory-domain ranges from Davis et al. 2026 (C20; RD1
1153-1280, RD2 2164-2237) are written as ``RD1_alt_davis`` and
``RD2_alt_davis`` for the pre-specified sensitivity analysis only.

Overlaps between annotations are kept, not forced into a partition. The
script prints the overlaps, the residues in no domain, and the number of
variant-table variants per indicator (positions only; no labels are
read).

Run from the repository root with
``python3 -I data_pipeline/build_domain_flags.py``.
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

# Manifest helpers (imported after the path edit, hence noqa).
from manifest_utils import append_rows, digest, utc_now  # noqa: E402

# Inputs: UniProt features and sequence, and the variant table.
FEATURES = Path("data/derived/uniprot_P78363_features.csv")
FASTA = Path("data/derived/uniprot_P78363.fasta")
SUPPLIED = Path("inputs/ABCA4_mutations_annotated_with_features.csv")
# Output: one row per residue.
OUT = Path("data/derived/domain_flags_P78363.csv")
# Extracellular segments longer than this are the two large domains.
ECD_MIN_LENGTH = 100
# Regulatory domains (Xie 2021 Fig. 1a) and the Davis 2026 alternative.
RD = {"RD1": (1155, 1279), "RD2": (2166, 2252)}
RD_ALT_DAVIS = {"RD1_alt_davis": (1153, 1280), "RD2_alt_davis": (2164, 2237)}
# The seven indicators used as features.
FLAGS = ["ECD1", "ECD2", "TMD", "NBD1", "NBD2", "RD1", "RD2"]


def read_features() -> list[dict]:
    """Return the UniProt feature rows with integer coordinates."""
    # Read the feature table as a list of dictionaries.
    with FEATURES.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    # Convert the coordinates to integers.
    for row in rows:
        row["start"], row["end"] = int(row["start"]), int(row["end"])
    return rows


def build_intervals(features: list[dict]) -> dict[str, list[tuple[int, int]]]:
    """Return the residue intervals for each indicator."""
    # The two large extracellular domains, in sequence order.
    ecd = sorted(
        (f["start"], f["end"]) for f in features
        if f["type"] == "Topological domain"
        and f["description"] == "Extracellular"
        and f["end"] - f["start"] + 1 > ECD_MIN_LENGTH)
    assert len(ecd) == 2, f"expected two large extracellular domains: {ecd}"
    # The twelve transmembrane helices.
    tmd = sorted((f["start"], f["end"]) for f in features
                 if f["type"] == "Transmembrane")
    assert len(tmd) == 12, f"expected twelve transmembrane helices: {len(tmd)}"
    # The two ABC transporter domains.
    nbd = {f["description"]: (f["start"], f["end"]) for f in features
           if f["type"] == "Domain" and f["description"].startswith("ABC")}
    assert set(nbd) == {"ABC transporter 1", "ABC transporter 2"}, nbd
    return {
        "ECD1": [ecd[0]], "ECD2": [ecd[1]], "TMD": tmd,
        "NBD1": [nbd["ABC transporter 1"]], "NBD2": [nbd["ABC transporter 2"]],
        "RD1": [RD["RD1"]], "RD2": [RD["RD2"]],
        "RD1_alt_davis": [RD_ALT_DAVIS["RD1_alt_davis"]],
        "RD2_alt_davis": [RD_ALT_DAVIS["RD2_alt_davis"]],
    }


def inside(position: int, intervals: list[tuple[int, int]]) -> int:
    """Return 1 if ``position`` lies in any closed interval, else 0."""
    # True if any interval contains the position.
    return int(any(start <= position <= end for start, end in intervals))


def main() -> int:
    """Build the indicator table, print a summary, record the file."""
    # Sequence length from the FASTA, and the interval of each flag.
    length = len("".join(
        line.strip() for line in FASTA.read_text().splitlines()
        if not line.startswith(">")))
    intervals = build_intervals(read_features())
    columns = ["position"] + FLAGS + list(RD_ALT_DAVIS)
    # One row per residue with a 0/1 value for every indicator.
    rows = []
    for position in range(1, length + 1):
        row = {"position": position}
        for name in FLAGS + list(RD_ALT_DAVIS):
            row[name] = inside(position, intervals[name])
        rows.append(row)
    # Write the table.
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    # Report the intervals and residue counts of each indicator.
    print("intervals:")
    for name in FLAGS + list(RD_ALT_DAVIS):
        residues = sum(r[name] for r in rows)
        shown = (intervals[name] if len(intervals[name]) < 4
                 else f"{len(intervals[name])} segments")
        print(f"  {name}: {shown} -> {residues} residues")
    # Overlaps between indicators are kept, not removed.
    overlaps = {}
    for a in FLAGS:
        for b in FLAGS:
            if a < b:
                n = sum(1 for r in rows if r[a] and r[b])
                if n:
                    overlaps[f"{a}&{b}"] = n
    print("overlapping residues:", overlaps)
    # Residues that no indicator covers.
    none = sum(1 for r in rows if not any(r[f] for f in FLAGS))
    print(f"residues in no indicator: {none} of {length}")

    # Positions of the variants in the variant table (no labels read).
    with SUPPLIED.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        column = header.index("Position")
        positions = [int(row[column]) for row in reader]
    print(f"supplied-table variants per indicator (positions only; "
          f"{len(positions)} variants):")
    # Number of variants inside each indicator.
    by_position = {r["position"]: r for r in rows}
    for name in FLAGS + list(RD_ALT_DAVIS):
        count = sum(by_position[p][name] for p in positions)
        print(f"  {name}: {count}")
    print("  in no indicator:", sum(
        1 for p in positions if not any(by_position[p][f] for f in FLAGS)))

    # Record the file in the manifest.
    data = OUT.read_bytes()
    md5, sha = digest(data)
    append_rows([{
        "file": str(OUT),
        "source": f"derived from {FEATURES} and fixed domain ranges",
        "accessed_utc": utc_now(), "bytes": len(data), "md5": md5,
        "sha256": sha,
        "licence": "derived from UniProt (CC BY 4.0) and published ranges",
        "version": "derived", "script": "data_pipeline/build_domain_flags.py",
        "note": "RD1 1155-1279 and RD2 2166-2252 from Xie 2021 Fig 1a; "
                "Davis 2026 alternative in *_alt_davis columns",
    }])
    return 0


# Run only when executed as a script.
if __name__ == "__main__":
    # Pass the exit status to the shell.
    sys.exit(main())
