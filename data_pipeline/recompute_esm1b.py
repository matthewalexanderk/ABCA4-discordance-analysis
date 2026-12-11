"""Recompute ESM1b scores for ABCA4 with the authors' own method.

An independent check of the ESM1b export taken from the Hugging Face
space. It needs the separate environment that holds ``torch`` and
``fair-esm`` (the ESM1b environment); run it with
``<esm-env>/bin/python -I data_pipeline/recompute_esm1b.py``.

Steps:

1. Download the ESM1b weights and the contact-regression file the
   loader expects from the URLs used by Brandes et al. 2023 and the
   ``esm`` package, and the authors' scoring code
   (``esm_variants_utils.py`` from the ``ntranoslab/esm-variants``
   repository, MIT licence) at a fixed commit. Files already present
   are reused. Every file is hashed and recorded in
   ``data/manifest.csv``.
2. Load the model on the CPU and score the UniProt P78363 sequence with
   the authors' ``get_wt_LLR`` (wild-type marginals; windows of 1,022
   residues with a weighted average for longer proteins).
3. Write every variant's log-likelihood ratio at full precision to
   ``data/derived/esm1b_recomputed_P78363.csv`` (columns variant, score,
   pos).

The raw files are large (the weights are about 7.8 GB) and are not
committed.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# csv writes the table; hashlib is kept for digest checks.
import csv
import hashlib  # noqa: F401

# importlib loads the authors' module from a file.
import importlib.util

# sys, time and urllib: exit status, timing and downloads.
import sys
import time
import urllib.request

# Path handles file locations independently of the operating system.
from pathlib import Path

# Make the sibling modules importable when run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Checkpoint reader and manifest helpers (imported after the path edit).
from legacy_checkpoint import load_entry  # noqa: E402
from manifest_utils import append_rows, file_digests, utc_now  # noqa: E402

# Model name and the download addresses.
MODEL_NAME = "esm1b_t33_650M_UR50S"
WEIGHTS_URL = f"https://dl.fbaipublicfiles.com/fair-esm/models/{MODEL_NAME}.pt"
REGRESSION_URL = ("https://dl.fbaipublicfiles.com/fair-esm/regression/"
                  f"{MODEL_NAME}-contact-regression.pt")
# The authors' scoring code, pinned to one commit.
CODE_COMMIT = "0c33758a5073e5d6e673d9a16a40e5b0af46851d"
CODE_URL = ("https://raw.githubusercontent.com/ntranoslab/esm-variants/"
            f"{CODE_COMMIT}/esm_variants_utils.py")

# Where the raw files go, the input sequence and the output table.
WEIGHTS_DIR = Path("data/raw/esm1b_weights")
CODE_DIR = Path("data/raw/esm_variants_code")
FASTA = Path("data/derived/uniprot_P78363.fasta")
OUT = Path("data/derived/esm1b_recomputed_P78363.csv")
# Read size and progress-report interval, in bytes.
CHUNK = 1024 * 1024
PROGRESS_STEP = 500 * CHUNK


def fetch(url: str, dest: Path) -> None:
    """Download ``url`` to ``dest`` via a .part file; skip if there."""
    # Reuse a file that is already there.
    if dest.exists():
        print(f"reusing {dest}")
        return
    # Download into a partial file, renamed when complete.
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    total, next_mark = 0, PROGRESS_STEP
    print(f"downloading {url}", flush=True)
    with urllib.request.urlopen(url, timeout=60) as response, \
            part.open("wb") as out:
        while True:
            # Read the next block; an empty block ends the stream.
            block = response.read(CHUNK)
            if not block:
                break
            out.write(block)
            total += len(block)
            # Report progress every PROGRESS_STEP bytes.
            if total >= next_mark:
                print(f"  {total / 1e9:.2f} GB", flush=True)
                next_mark += PROGRESS_STEP
    part.rename(dest)


def read_sequence(path: Path) -> str:
    """Return the sequence of a single-record FASTA file."""
    # Join every line that is not the header.
    lines = path.read_text(encoding="utf-8").splitlines()
    return "".join(line.strip() for line in lines if not line.startswith(">"))


def load_authors_code(path: Path):
    """Import the authors' scoring module from ``path``."""
    # Build and execute a module from the file path.
    spec = importlib.util.spec_from_file_location("esm_variants_utils", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    """Download the files, score the sequence and record the outputs."""
    # Paths of the three raw files.
    weights = WEIGHTS_DIR / f"{MODEL_NAME}.pt"
    regression = WEIGHTS_DIR / f"{MODEL_NAME}-contact-regression.pt"
    code = CODE_DIR / "esm_variants_utils.py"
    accessed = utc_now()
    for url, dest in ((WEIGHTS_URL, weights), (REGRESSION_URL, regression),
                      (CODE_URL, code)):
        fetch(url, dest)

    # The sequence to score.
    sequence = read_sequence(FASTA)
    print(f"sequence length {len(sequence)}", flush=True)

    # Imported late: the environment is separate. The order keeps the
    # original sequence of imports.
    import pandas as pd  # noqa: I001
    import torch
    import esm

    # Time the model loading.
    started = time.time()
    # The checkpoint is in torch's legacy format (no memory mapping) and
    # holds optimiser state; read only the model weights (see
    # legacy_checkpoint.py).
    state, others = load_entry(weights, "model")
    model_data = {"args": others["args"], "model": state}
    regression_data = torch.load(regression, map_location="cpu",
                                 weights_only=False)
    # Build the model in evaluation mode.
    model, alphabet = esm.pretrained.load_model_and_alphabet_core(
        MODEL_NAME, model_data, regression_data)
    model.eval()
    del model_data, state, others
    print(f"model loaded in {time.time() - started:.0f} s", flush=True)

    # Score the sequence with the authors' wild-type-marginal method.
    utils = load_authors_code(code)
    frame = pd.DataFrame([("P78363", "ABCA4", sequence, len(sequence))],
                         columns=["id", "gene", "seq", "length"])
    started = time.time()
    with torch.inference_mode():
        _, llrs = utils.get_wt_LLR(frame, model, alphabet,
                                   alphabet.get_batch_converter(),
                                   device="cpu")
    print(f"scored in {time.time() - started:.0f} s", flush=True)

    # Write every variant's score at full precision.
    melted = utils.meltLLR(llrs[0])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["variant", "score", "pos"])
        for variant, row in melted.iterrows():
            writer.writerow([variant, repr(float(row["score"])),
                             int(row["pos"])])
    print(f"wrote {len(melted)} rows to {OUT}")

    # Record the three raw files and the output in the manifest.
    rows = []
    for path, url, source, licence, note in (
        (weights, WEIGHTS_URL, "ESM1b weights (fair-esm hub)",
         "MIT (esm repository; weights licence not separately checked)",
         "model used by Brandes et al. 2023"),
        (regression, REGRESSION_URL, "ESM1b contact-regression file",
         "MIT (esm repository)",
         "required by the loader; not used for scores"),
        (code, CODE_URL, "ntranoslab/esm-variants scoring code",
         "MIT", f"commit {CODE_COMMIT}"),
    ):
        size, md5, sha = file_digests(path)
        rows.append({"file": str(path), "source": source, "url": url,
                     "accessed_utc": accessed, "bytes": size, "md5": md5,
                     "sha256": sha, "licence": licence,
                     "version": MODEL_NAME,
                     "script": "data_pipeline/recompute_esm1b.py",
                     "note": note})
    size, md5, sha = file_digests(OUT)
    rows.append({"file": str(OUT),
                 "source": "ESM1b recomputed with the authors' code (CPU)",
                 "accessed_utc": accessed, "bytes": size, "md5": md5,
                 "sha256": sha, "licence": "cc-by-nc-4.0 intended as for the "
                 "catalogue; confirm before archiving",
                 "version": f"torch {torch.__version__}, fair-esm "
                            f"{getattr(esm, '__version__', 'unknown')}",
                 "script": "data_pipeline/recompute_esm1b.py",
                 "note": f"{len(melted)} rows, full precision"})
    append_rows(rows)
    return 0


# Run only when executed as a script.
if __name__ == "__main__":
    # Pass the exit status to the shell.
    sys.exit(main())
