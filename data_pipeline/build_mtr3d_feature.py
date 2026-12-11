"""Build the MTR3D-AF2 feature table for ABCA4 (UniProt P78363).

Input (checked against the UniProt sequence, residue by residue):
data/raw/mtr3daf2_P78363/ENST00000370225_P78363_mtr_scores.txt MTR3D-AF2
per-residue table, downloaded by fetch_mtr3d.py from the URL recorded in
MTR_URL (the file is not tracked by git).
data/derived/uniprot_P78363.fasta The UniProt sequence of P78363.
Output: data/derived/mtr3d_af2_P78363.csv One row per residue (UniProt
numbering) with the MTR3D-AF2 score at a 14 angstrom radius, the only
structure-based column the models use that is not in the supplied
variant table.

Run from the repository root with
``<analysis-env>/bin/python -I data_pipeline/build_mtr3d_feature.py``.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# sys gives access to the import path.
import sys

# Path handles file locations independently of the operating system.
from pathlib import Path

# numpy provides the expected residue numbering.
import numpy as np

# pandas reads and writes the tables.
import pandas as pd

# Biopython supplies the three-letter to one-letter residue codes.
from Bio.Data.IUPACData import protein_letters_3to1

# The manifest helpers live next to this script.
sys.path.insert(0, str(Path(__file__).resolve().parent))

# manifest_utils writes the provenance rows (imported after the path
# edit).
import manifest_utils as M  # noqa: E402

# Hand-downloaded MTR3D-AF2 table for ABCA4.
MTR_FILE = Path(
    "data/raw/mtr3daf2_P78363/ENST00000370225_P78363_mtr_scores.txt"
)
# UniProt sequence written by fetch_uniprot.py.
FASTA = Path("data/derived/uniprot_P78363.fasta")
# Table written by this script.
OUT = Path("data/derived/mtr3d_af2_P78363.csv")
# Address of the per-protein download.
MTR_URL = (
    "https://biosig.lab.uq.edu.au/mtr3daf2/download_mtr/"
    "P78363/ENST00000370225"
)
# Time of the hand download, recorded when the file was fetched.
MTR_ACCESSED = "2026-11-01T02:42:49Z"
# Length of the P78363 sequence.
N_RESIDUES = 2273
# Biopython's table uses title-case keys; the file uses upper case.
ONE = {k.upper(): v for k, v in protein_letters_3to1.items()}


def read_fasta(path: Path) -> str:
    """Return the sequence in a single-record FASTA file."""
    # Join every line that is not the header.
    return "".join(
        line.strip()
        for line in path.read_text().splitlines()
        if not line.startswith(">")
    )


def main() -> None:
    """Validate the MTR3D-AF2 table and write the feature column."""
    # Read the UniProt sequence.
    seq = read_fasta(FASTA)
    # The sequence must have the expected length.
    assert len(seq) == N_RESIDUES
    # Read the hand-downloaded table.
    mtr = pd.read_csv(MTR_FILE)
    # One row per residue, numbered 1 to 2273, all for P78363.
    assert len(mtr) == N_RESIDUES
    assert (mtr["xid"].to_numpy() == np.arange(1, N_RESIDUES + 1)).all()
    assert (mtr["uniprot"] == "P78363").all()
    # Residue names in the table must equal the UniProt sequence.
    assert all(ONE[r] == seq[i] for i, r in enumerate(mtr["resid"])), (
        "MTR3D-AF2 residue names disagree with UniProt"
    )
    # Scores at 14 angstrom must be present and within the expected
    # range.
    assert mtr["mtr3d_14a"].notna().all()
    assert mtr["mtr3d_14a"].between(0, 5).all()
    # Keep position and the 14 angstrom score under the model's column
    # name.
    out = pd.DataFrame(
        {"Position": mtr["xid"], "MTR3D_AF2_14A": mtr["mtr3d_14a"]}
    )
    # Write the table without a row index.
    out.to_csv(OUT, index=False)
    # Record the input file in the manifest.
    size, md5, sha = M.file_digests(MTR_FILE)
    rows = [
        {
            "file": str(MTR_FILE),
            "source": (
                "Biosig MTR3D-AF2 per-protein download (Details page, ABCA4)"
            ),
            "url": MTR_URL,
            "accessed_utc": MTR_ACCESSED,
            "bytes": size,
            "md5": md5,
            "sha256": sha,
            "licence": "not stated on the pages read",
            "version": "web service as served on the access date",
            "script": (
                "downloaded by fetch_mtr3d.py; "
                "checked by build_mtr3d_feature.py"
            ),
            "note": (
                "2273 residues; mtr3d 5, 8, 11 and 14 angstrom and mtrv2 "
                "columns; residue names equal the UniProt sequence"
            ),
        }
    ]
    # Record the output file in the manifest.
    size, md5, sha = M.file_digests(OUT)
    rows.append(
        {
            "file": str(OUT),
            "source": "derived",
            "accessed_utc": M.utc_now(),
            "bytes": size,
            "md5": md5,
            "sha256": sha,
            "script": "data_pipeline/build_mtr3d_feature.py",
            "note": "MTR3D-AF2 score at 14 angstrom, UniProt numbering",
        }
    )
    # Append only rows that are new and report how many were added.
    print("manifest rows written:", M.append_rows(rows))


# Run only when executed as a script.
if __name__ == "__main__":
    # Build the table.
    main()
