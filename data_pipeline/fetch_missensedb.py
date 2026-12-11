"""Fetch the MissenseDB v2 records for ABCA4 (P78363) by residue.

MissenseDB's bulk TSV for a protein holds only per-position averages, so
the per-substitution scores come from the single-position endpoint
(``/api/db/position/P78363/<n>``) for n = 1 .. sequence length. The
script:

1. Reads the sequence length from the derived UniProt FASTA (run
   ``fetch_uniprot.py`` first).
2. Downloads the database info, the bulk TSV and every position record
   into ``data/raw/missensedb_P78363/`` (the position records are
   collected into one JSON file keyed by position; this is the parsed
   API response, not per-request raw bytes).
3. Writes the raw AlphaMissense score of every substitution to
   ``data/derived/missensedb_am_scores_P78363.tsv``.
4. Appends manifest rows to ``data/manifest.csv``.

Run from the repository root with
``python3 -I data_pipeline/fetch_missensedb.py``. It makes about 2,300
small requests with four workers and retries.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# csv and json write the tables; sys gives the exit status.
import csv
import json
import sys

# time spaces out retries; urllib makes the requests.
import time
import urllib.request

# A small pool of threads makes the requests in parallel.
from concurrent.futures import ThreadPoolExecutor

# Path handles file locations independently of the operating system.
from pathlib import Path

# Make the sibling module importable when run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Manifest helpers (imported after the path edit, hence noqa).
from manifest_utils import append_rows, digest, utc_now  # noqa: E402

# Protein and API address.
ACCESSION = "P78363"
API = "https://biosig.lab.uq.edu.au/missense_db/api/db"
# Input sequence, raw responses and derived score table.
FASTA = Path(f"data/derived/uniprot_{ACCESSION}.fasta")
RAW_DIR = Path(f"data/raw/missensedb_{ACCESSION}")
DERIVED = Path(f"data/derived/missensedb_am_scores_{ACCESSION}.tsv")
# Parallel requests and retries per request.
WORKERS = 4
RETRIES = 4
# Licence note recorded in the manifest.
LICENCE = ("CC BY 4.0 for the database; AlphaMissense scores keep their own "
           "licence (Zenodo v2 record 22792261)")


def get(url: str) -> bytes:
    """Return the body of ``url``, retrying on transient failures."""
    # Try the request up to RETRIES times.
    for attempt in range(RETRIES):
        try:
            # Open the address and read the whole body.
            with urllib.request.urlopen(url, timeout=60) as response:
                return response.read()
        except Exception:
            # Give up after the last attempt; otherwise wait and retry.
            if attempt == RETRIES - 1:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("unreachable")


def fetch_position(position: int) -> tuple[int, list]:
    """Fetch one position record; return (position, parsed JSON)."""
    # Request the record and parse the JSON body.
    return position, json.loads(get(f"{API}/position/{ACCESSION}/{position}"))


def main() -> int:
    """Fetch every position record and derive the score table."""
    # Sequence length from the derived UniProt FASTA.
    sequence = "".join(
        line.strip() for line in FASTA.read_text().splitlines()
        if not line.startswith(">"))
    length = len(sequence)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    positions_path = RAW_DIR / f"positions_{ACCESSION}.json"
    # Never overwrite an earlier download.
    if positions_path.exists():
        print(f"{RAW_DIR} already holds a download; remove it to refetch.")
        return 1

    # Database information and the per-position bulk table.
    accessed = utc_now()
    info = get(f"{API}/info")
    bulk = get(f"{API}/position/{ACCESSION}?format=tsv")
    (RAW_DIR / "info.json").write_bytes(info)
    (RAW_DIR / f"bulk_{ACCESSION}.tsv").write_bytes(bulk)

    # One request per residue, made by a small pool of workers.
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = dict(pool.map(fetch_position, range(1, length + 1)))
    records = {str(p): results[p] for p in sorted(results)}
    positions_bytes = json.dumps(records, sort_keys=True).encode()
    positions_path.write_bytes(positions_bytes)

    # Derive the raw AlphaMissense score of every substitution.
    rows_written = 0
    with DERIVED.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["protein_variant", "am_score"])
        for position in range(1, length + 1):
            # Each position has exactly one record.
            record = records[str(position)]
            assert len(record) == 1, (
                f"position {position}: {len(record)} records")
            entry = record[0]
            # The record must belong to this position and residue.
            assert entry["position"] == position
            assert entry["ref_aa"] == sequence[position - 1]
            # One row per alternative residue.
            for alt in sorted(entry["am_scores"]):
                writer.writerow([f"{entry['ref_aa']}{position}{alt}",
                                 entry["am_scores"][alt]])
                rows_written += 1
    print(f"positions {length}; substitutions {rows_written}")

    # Record the four files in the manifest.
    version = f"MissenseDB live API (see info.json), fetched {accessed}"
    rows = []
    for path, data, url, note in (
        (RAW_DIR / "info.json", info, f"{API}/info", "database info"),
        (RAW_DIR / f"bulk_{ACCESSION}.tsv", bulk,
         f"{API}/position/{ACCESSION}?format=tsv", "per-position loads"),
        (positions_path, positions_bytes,
         f"{API}/position/{ACCESSION}/<1..{length}>",
         "responses collected by position and re-serialised with "
         "json.dumps(sort_keys=True); the hash is of this file, not of the "
         "server's bytes"),
        (DERIVED, DERIVED.read_bytes(), "",
         f"{rows_written} raw AlphaMissense scores from the position records"),
    ):
        md5, sha = digest(data)
        rows.append({
            "file": str(path), "source": "MissenseDB API", "url": url,
            "accessed_utc": accessed, "bytes": len(data), "md5": md5,
            "sha256": sha, "licence": LICENCE, "version": version,
            "script": "data_pipeline/fetch_missensedb.py", "note": note,
        })
    append_rows(rows)
    return 0


# Run only when executed as a script.
if __name__ == "__main__":
    # Pass the exit status to the shell.
    sys.exit(main())
