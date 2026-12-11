"""Fetch the UniProt entry for ABCA4 (P78363); derive the tables.

What it does:

1. Downloads the entry as JSON and as FASTA from the UniProt REST API
   into ``data/raw/uniprot_P78363/`` (byte-exact), recording the
   release headers the server sends.
2. Writes the canonical sequence to
   ``data/derived/uniprot_P78363.fasta`` and every positional feature
   (domains, topology, transmembrane segments, regions, motifs, sites)
   to ``data/derived/uniprot_P78363_features.csv``.
3. Appends manifest rows to ``data/manifest.csv``.

Run from the repository root with
``python3 -I data_pipeline/fetch_uniprot.py``. UniProt content changes
between releases, so the access time and release are recorded and the
raw bytes are kept.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# csv and json write and read the tables; sys gives the exit status.
import csv
import json
import sys

# urllib makes the requests.
import urllib.request

# Path handles file locations independently of the operating system.
from pathlib import Path

# Make the sibling module importable when run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Manifest helpers (imported after the path edit, hence noqa).
from manifest_utils import append_rows, digest, utc_now  # noqa: E402

# Protein, API address and output locations.
ACCESSION = "P78363"
BASE = f"https://rest.uniprot.org/uniprotkb/{ACCESSION}"
RAW_DIR = Path(f"data/raw/uniprot_{ACCESSION}")
FASTA_OUT = Path(f"data/derived/uniprot_{ACCESSION}.fasta")
FEATURES_OUT = Path(f"data/derived/uniprot_{ACCESSION}_features.csv")
# Licence note recorded in the manifest.
LICENCE = "CC BY 4.0 (UniProt; check the UniProt site before archiving)"


def get(url: str) -> tuple[bytes, dict[str, str]]:
    """Return the body and lower-cased response headers for ``url``."""
    with urllib.request.urlopen(url, timeout=60) as response:
        # Header names are lower-cased for easy lookup.
        headers = {k.lower(): v for k, v in response.headers.items()}
        return response.read(), headers


def feature_rows(entry: dict) -> list[dict]:
    """Flatten the positional features of a UniProt JSON entry."""
    # One row per feature that has a defined position.
    rows = []
    for feature in entry.get("features", []):
        # Start and end residue of the feature.
        location = feature.get("location", {})
        start = location.get("start", {}).get("value")
        end = location.get("end", {}).get("value")
        # Skip features without a defined position.
        if start is None or end is None:
            continue
        rows.append({
            "type": feature.get("type", ""),
            "start": start,
            "end": end,
            "description": feature.get("description", ""),
        })
    return rows


def main() -> int:
    """Download the entry, derive the tables and record the files."""
    # Make sure the folders exist.
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    FASTA_OUT.parent.mkdir(parents=True, exist_ok=True)
    json_path = RAW_DIR / f"{ACCESSION}.json"
    fasta_path = RAW_DIR / f"{ACCESSION}.fasta"
    # Never overwrite an earlier download.
    if json_path.exists() or fasta_path.exists():
        print(f"{RAW_DIR} already holds a download; remove it to refetch.")
        return 1

    # Download the entry in both formats and keep the raw bytes.
    accessed = utc_now()
    json_bytes, json_headers = get(f"{BASE}.json")
    fasta_bytes, fasta_headers = get(f"{BASE}.fasta")
    json_path.write_bytes(json_bytes)
    fasta_path.write_bytes(fasta_bytes)

    # Release and entry versions, and the sequence from the JSON.
    entry = json.loads(json_bytes)
    audit = entry.get("entryAudit", {})
    release = json_headers.get("x-uniprot-release", "unknown")
    release_date = json_headers.get("x-uniprot-release-date", "unknown")
    sequence = entry["sequence"]["value"]
    length = entry["sequence"]["length"]
    # The FASTA sequence must equal the JSON sequence.
    fasta_sequence = "".join(
        line.strip() for line in fasta_bytes.decode().splitlines()
        if not line.startswith(">")
    )
    assert fasta_sequence == sequence, "FASTA and JSON sequences differ"
    assert len(sequence) == length, "sequence length differs from the entry"

    # Write the derived sequence and feature table.
    FASTA_OUT.write_text(f">{ACCESSION}\n{sequence}\n", encoding="utf-8")
    feature_list = feature_rows(entry)
    with FEATURES_OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["type", "start", "end", "description"])
        writer.writeheader()
        writer.writerows(feature_list)

    # Record the UniProt version the data came from.
    version = (
        f"UniProt release {release} ({release_date}); entry version "
        f"{audit.get('entryVersion')}; sequence version "
        f"{audit.get('sequenceVersion')}; last annotation update "
        f"{audit.get('lastAnnotationUpdateDate')}"
    )
    print(version)
    print(f"sequence length {length}; {len(feature_list)} positional features")

    # Record the four files in the manifest.
    rows = []
    for path, data, url, source, note in (
        (json_path, json_bytes, f"{BASE}.json", "UniProt REST API", ""),
        (fasta_path, fasta_bytes, f"{BASE}.fasta", "UniProt REST API", ""),
        (FASTA_OUT, FASTA_OUT.read_bytes(), "", f"derived from {json_path}",
         f"canonical sequence, {length} residues"),
        (FEATURES_OUT, FEATURES_OUT.read_bytes(), "",
         f"derived from {json_path}",
         f"{len(feature_list)} positional features"),
    ):
        md5, sha = digest(data)
        rows.append({
            "file": str(path), "source": source, "url": url,
            "accessed_utc": accessed, "bytes": len(data), "md5": md5,
            "sha256": sha, "licence": LICENCE,
            "version": version if not url == "" else "derived",
            "script": "data_pipeline/fetch_uniprot.py", "note": note,
        })
    append_rows(rows)
    return 0


# Run only when executed as a script.
if __name__ == "__main__":
    # Pass the exit status to the shell.
    sys.exit(main())
