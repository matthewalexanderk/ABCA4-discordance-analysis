#!/usr/bin/env python3
"""Cut the ABCA4 rows out of DeepMind's proteome-wide AlphaMissense release.

AlphaMissense scores come from `AlphaMissense_aa_substitutions.tsv` (Cheng et al. 2023,
released on Zenodo), on the supervisor's instruction of 2026-09-28. That file is 6.3 GB, too
big to track, so this script writes the 43,187 rows for ABCA4 (UniProt P78363) to a small file
that is tracked. analysis_plan.md, "AlphaMissense source changed", has the record.

    python extract_alphamissense.py ~/Downloads/AlphaMissense_aa_substitutions.tsv

The output keeps DeepMind's copyright and licence lines (CC BY-NC-SA 4.0 requires the
attribution to travel with the data) and adds two comment lines naming the source file and its
SHA-256, so the extract can be traced back without this script. It prints the SHA-256 of both
files for the provenance record.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ACCESSION = "P78363"
OUT = Path("inputs/AlphaMissense_aa_substitutions_P78363.tsv")  # the notebook reads its inputs from inputs/
EXPECTED_ROWS = 43_187      # 2,273 residues × 19 substitutions; a different count means a different release


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path, help="path to AlphaMissense_aa_substitutions.tsv")
    args = ap.parse_args()
    if OUT.exists():
        print(f"{OUT} already exists; delete it first if you mean to re-extract.")
        return 1

    # One pass does both jobs: the whole file is hashed (so the record names exactly which
    # release was used) and the ABCA4 rows are kept. Reading in binary keeps the hash exact.
    h = hashlib.sha256()
    licence, header, rows = [], None, []
    with open(args.source, "rb") as fh:
        for raw in fh:
            h.update(raw)
            line = raw.decode()
            if line.startswith("#"):
                licence.append(line)
            elif header is None:
                header = line
            # Match the first column exactly. A plain substring search would also catch
            # isoform accessions such as P78363-2.
            elif line.split("\t", 1)[0] == ACCESSION:
                rows.append(line)

    if header is None or not header.startswith("uniprot_id\tprotein_variant\tam_pathogenicity"):
        print(f"Unexpected column header: {header!r}")
        return 1
    if len(rows) != EXPECTED_ROWS:
        print(f"Found {len(rows):,} rows for {ACCESSION}, expected {EXPECTED_ROWS:,}.")
        return 1

    source_sha = h.hexdigest()
    with open(OUT, "w", newline="") as out:
        out.writelines(licence)
        out.write(f"# Extract: rows with uniprot_id {ACCESSION} from {args.source.name}\n")
        out.write(f"# Source SHA-256: {source_sha} ({args.source.stat().st_size:,} bytes)\n")
        out.write(header)
        out.writelines(rows)

    out_sha = hashlib.sha256(OUT.read_bytes()).hexdigest()
    print(f"source   {args.source.name}  {args.source.stat().st_size:,} B  sha256 {source_sha}")
    print(f"extract  {OUT}  {len(rows):,} rows  sha256 {out_sha}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
