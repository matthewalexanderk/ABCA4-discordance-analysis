"""Every analysis script imports without running the analysis."""
# importlib loads the scripts, which are not package modules.
import importlib.util

# sys.path must contain the sibling scripts for their cross-imports.
import sys

# Path locates the scripts relative to this test file.
from pathlib import Path

# pytest parametrises the test over the scripts.
import pytest

# Folder with the scripts.
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
# Scripts run by run_all.sh, each of which must define main().
RUN_ALL = [
    "run_concordance_models", "run_single_family_discordant",
    "run_position_check_all", "explain_concordant_discordant",
    "make_v2_figures", "make_comparison_decision_plots",
    "make_call_rate_tables", "run_sensitivity",
    "run_calibrated_cutoff_models",
]


@pytest.mark.parametrize("name", RUN_ALL)
def test_script_imports_and_has_main(name):
    """Importing the script defines main() and does not run it."""
    # The sibling scripts import each other by module name.
    sys.path.insert(0, str(SCRIPTS))
    try:
        # Load the script as a module.
        spec = importlib.util.spec_from_file_location(
            name, SCRIPTS / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        # Restore the import path.
        sys.path.remove(str(SCRIPTS))
    # The entry point exists and is callable.
    assert callable(getattr(module, "main", None))
