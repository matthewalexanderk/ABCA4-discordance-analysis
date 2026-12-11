"""Download the AlphaMissense substitution file; extract ABCA4.

What it does, in order:

1. Streams ``AlphaMissense_aa_substitutions.tsv.gz`` from Zenodo
   record 10813168 into ``data/raw/alphamissense_zenodo_10813168/``
   (byte-exact, never edited afterwards), computing MD5 and SHA-256
   while it downloads. If the file is already there and its MD5 matches
   the Zenodo record, it is reused and not downloaded again.
2. Compares the MD5 with the value printed on the Zenodo record page. A
   download that does not match is discarded.
3. Streams the compressed file once more and keeps the rows whose
   UniProt accession is P78363 (ABCA4), writing them unchanged to
   ``data/derived/alphamissense_P78363.tsv``. The extract is written to
   a temporary file first and replaces the derived file only if the
   header and at least one row were found.
4. Appends one row per file to ``data/manifest.csv``.

Run from the repository root with
``python3 -I data_pipeline/fetch_alphamissense.py``. The raw file is
large (about 1.2 GB) and is not committed.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# gzip reads the compressed archive; hashlib computes the digests.
import gzip
import hashlib

# os replaces the derived file atomically; sys gives the exit status.
import os
import sys

# urllib streams the download.
import urllib.request

# Path handles file locations independently of the operating system.
from pathlib import Path

# Make the sibling module importable when run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Manifest helpers (imported after the path edit, hence noqa).
from manifest_utils import append_rows, digest, file_digests, utc_now  # noqa: E402

# Zenodo record and the file inside it.
RECORD_URL = "https://zenodo.org/records/10813168"
FILE_NAME = "AlphaMissense_aa_substitutions.tsv.gz"
DOWNLOAD_URL = f"{RECORD_URL}/files/{FILE_NAME}?download=1"
# MD5 as printed on the Zenodo record page (read 2026-10-25, register
# C10).
EXPECTED_MD5 = "b9ccb339e0de6cb0a8d1973ad2026576"
# UniProt accession of ABCA4.
ACCESSION = "P78363"

# Where the raw archive and the ABCA4 extract are kept.
RAW_DIR = Path("data/raw/alphamissense_zenodo_10813168")
DERIVED = Path("data/derived/alphamissense_P78363.tsv")
# Read size and progress-report interval, in bytes.
CHUNK = 1024 * 1024
PROGRESS_STEP = 100 * CHUNK


def download(url: str, dest: Path) -> tuple[int, str, str]:
    """Stream ``url`` to ``dest`` + ".part"; return the digests.

    Returns (bytes, md5, sha256). The caller renames the part file only
    after the digest has been checked.
    """
    # Running digests, byte count and the next progress mark.
    md5, sha = hashlib.md5(), hashlib.sha256()
    total = 0
    next_mark = PROGRESS_STEP
    # Partial file, renamed by the caller after verification.
    part = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(url, timeout=60) as response, \
            part.open("wb") as out:
        while True:
            # Read the next block; an empty block ends the stream.
            block = response.read(CHUNK)
            if not block:
                break
            # Write it and update the digests and the count.
            out.write(block)
            md5.update(block)
            sha.update(block)
            total += len(block)
            # Report progress every PROGRESS_STEP bytes.
            if total >= next_mark:
                print(f"  {total / 1e6:,.0f} MB", flush=True)
                next_mark += PROGRESS_STEP
    return total, md5.hexdigest(), sha.hexdigest()


def extract(raw: Path, out: Path, accession: str) -> tuple[int, list[str]]:
    """Copy the header and the ``accession`` rows from a gzipped TSV.

    The rows go to ``out`` + ".tmp" and replace ``out`` only when the
    header line and at least one matching row were found; otherwise the
    temporary file is removed and ``RuntimeError`` is raised.
    """
    # Temporary output, replaced atomically on success.
    tmp = out.with_suffix(out.suffix + ".tmp")
    rows = 0
    header: list[str] = []
    try:
        with gzip.open(raw, "rt", encoding="utf-8") as src, \
                tmp.open("w", encoding="utf-8", newline="") as dst:
            for line in src:
                # Skip comment lines of the release file.
                if line.startswith("#"):
                    continue
                fields = line.rstrip("\n").split("\t")
                if fields[0] == "uniprot_id":
                    # The header row is kept as it is.
                    header = fields
                    dst.write(line)
                elif fields[0] == accession:
                    # Keep the rows of the wanted protein.
                    dst.write(line)
                    rows += 1
        # An extract without a header or rows is unusable.
        if not header or rows == 0:
            raise RuntimeError(
                f"no usable extract: header found={bool(header)}, "
                f"rows for {accession}={rows}")
        os.replace(tmp, out)
    finally:
        # Never leave the temporary file behind.
        if tmp.exists():
            tmp.unlink()
    return rows, header


def main() -> int:
    """Fetch or reuse the archive, extract ABCA4, record files."""
    # Make sure the folders exist.
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    DERIVED.parent.mkdir(parents=True, exist_ok=True)
    raw = RAW_DIR / FILE_NAME
    accessed = utc_now()

    if raw.exists():
        # Reuse an existing archive if its MD5 matches the record.
        size, md5, sha = file_digests(raw)
        if md5 != EXPECTED_MD5:
            print(f"{raw} exists but its MD5 {md5} differs from "
                  f"{EXPECTED_MD5}; remove it to download again.")
            return 2
        print(f"Reusing {raw} (MD5 matches the Zenodo record)")
    else:
        # Download, then keep the file only if the MD5 matches.
        print(f"Downloading {DOWNLOAD_URL}")
        size, md5, sha = download(DOWNLOAD_URL, raw)
        part = raw.with_suffix(raw.suffix + ".part")
        print(f"bytes={size} md5={md5} expected={EXPECTED_MD5} "
              f"match={md5 == EXPECTED_MD5}")
        if md5 != EXPECTED_MD5:
            part.unlink()
            print("MD5 does not match the Zenodo record; the download was "
                  "discarded. Rerun to try again.")
            return 2
        part.rename(raw)
    print(f"sha256={sha}")

    # Extract the ABCA4 rows and fingerprint the extract.
    rows, header = extract(raw, DERIVED, ACCESSION)
    print(f"extracted {rows} rows for {ACCESSION}; columns={header}")
    derived_bytes = DERIVED.read_bytes()
    derived_md5, derived_sha = digest(derived_bytes)

    # Record both files in the manifest.
    append_rows([
        {
            "file": str(raw), "source": "Zenodo record 10813168 (v3)",
            "url": DOWNLOAD_URL, "accessed_utc": accessed, "bytes": size,
            "md5": md5, "sha256": sha, "licence": "CC BY 4.0 (record page)",
            "version": "v3, published 2023-09-19",
            "script": "data_pipeline/fetch_alphamissense.py",
            "note": "same md5 as record 8208688 (v1, CC BY-NC-SA)",
        },
        {
            "file": str(DERIVED),
            "source": f"rows for {ACCESSION} from the file above",
            "accessed_utc": accessed, "bytes": len(derived_bytes),
            "md5": derived_md5, "sha256": derived_sha,
            "licence": "CC BY 4.0 (record page)", "version": "derived",
            "script": "data_pipeline/fetch_alphamissense.py",
            "note": f"{rows} rows",
        },
    ])
    return 0


# Run only when executed as a script.
if __name__ == "__main__":
    # Pass the exit status to the shell.
    sys.exit(main())
