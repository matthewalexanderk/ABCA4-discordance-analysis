"""Download the MTR3D-AF2 per-protein table for ABCA4 and verify it.

The file is the per-residue MTR3D-AF2 table for transcript
ENST00000370225 (UniProt P78363). It is downloaded byte-exact into
``data/raw/mtr3daf2_P78363/`` and its SHA-256 is compared with the
digest recorded in ``data/manifest.csv`` when the analysis was run. A
different digest means the service now serves another version of the
table; the file is kept under an ``.unverified`` name and the script
stops with a non-zero exit status, so the analysis never silently uses
changed data.

Run from the repository root with
``python3 -I data_pipeline/fetch_mtr3d.py [--out-dir DIR] [--url URL]``.
``build_mtr3d_feature.py`` then turns the file into the model feature.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# argparse reads the command line.
import argparse

# hashlib computes the SHA-256 of the downloaded bytes.
import hashlib

# sys gives the exit status and the import path.
import sys

# urllib downloads the file.
import urllib.request

# Path handles file locations independently of the operating system.
from pathlib import Path

# Address of the per-protein download.
URL = (
    "https://biosig.lab.uq.edu.au/mtr3daf2/download_mtr/"
    "P78363/ENST00000370225"
)
# File name used throughout the repository.
NAME = "ENST00000370225_P78363_mtr_scores.txt"
# Default destination folder (not tracked by git).
OUT_DIR = Path("data/raw/mtr3daf2_P78363")
# SHA-256 of the table used for the results, as recorded in the
# manifest.
EXPECTED_SHA256 = (
    "7c2bf551c8219673eacf9068bed22183931e1f2cfc9984c41eb5f3f8e89af63a"
)
# Seconds to wait for the server.
TIMEOUT = 60


def download(url: str) -> bytes:
    """Return the bytes served at ``url``."""
    # Open the address and read the whole body.
    with urllib.request.urlopen(url, timeout=TIMEOUT) as response:
        return response.read()


def fetch(url: str, out_dir: Path, expected: str = EXPECTED_SHA256) -> int:
    """Download to ``out_dir`` and verify; return the exit status."""
    # Target path of the verified file.
    dest = out_dir / NAME
    # Never overwrite an existing file.
    if dest.exists():
        print(f"{dest} exists; remove it first to download again")
        return 1
    # Download the bytes and hash them.
    body = download(url)
    digest = hashlib.sha256(body).hexdigest()
    # Create the folder if needed.
    out_dir.mkdir(parents=True, exist_ok=True)
    # A matching digest means this is the table the results used.
    if digest == expected:
        dest.write_bytes(body)
        print(f"wrote {dest} ({len(body)} bytes); SHA-256 matches")
        return 0
    # Otherwise keep the bytes for inspection under another name.
    held = dest.with_name(dest.name + ".unverified")
    held.write_bytes(body)
    print(f"SHA-256 differs: got {digest}, expected {expected}")
    print(f"kept as {held}; the service may now serve another version")
    return 1


def main(argv: list[str]) -> int:
    """Parse the command line and fetch the table."""
    # Options for the address and the destination, mainly for testing.
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=URL)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args(argv[1:])
    # Download and verify.
    return fetch(args.url, args.out_dir)


# Run only when executed as a script.
if __name__ == "__main__":
    # Pass the exit status to the shell.
    sys.exit(main(sys.argv))
