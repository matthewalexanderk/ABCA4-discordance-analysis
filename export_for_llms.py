#!/usr/bin/env python3
"""Export the notebooks in formats that language models read well.

Two targets, one pipeline:

    .ipynb  --nbconvert-->  .md  --pandoc-->  .docx
                             |                  |
                        NotebookLM          LeapSpace

Why via markdown rather than `nbconvert --to pdf`:

  * PDF is a layout format. Extraction scrambles reading order, fragments tables and
    inserts page furniture, all of which a model then has to undo.
  * The LaTeX route chokes on this project's emoji and box-drawing characters, which
    appear throughout the teaching editions' diagrams.
  * Markdown keeps heading hierarchy (clean chunk boundaries for retrieval), fenced code
    blocks, and pipe tables. Pandoc turns those into real Word headings and tables, which
    extract cleanly in turn.

Usage:
    python export_for_llms.py                # all notebooks, both formats
    python export_for_llms.py --md-only      # skip the docx step
    python export_for_llms.py --keep-image-links  # leave image links as-is
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

OUT = Path("exports")
NOTEBOOKS = [
    ("ABCA4_discordance_analysis_PUBLICATION.ipynb", "publication"),
    ("ABCA4_discordance_analysis.ipynb", "standard"),
    ("ABCA4_discordance_analysis_BEGINNER.ipynb", "beginner"),
]
# Already-markdown documents worth handing to the same tools.
PROSE = ["README.md", "analysis_plan.md", "literature/research_notes.md"]


def run(cmd: list[str]) -> bool:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"    FAILED: {' '.join(cmd[:4])}...")
        print(f"      {proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else 'no message'}")
        return False
    return True


DESCRIPTIONS = Path("figures/figure_descriptions.json")


def _describe(name: str, spec: dict) -> str:
    """Render one figure description as markdown."""
    lines = [f"> **Figure — {spec['title']}**", ">",
             "> " + spec["description"].replace("\n", " "), ">"]
    values = spec.get("values")
    if isinstance(values, dict):
        for panel, rows in values.items():
            lines += [f"> *{panel}*", ">", "> ```"]
            lines += [f"> {r}" for r in rows]
            lines += ["> ```", ">"]
    elif isinstance(values, list):
        lines += ["> ```"] + [f"> {r}" for r in values] + ["> ```", ">"]
    if spec.get("reading"):
        lines.append("> " + spec["reading"].replace("\n", " "))
    lines.append(f">\n> *(Rendered figure: `figures/{name}`. This description is substituted "
                 f"because an image cannot travel with a markdown or text upload.)*")
    return "\n".join(lines)


def substitute_figures(md_path: Path, descriptions: dict) -> tuple[int, int]:
    """Replace image links with text descriptions carrying the actual numbers.

    A model cannot read a PNG, and a dangling link is worse than nothing. Where a description
    exists it is substituted; where none does, a plain note is left so the omission is visible
    rather than silent. Returns (described, generic).
    """
    text = md_path.read_text()
    described = generic = 0

    def repl(match: re.Match) -> str:
        nonlocal described, generic
        target = Path(match.group(1)).name
        if target in descriptions:
            described += 1
            return _describe(target, descriptions[target])
        generic += 1
        return ("*[Figure omitted from this export — an image cannot travel with a markdown "
                "upload. See the repository.]*")

    text = re.sub(r"!\[[^\]]*\]\(([^)]+)\)", repl, text)
    md_path.write_text(text)
    return described, generic


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--md-only", action="store_true", help="skip the docx conversion")
    ap.add_argument("--keep-image-links", action="store_true",
                    help="leave image links intact instead of substituting descriptions")
    args = ap.parse_args()

    have_pandoc = shutil.which("pandoc") is not None
    if not args.md_only and not have_pandoc:
        print("pandoc not found — producing markdown only.")
        args.md_only = True

    descriptions = {}
    if DESCRIPTIONS.exists():
        import json
        descriptions = {k: v for k, v in json.loads(DESCRIPTIONS.read_text()).items()
                        if not k.startswith("_")}
        print(f"Loaded {len(descriptions)} figure description(s) from {DESCRIPTIONS}\n")

    OUT.mkdir(exist_ok=True)
    made_md, made_docx = [], []

    print("Notebooks -> markdown (for NotebookLM)\n")
    for nb, label in NOTEBOOKS:
        if not Path(nb).exists():
            print(f"  skipped  {nb} (not found)")
            continue
        stem = f"ABCA4_{label}"
        if not run(["jupyter", "nbconvert", "--to", "markdown",
                    "--output", stem, "--output-dir", str(OUT), nb]):
            continue
        md = OUT / f"{stem}.md"
        note = ""
        if not args.keep_image_links:
            d, g = substitute_figures(md, descriptions)
            bits = ([f"{d} figure(s) described"] if d else []) + ([f"{g} noted"] if g else [])
            note = ", " + " + ".join(bits) if bits else ""
        size = md.stat().st_size / 1024
        print(f"  {md.name:<32} {size:>7.0f} KB{note}")
        made_md.append(md)

    print("\nProse documents (already markdown, copied for convenience)\n")
    for src in PROSE:
        p = Path(src)
        if not p.exists():
            continue
        dest = OUT / p.name
        shutil.copy2(p, dest)
        print(f"  {dest.name:<32} {dest.stat().st_size / 1024:>7.0f} KB")
        made_md.append(dest)

    if not args.md_only:
        print("\nMarkdown -> docx (for LeapSpace)\n")
        for md in made_md:
            docx = md.with_suffix(".docx")
            ok = run(["pandoc", str(md), "-o", str(docx),
                      "--from", "markdown+pipe_tables+backtick_code_blocks",
                      "--standalone", "--toc", "--toc-depth=3",
                      f"--metadata=title:{md.stem.replace('_', ' ')}"])
            if ok:
                print(f"  {docx.name:<32} {docx.stat().st_size / 1024:>7.0f} KB")
                made_docx.append(docx)

    print(f"\nDone. {len(made_md)} markdown, {len(made_docx)} docx, in {OUT}/")
    print("""
  NotebookLM : upload the .md files as separate sources, so citations identify
               which document a claim came from.
  LeapSpace  : upload the .docx files.
""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
