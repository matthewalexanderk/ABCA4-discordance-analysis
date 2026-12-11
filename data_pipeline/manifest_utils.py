"""Shared helpers for writing ``data/manifest.csv``.

Every script in this folder records the files it creates through
``append_rows`` so that the manifest has one place that defines its
columns and never gains duplicate rows when a script is rerun.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# csv reads and writes the manifest.
import csv

# hashlib computes the MD5 and SHA-256 digests.
import hashlib

# datetime gives the access time in UTC.
from datetime import datetime, timezone

# Path handles file locations independently of the operating system.
from pathlib import Path

# Default location of the manifest, relative to the repository root.
MANIFEST = Path("data/manifest.csv")
# Columns of the manifest, in order.
FIELDS = [
    "file", "source", "url", "accessed_utc", "bytes", "md5", "sha256",
    "licence", "version", "script", "note",
]
# Fields every row must have.
REQUIRED = ("file", "sha256")
# Files are read in blocks of this many bytes.
CHUNK = 1024 * 1024


def utc_now() -> str:
    """Return the current UTC time to the second as an ISO string."""
    # Format the current UTC time without fractions of a second.
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def digest(data: bytes) -> tuple[str, str]:
    """Return (md5, sha256) hex digests of ``data``."""
    # Both digests of the same bytes.
    return hashlib.md5(data).hexdigest(), hashlib.sha256(data).hexdigest()


def file_digests(path: Path) -> tuple[int, str, str]:
    """Return (bytes, md5, sha256) of a file, read in chunks."""
    # Running digests and the byte count.
    md5, sha = hashlib.md5(), hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        # Read block by block so that large files fit in memory.
        for block in iter(lambda: handle.read(CHUNK), b""):
            md5.update(block)
            sha.update(block)
            size += len(block)
    return size, md5.hexdigest(), sha.hexdigest()


def append_rows(rows: list[dict], manifest: Path = MANIFEST) -> int:
    """Append rows whose (file, sha256) pair is not yet recorded.

    Each row must have ``file`` and ``sha256`` and may only use the keys
    in ``FIELDS``; anything else raises ``ValueError`` before anything
    is written. Missing optional fields are written empty. A row
    repeated within one call, or already in the manifest, is written
    once. Returns the number of rows written.
    """
    # Check every row before writing anything.
    for row in rows:
        # Only known columns are allowed.
        unknown = set(row) - set(FIELDS)
        if unknown:
            raise ValueError(f"unknown manifest fields: {sorted(unknown)}")
        # The required fields must be present and non-empty.
        missing = [key for key in REQUIRED if not row.get(key)]
        if missing:
            raise ValueError(f"manifest row lacks {missing}: {row}")

    # Pairs (file, sha256) already recorded.
    existing: set[tuple[str, str]] = set()
    # An empty or missing manifest needs a header.
    has_content = manifest.exists() and manifest.stat().st_size > 0
    if has_content:
        with manifest.open(newline="", encoding="utf-8") as handle:
            existing = {(r["file"], r["sha256"])
                        for r in csv.DictReader(handle)}
    # Make sure the folder exists, then append.
    manifest.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    with manifest.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        # Header only for a new manifest.
        if not has_content:
            writer.writeheader()
        for row in rows:
            # Skip a row already recorded.
            key = (row["file"], row["sha256"])
            if key in existing:
                continue
            # Write the row with every field in column order.
            writer.writerow({field: row.get(field, "") for field in FIELDS})
            existing.add(key)
            written += 1
    return written
