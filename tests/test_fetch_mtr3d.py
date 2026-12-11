"""Tests for data_pipeline/fetch_mtr3d.py (no network used)."""
# hashlib builds the expected digest of the test bytes.
import hashlib

# importlib loads the script, which is not an importable package module.
import importlib.util

# Path locates the script relative to this test file.
from pathlib import Path

# Location of the script under test.
SCRIPT = (Path(__file__).resolve().parents[1]
          / "data_pipeline" / "fetch_mtr3d.py")
# Build a module spec from the file path.
SPEC = importlib.util.spec_from_file_location("fetch_mtr3d", SCRIPT)
# Create the module object from the spec.
fetch_mtr3d = importlib.util.module_from_spec(SPEC)
# Execute the script's top-level code so its functions exist.
SPEC.loader.exec_module(fetch_mtr3d)

# Small stand-in for the served table.
BODY = b"transcript,xid\nENST00000370225,1\n"


def serve(tmp_path):
    """Write BODY to a file and return its file:// address."""
    # The stand-in "server" file.
    source = tmp_path / "served.txt"
    source.write_bytes(BODY)
    # Address of that file.
    return source.as_uri()


def test_matching_digest_is_kept(tmp_path):
    """A download with the expected SHA-256 is kept."""
    # Digest of the stand-in table.
    expected = hashlib.sha256(BODY).hexdigest()
    # Destination folder of the download.
    out = tmp_path / "raw"
    # Fetch and verify.
    status = fetch_mtr3d.fetch(serve(tmp_path), out, expected)
    # Success, and the verified file exists.
    assert status == 0
    assert (out / fetch_mtr3d.NAME).read_bytes() == BODY


def test_changed_digest_is_held_back(tmp_path):
    """Negative control: another digest keeps the file as unverified."""
    # Destination folder of the download.
    out = tmp_path / "raw"
    # Fetch with a digest that does not match.
    status = fetch_mtr3d.fetch(serve(tmp_path), out, "0" * 64)
    # Failure, the verified name is absent, the held name exists.
    assert status == 1
    assert not (out / fetch_mtr3d.NAME).exists()
    assert (out / (fetch_mtr3d.NAME + ".unverified")).exists()


def test_existing_file_is_never_overwritten(tmp_path):
    """An existing file stops the script before any download."""
    # Destination folder, created in advance.
    out = tmp_path / "raw"
    out.mkdir()
    # A file already in place.
    (out / fetch_mtr3d.NAME).write_bytes(b"keep me")
    # The fetch refuses and leaves the file alone.
    status = fetch_mtr3d.fetch(serve(tmp_path), out, "0" * 64)
    assert status == 1
    assert (out / fetch_mtr3d.NAME).read_bytes() == b"keep me"
