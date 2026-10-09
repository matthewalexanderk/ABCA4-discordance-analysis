"""Brings the reviewable delivery up to date with the current deck and the explained notebook, and rebuilds the zip.

1. Checks that the deck is the one BUILD_MANIFEST.json records, and copies the installed copy (project root, not in git)
   into deliverables/ when it exists.
2. Writes deliverables/SPEAKER_NOTES.md from that deck's own notes, so the two cannot drift apart.
3. Checks that START_HERE.md, which is edited by hand, names this deck and states the notes' current length, and that
   the HTML reading view was exported from the shipped notebook. It changes neither.
4. Assembles the zip folder from an explicit inventory: seven named files, and the files git tracks in inputs/,
   results/ and report/, each unmodified. Nothing carries over from an earlier zip. Writes DELIVERY_MANIFEST.json over
   every file in the folder and zips it. The private review zip beside it (not in git) is left as it is.
Nothing here runs the notebook or reads the labels.
Run:  ~/.venvs/abca4/bin/python revision_notes/delivery/build_delivery.py
"""
import hashlib
import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

from pptx import Presentation

ROOT = Path(__file__).resolve().parents[2]  # the repository, wherever it is checked out
IMPL = ROOT / "revision_planning_2026-10-05/implementation_2026-10-07"
DELIV = IMPL / "deliverables"
DECK_NAME = "ABCA4_AMvsESM_Matthew_revised_hbfs.pptx"
NOTEBOOK = IMPL / "ABCA4_discordance_analysis_reviewable.ipynb"
HTML = DELIV / "ABCA4_discordance_analysis_reviewable.html"
ZIP = DELIV / "ABCA4_reviewable_delivery.zip"
STAGE = ROOT / "revision_notes/delivery/stage"
TOP = "ABCA4_reviewable_analysis"
BUILD = json.loads((ROOT / "revision_notes/hbfs_deck/BUILD_MANIFEST.json").read_text())


def sha(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True).stdout


# 1. the deck
if (ROOT / DECK_NAME).exists():
    assert sha(ROOT / DECK_NAME) == BUILD["output_sha256"], "the installed deck is not the one BUILD_MANIFEST.json records"
    shutil.copy2(ROOT / DECK_NAME, DELIV / DECK_NAME)
assert sha(DELIV / DECK_NAME) == BUILD["output_sha256"], "deliverables/ holds a deck BUILD_MANIFEST.json does not record"

# 2. speaker notes taken from the deck itself
prs = Presentation(str(DELIV / DECK_NAME))
parts = ["# ABCA4 presentation speaker notes", "",
         f"Copied from the notes in `{DECK_NAME}`. If the two differ, the deck is right.", ""]
for n, slide in enumerate(prs.slides, 1):
    text = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
    parts += [f"## Slide {n}", "", text if text else "No speaker notes on this slide.", ""]
(DELIV / "SPEAKER_NOTES.md").write_text("\n".join(parts))
words = sum(len(s.notes_slide.notes_text_frame.text.split()) for s in prs.slides if s.has_notes_slide)

# 3. the hand-edited START_HERE and the reading view must describe what ships
start = (DELIV / "START_HERE.md").read_text()
assert f"`{DECK_NAME}`" in start, "START_HERE.md does not name the current deck"
length = f"The notes contain {words:,} words, approximately {words / 130:.1f} minutes at 130 words/minute."
assert length in start, f"edit START_HERE.md to say: {length}"
stamp = re.search(r'<meta content="([0-9a-f]{64})" name="source-notebook-sha256"/>', HTML.read_text())
assert stamp and stamp[1] == sha(NOTEBOOK), "rebuild the HTML with revision_notes/notebook_pilot/make_reading_view.py"

# 4. the zip folder, from the inventory only
inventory = {
    "ABCA4_discordance_analysis_reviewable.ipynb": NOTEBOOK,
    "ABCA4_discordance_analysis_reviewable.html": HTML,
    DECK_NAME: DELIV / DECK_NAME,
    "SPEAKER_NOTES.md": DELIV / "SPEAKER_NOTES.md",
    "START_HERE.md": DELIV / "START_HERE.md",
    "ENVIRONMENT.json": DELIV / "ENVIRONMENT.json",
    "requirements-reviewable.txt": DELIV / "requirements-reviewable.txt",
}
dirs = [str(IMPL / sub) for sub in ("inputs", "results", "report")]
# the data, fits and reports are the committed ones, byte for byte: tracked, and with no uncommitted change
assert not git("status", "--porcelain", "--untracked-files=no", "--", *dirs).strip(), "inputs, results or report have uncommitted changes"
for p in git("ls-files", "--", *dirs).split("\n"):
    if p:
        inventory[str((ROOT / p).relative_to(IMPL))] = ROOT / p

if STAGE.exists():
    shutil.rmtree(STAGE)
top = STAGE / TOP
for rel, src in inventory.items():
    (top / rel).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, top / rel)
manifest = {rel: sha(top / rel) for rel in sorted(inventory)}
text = json.dumps(manifest, indent=1) + "\n"
(top / "DELIVERY_MANIFEST.json").write_text(text)
(DELIV / "DELIVERY_MANIFEST.json").write_text(text)

tmp = ZIP.with_suffix(".zip.new")
with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(top.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(STAGE))
tmp.replace(ZIP)
print(f"deck {BUILD['output_sha256'][:8]}; notes {words} words; manifest {len(manifest)} files; zip {ZIP.stat().st_size:,} bytes")
