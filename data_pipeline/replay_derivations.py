"""Rebuild the derived data tables offline from the saved raw files.

The pipeline scripts download raw data and then derive tables from it.
This script runs the real scripts in a scratch workspace with the
network calls replaced by reads of the saved raw files ("replay"), and
compares every table they write byte for byte with the committed table
in ``data/derived/``. It takes a minute or two and needs no network, so
a change in the derivation code or in a derived table is caught without
downloading anything again.

A step whose raw files are not available is reported as SKIPPED, never
as passed. Large raw files (the AlphaMissense archive, the MissenseDB
responses, the MTR3D-AF2 table) are not tracked by git; point
``--raw-dir`` at a folder that holds them. The ESM1b recomputation is
not replayed because it needs the model weights and hours of CPU time.

Usage: python3 -I data_pipeline/replay_derivations.py [--raw-dir DIR]
Exit status 0 when no step fails.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# argparse reads the command line.
import argparse

# contextlib restores the working directory after each step.
import contextlib

# importlib loads the pipeline scripts by file name.
import importlib.util

# json re-serialises MissenseDB records as the fetch script does.
import json

# os changes the working directory.
import os

# shutil copies input files into the workspace.
import shutil

# sys gives the exit status and the import path.
import sys

# tempfile makes the scratch workspace.
import tempfile

# Path handles file locations independently of the operating system.
from pathlib import Path

# The repository root, two levels above this file.
ROOT = Path(__file__).resolve().parents[1]
# The pipeline scripts import each other by module name.
sys.path.insert(0, str(Path(__file__).resolve().parent))
# Accession of the protein.
ACC = "P78363"


def load(name: str):
    """Import a pipeline script by file name."""
    # Build and execute a module from the script path.
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "data_pipeline" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@contextlib.contextmanager
def working_directory(path: Path):
    """Change into ``path`` for the duration of a ``with`` block."""
    # Remember where we were.
    before = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        # Always return, even after an error.
        os.chdir(before)


def same(workspace: Path, relative: str) -> str:
    """Compare a rebuilt file with the committed one."""
    # Rebuilt and committed copies of the same relative path.
    new, old = workspace / relative, ROOT / relative
    if not new.exists():
        return "FAIL (not written)"
    if new.read_bytes() == old.read_bytes():
        return "PASS"
    return "FAIL (bytes differ)"


def quiet(function, *args):
    """Call ``function`` and discard what it prints."""
    # Send standard output to the null device while the step runs.
    with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink):
        return function(*args)


def step_uniprot(work: Path, raw: Path) -> dict[str, str]:
    """Replay fetch_uniprot with the saved UniProt entry."""
    # The saved entry in both formats.
    source = raw / f"uniprot_{ACC}"
    if not (source / f"{ACC}.json").exists():
        return {"uniprot": "SKIPPED (raw files not found)"}
    module = load("fetch_uniprot")
    saved = {".json": (source / f"{ACC}.json").read_bytes(),
             ".fasta": (source / f"{ACC}.fasta").read_bytes()}
    # Serve the saved bytes instead of calling the server.
    module.get = lambda url: (saved[Path(url).suffix], {})
    with working_directory(work):
        status = quiet(module.main)
    results = {"uniprot (exit status)": "PASS" if status == 0 else "FAIL"}
    for name in (f"uniprot_{ACC}.fasta", f"uniprot_{ACC}_features.csv"):
        results[name] = same(work, f"data/derived/{name}")
    return results


def step_alphamissense(work: Path, raw: Path) -> dict[str, str]:
    """Replay fetch_alphamissense with the saved archive."""
    # The saved archive folder.
    source = raw / "alphamissense_zenodo_10813168"
    if not source.exists():
        return {"alphamissense": "SKIPPED (raw files not found)"}
    module = load("fetch_alphamissense")
    # Link the archive so that the script reuses it after an MD5 check.
    target = work / "data/raw/alphamissense_zenodo_10813168"
    target.symlink_to(source.resolve())
    with working_directory(work):
        status = quiet(module.main)
    results = {"alphamissense (exit status)":
               "PASS" if status == 0 else "FAIL"}
    results["alphamissense_P78363.tsv"] = same(
        work, f"data/derived/alphamissense_{ACC}.tsv")
    return results


def step_missensedb(work: Path, raw: Path) -> dict[str, str]:
    """Replay fetch_missensedb with the saved API responses."""
    # The saved responses.
    source = raw / f"missensedb_{ACC}"
    if not (source / f"positions_{ACC}.json").exists():
        return {"missensedb": "SKIPPED (raw files not found)"}
    module = load("fetch_missensedb")
    records = json.loads((source / f"positions_{ACC}.json").read_bytes())
    info = (source / "info.json").read_bytes()
    bulk = (source / f"bulk_{ACC}.tsv").read_bytes()

    def serve(url: str) -> bytes:
        """Return the saved response for ``url``."""
        # Database information and the per-position table.
        if url.endswith("/info"):
            return info
        if url.endswith("format=tsv"):
            return bulk
        # A single position record.
        return json.dumps(records[url.rsplit("/", 1)[1]]).encode()

    # Serve saved bytes instead of calling the API.
    module.get = serve
    with working_directory(work):
        status = quiet(module.main)
    results = {"missensedb (exit status)": "PASS" if status == 0 else "FAIL"}
    results["missensedb_am_scores_P78363.tsv"] = same(
        work, f"data/derived/missensedb_am_scores_{ACC}.tsv")
    # The collected positions file is rewritten, so compare it with the
    # saved one as well.
    rebuilt = work / f"data/raw/missensedb_{ACC}/positions_{ACC}.json"
    saved = source / f"positions_{ACC}.json"
    results["positions_P78363.json (re-serialised)"] = (
        "PASS" if rebuilt.read_bytes() == saved.read_bytes()
        else "FAIL (bytes differ)")
    return results


def step_domain_flags(work: Path) -> dict[str, str]:
    """Rebuild the domain indicators from the rebuilt UniProt tables."""
    # Import the real script.
    module = load("build_domain_flags")
    # Run it inside the workspace and keep only its exit status.
    with working_directory(work):
        status = quiet(module.main)
    # Exit status and the byte comparison of the table it wrote.
    return {"domain_flags (exit status)": "PASS" if status == 0 else "FAIL",
            "domain_flags_P78363.csv": same(
                work, f"data/derived/domain_flags_{ACC}.csv")}


def step_mtr3d(work: Path, raw: Path) -> dict[str, str]:
    """Rebuild the MTR3D-AF2 feature from the saved table."""
    # The saved table.
    source = raw / f"mtr3daf2_{ACC}"
    if not source.exists():
        return {"mtr3d": "SKIPPED (raw files not found)"}
    module = load("build_mtr3d_feature")
    target = work / f"data/raw/mtr3daf2_{ACC}"
    target.symlink_to(source.resolve())
    with working_directory(work):
        quiet(module.main)
    return {"mtr3d_af2_P78363.csv": same(
        work, f"data/derived/mtr3d_af2_{ACC}.csv")}


def step_esm1b_calls(work: Path) -> dict[str, str]:
    """Rebuild the per-variant ESM1b call table."""
    # The recomputed scores and the catalogue export are inputs here.
    for relative in (f"data/derived/esm1b_recomputed_{ACC}.csv",
                     f"data/raw/esm1b_hf_export/esm1b_{ACC}_hf_export.csv"):
        (work / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / relative, work / relative)
    module = load("list_esm1b_calls")
    with working_directory(work):
        status = quiet(module.main)
    return {"esm1b_calls (exit status)": "PASS" if status == 0 else "FAIL",
            "esm1b_calls_supplied_variants.csv": same(
                work, "data/derived/esm1b_calls_supplied_variants.csv")}


def main(argv: list[str]) -> int:
    """Run every replay step and report the verdicts."""
    # One option: where the saved raw files are.
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data/raw")
    args = parser.parse_args(argv[1:])
    # Absolute path of the raw folder.
    raw = args.raw_dir.expanduser().resolve()
    # Scratch workspace, removed when the block ends.
    with tempfile.TemporaryDirectory(prefix="abca4_replay_") as scratch:
        work = Path(scratch)
        # Folders and inputs the steps expect.
        for folder in ("data/derived", "data/raw", "inputs"):
            (work / folder).mkdir(parents=True, exist_ok=True)
        table = "inputs/ABCA4_mutations_annotated_with_features.csv"
        shutil.copy(ROOT / table, work / table)
        (work / "data/manifest.csv").write_text("")
        results: dict[str, str] = {}
        # Steps run in pipeline order; later steps use earlier outputs.
        results.update(step_uniprot(work, raw))
        results.update(step_alphamissense(work, raw))
        results.update(step_missensedb(work, raw))
        results.update(step_domain_flags(work))
        results.update(step_mtr3d(work, raw))
        results.update(step_esm1b_calls(work))
    # Report one line per check.
    width = max(len(name) for name in results)
    for name, verdict in results.items():
        print(f"{name.ljust(width)}  {verdict}")
    failed = [n for n, v in results.items() if v.startswith("FAIL")]
    skipped = [n for n, v in results.items() if v.startswith("SKIPPED")]
    print(f"{len(failed)} failed, {len(skipped)} skipped, "
          f"{len(results) - len(failed) - len(skipped)} passed")
    # Non-zero when any step failed (skipped steps are not failures).
    return 1 if failed else 0


# Run only when executed as a script.
if __name__ == "__main__":
    # Replay the derivations.
    sys.exit(main(sys.argv))
