"""Tests for the comparison helper in replay_derivations.py."""
# importlib loads the script, which is not an importable package module.
import importlib.util

# Path locates the script relative to this test file.
from pathlib import Path

# Location of the script under test.
SCRIPT = (Path(__file__).resolve().parents[1]
          / "data_pipeline" / "replay_derivations.py")
# Build a module spec from the file path.
SPEC = importlib.util.spec_from_file_location("replay_derivations", SCRIPT)
# Create the module object from the spec.
replay = importlib.util.module_from_spec(SPEC)
# Execute the script's top-level code so its functions exist.
SPEC.loader.exec_module(replay)


def make_roots(tmp_path, monkeypatch):
    """Point the module at a temporary tree; return both roots."""
    # Committed copy and rebuilt copy of the same relative path.
    root, work = tmp_path / "root", tmp_path / "work"
    (root / "data").mkdir(parents=True)
    (work / "data").mkdir(parents=True)
    # The module compares against its ROOT.
    monkeypatch.setattr(replay, "ROOT", root)
    return root, work


def test_identical_file_passes(tmp_path, monkeypatch):
    """A rebuilt file with the same bytes passes."""
    # Committed and rebuilt trees.
    root, work = make_roots(tmp_path, monkeypatch)
    # Same bytes on both sides.
    (root / "data/t.csv").write_bytes(b"a,b\n1,2\n")
    (work / "data/t.csv").write_bytes(b"a,b\n1,2\n")
    assert replay.same(work, "data/t.csv") == "PASS"


def test_changed_file_fails(tmp_path, monkeypatch):
    """Negative control: one changed byte fails."""
    # Committed and rebuilt trees.
    root, work = make_roots(tmp_path, monkeypatch)
    # Bytes differ in the last digit.
    (root / "data/t.csv").write_bytes(b"a,b\n1,2\n")
    (work / "data/t.csv").write_bytes(b"a,b\n1,3\n")
    assert replay.same(work, "data/t.csv").startswith("FAIL")


def test_missing_rebuilt_file_fails(tmp_path, monkeypatch):
    """A step that wrote nothing fails instead of passing silently."""
    # Committed and rebuilt trees.
    root, work = make_roots(tmp_path, monkeypatch)
    # Only the committed side exists.
    (root / "data/t.csv").write_bytes(b"a\n")
    assert replay.same(work, "data/t.csv") == "FAIL (not written)"
