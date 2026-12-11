"""Record the manually exported ESM1b score file in the manifest.

The ESM1b scores come from a manual export of the Hugging Face space
``ntranoslab/esm_variants``, so there is nothing to download. This
script hashes the file kept under ``data/raw/esm1b_hf_export/`` and
writes its manifest row (``data/manifest.csv``), so the row is
reproducible from the repository.

Run from the repository root with, for example,
``python3 -I data_pipeline/record_esm1b_export.py --exported-utc
2026-10-25T10:34:32Z`` where the timestamp is the time of the export
(an ISO UTC string).
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# argparse reads the command line; re checks the time format.
import argparse
import re

# sys gives the exit status and the import path.
import sys

# Path handles file locations independently of the operating system.
from pathlib import Path

# Make the sibling module importable when run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Manifest helpers (imported after the path edit, hence noqa).
from manifest_utils import append_rows, digest  # noqa: E402

# Default location of the exported file.
DEFAULT_FILE = Path("data/raw/esm1b_hf_export/esm1b_P78363_hf_export.csv")
# An ISO time in UTC, to the second.
ISO_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def main() -> int:
    """Hash the exported file and write its manifest row."""
    # Options: the export time and, optionally, the file.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exported-utc", required=True,
                        help="export time, ISO UTC (YYYY-MM-DDTHH:MM:SSZ)")
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE)
    args = parser.parse_args()
    # The time must be in the ISO UTC format.
    if not ISO_UTC.match(args.exported_utc):
        parser.error("--exported-utc must look like 2026-10-25T10:34:32Z")
    # Digests and row count of the file (the header line is not a row).
    data = args.file.read_bytes()
    md5, sha = digest(data)
    rows = data.count(b"\n") - 1
    # Write the manifest row unless it is already recorded.
    written = append_rows([{
        "file": str(args.file),
        "source": "ESM1b score export from Hugging Face space "
                  "ntranoslab/esm_variants, exported by the user (confirmed "
                  "by the user on 2026-10-25)",
        "url": "https://huggingface.co/spaces/ntranoslab/esm_variants",
        "accessed_utc": args.exported_utc, "bytes": len(data), "md5": md5,
        "sha256": sha, "licence": "cc-by-nc-4.0 (space README)",
        "version": "export for P78363",
        "script": "data_pipeline/record_esm1b_export.py",
        "note": f"{rows} rows; copied unchanged; export route not recorded",
    }])
    print(f"manifest rows written: {written}")
    return 0


# Run only when executed as a script.
if __name__ == "__main__":
    # Pass the exit status to the shell.
    sys.exit(main())
