"""Builds the HTML reading view of the shipped notebook, without executing it.

It exports the notebook itself (`jupyter nbconvert --to html`), so the HTML cannot come from any other file, then
applies the same post-processing as the earlier reading view (explanation_revision/build_reading_view.py): long
implementation cells fold behind "Show executable implementation", tables over 30 rows fold away, and line spacing
opens up. The SHA-256 of the notebook it was exported from goes into a <meta> tag, which build_delivery.py checks.
Before writing anything it checks that the working copy here and the shipped notebook are the same file, and that
the 31 code cells and their outputs match the committed notebook.
Run:  ~/.venvs/abca4/bin/python revision_notes/notebook_pilot/make_reading_view.py
"""
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]  # the repository, wherever it is checked out
IMPL = ROOT / "revision_planning_2026-10-05/implementation_2026-10-07"
NOTEBOOK = IMPL / "ABCA4_discordance_analysis_reviewable.ipynb"
OUT = IMPL / "deliverables/ABCA4_discordance_analysis_reviewable.html"
# The reference is the notebook as committed at the code-freezing commit, read from git, never the working copy
# (once the new notebook is in place, the working copy is the file being checked).
COMMITTED = "738a5ae:revision_planning_2026-10-05/implementation_2026-10-07/ABCA4_discordance_analysis_reviewable.ipynb"
PILOT = ROOT / "revision_notes/notebook_pilot/ABCA4_discordance_analysis_reviewable.ipynb"
# nbconvert is not in the analysis venv, so use the jupyter on PATH (here, Homebrew's)
JUPYTER = shutil.which("jupyter") or "/opt/homebrew/bin/jupyter"


def code(nb):
    # source, outputs and tags are what the notebook's own provenance checks read; execution timings may differ
    return [(c["source"], c.get("outputs"), c.get("metadata", {}).get("tags")) for c in nb["cells"] if c["cell_type"] == "code"]


# the working copy of the text exists only on the author's machine; where it exists, it must already be in place
assert not PILOT.exists() or PILOT.read_bytes() == NOTEBOOK.read_bytes(), "the working copy differs from the shipped notebook: copy it into place first"
ref = json.loads(subprocess.run(["git", "-C", str(ROOT), "show", COMMITTED], check=True, capture_output=True, text=True).stdout)
new = json.loads(NOTEBOOK.read_text())
assert code(ref) == code(new) and len(code(new)) == 31, "code cells or outputs differ from the committed notebook"

with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([JUPYTER, "nbconvert", "--to", "html", "--output-dir", tmp, str(NOTEBOOK)], check=True, capture_output=True)
    soup = BeautifulSoup((Path(tmp) / NOTEBOOK.with_suffix(".html").name).read_text(), "html.parser")
cells = soup.select("div.jp-CodeCell")
assert len(cells) == 31, len(cells)


def fold(element, cls, label):
    details = soup.new_tag("details", attrs={"class": cls})
    summary = soup.new_tag("summary")
    summary.string = label
    element.wrap(details)
    details.insert(0, summary)


collapsed = 0
for c, element in zip([c for c in new["cells"] if c["cell_type"] == "code"], cells):
    area = element.select_one(".jp-Cell-inputWrapper")
    if c.get("metadata", {}).get("explanation_role") == "expandable-implementation" and area:
        fold(area, "implementation-details", "Show executable implementation")
        collapsed += 1
for table in soup.select("table.dataframe"):
    rows = table.select("tbody tr")
    if len(rows) > 30:
        fold(table, "inventory-details", f"Show complete feature inventory ({len(rows)} rows)")
style = soup.new_tag("style")
style.string = """
.implementation-details,.inventory-details {margin:12px 0;border:1px solid #ddd;border-radius:4px;padding:10px;background:#fafafa;}
.implementation-details summary,.inventory-details summary {cursor:pointer;font-weight:600;color:#444;}
.implementation-details[open] summary,.inventory-details[open] summary {margin-bottom:12px;}
.jp-MarkdownCell p,.jp-MarkdownCell li {line-height:1.65;}
"""
soup.head.append(style)
soup.head.append(soup.new_tag("meta", attrs={"name": "source-notebook-sha256",
                                             "content": hashlib.sha256(NOTEBOOK.read_bytes()).hexdigest()}))
OUT.write_text(str(soup))
print(f"collapsed implementation blocks: {collapsed}; wrote {OUT}")
