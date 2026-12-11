"""Tests for scripts/verify_outputs.py, including a negative control."""
# importlib loads the script, which is not an importable package module.
import importlib.util

# Path locates the script relative to this test file.
from pathlib import Path

# Location of the script under test.
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "verify_outputs.py"
# Build a module spec from the file path.
SPEC = importlib.util.spec_from_file_location("verify_outputs", SCRIPT)
# Create the module object from the spec.
verify = importlib.util.module_from_spec(SPEC)
# Execute the script's top-level code so its functions exist.
SPEC.loader.exec_module(verify)


def write_results(folder: Path) -> None:
    """Write two small CSVs and a matching hash list into ``folder``."""
    # First result file.
    (folder / "a.csv").write_text("x\n1\n")
    # Second result file.
    (folder / "b.csv").write_text("x\n2\n")
    # Hash list in the same layout as results/output_hashes.csv.
    rows = [",sha256"] + [
        f"{name},{verify.sha256_of(folder / name)}"
        for name in ("a.csv", "b.csv")
    ]
    # Save the hash list.
    (folder / "output_hashes.csv").write_text("\n".join(rows) + "\n")


def test_clean_folder_passes(tmp_path):
    """Unchanged files give exit status 0."""
    # Create matching files and hashes.
    write_results(tmp_path)
    # The comparison must succeed.
    assert verify.main(["prog", str(tmp_path)]) == 0


def test_one_byte_change_fails(tmp_path):
    """Negative control: changing one byte must give exit status 1."""
    # Create matching files and hashes.
    write_results(tmp_path)
    # Change one byte of one file.
    (tmp_path / "a.csv").write_text("x\n9\n")
    # The comparison must now fail and name the file.
    assert verify.main(["prog", str(tmp_path)]) == 1
    assert verify.compare(tmp_path)["different"] == ["a.csv"]


def test_missing_and_unlisted_files_fail(tmp_path):
    """A deleted file and an extra file are both reported."""
    # Create matching files and hashes.
    write_results(tmp_path)
    # Remove a listed file.
    (tmp_path / "b.csv").unlink()
    # Add a file that is not listed.
    (tmp_path / "c.csv").write_text("x\n3\n")
    # Compare and check both problems are found.
    outcome = verify.compare(tmp_path)
    assert outcome["missing"] == ["b.csv"]
    assert outcome["unlisted"] == ["c.csv"]
