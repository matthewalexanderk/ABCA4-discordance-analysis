"""Tests for scripts/check_comments.py."""
# importlib loads the script, which is not an importable package module.
import importlib.util

# Path locates the script relative to this test file.
from pathlib import Path

# Location of the script under test.
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_comments.py"
# Build a module spec from the file path.
SPEC = importlib.util.spec_from_file_location("check_comments", SCRIPT)
# Create the module object from the spec.
checker = importlib.util.module_from_spec(SPEC)
# Execute the script's top-level code so its functions exist.
SPEC.loader.exec_module(checker)


def test_commented_code_passes(tmp_path):
    """Inline, preceding-block and docstring comments all count."""
    # A file where every statement is covered.
    src = (
        '"""Module docstring."""\n'
        "# Two statements under one comment.\n"
        "a = 1\n"
        "b = 2\n"
        "c = 3  # inline\n"
        "\n"
        "def f():\n"
        '    """Documented."""\n'
        "    # Return a value.\n"
        "    return a\n"
    )
    path = tmp_path / "ok.py"
    path.write_text(src)
    # No statement is reported.
    assert checker.check(path) == []


def test_uncommented_code_fails(tmp_path):
    """Negative control: a statement after a blank line is reported."""
    # The second statement follows a blank line and has no comment.
    src = "# Commented.\na = 1\n\nb = 2\n"
    path = tmp_path / "bad.py"
    path.write_text(src)
    # Line 4 is reported and the exit status is 1.
    assert checker.check(path) == [4]
    assert checker.main(["prog", str(path)]) == 1
