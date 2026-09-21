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

PDF goes via HTML and a headless Chrome rather than LaTeX. The teaching editions are full of
emoji and box-drawing characters used as diagrams; pdflatex cannot set them at all and xelatex
needs font wrangling for colour emoji. A browser already has the system fonts and renders them
without argument, and CSS gives better control over page breaks than a LaTeX template would.

Usage:
    python export_for_llms.py                # all notebooks, all formats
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

    A model cannot read a PNG and a dangling link is worse than nothing, so where a
    description exists it is substituted and where none does a visible note is left.

    Matching is the awkward part. nbconvert names extracted images after the notebook and the
    cell index — `ABCA4_standard_117_0.png` — not after the file the code wrote, so the link
    target cannot be looked up directly. But each plotting cell prints `wrote <path>.png`
    immediately after the figure, so the real name is in the document a few lines below the
    link. We read it from there, and fall back to the generic note when it is absent.

    Returns (described, generic).
    """
    text = md_path.read_text()
    described = generic = 0
    # `wrote .../forest_primary_gnomad.png`, absolute or relative, shortly after the link.
    trailing = re.compile(r"wrote\s+\S*?([\w.-]+\.png)")

    def repl(match: re.Match) -> str:
        nonlocal described, generic
        after = text[match.end():match.end() + 400]
        found = trailing.search(after)
        target = found.group(1) if found else Path(match.group(1)).name
        if target in descriptions:
            described += 1
            return _describe(target, descriptions[target])
        generic += 1
        return ("*[Figure omitted from this export — an image cannot travel with a markdown "
                "upload. See the repository.]*")

    text = re.sub(r"!\[[^\]]*\]\(([^)]+)\)", repl, text)
    md_path.write_text(text)
    return described, generic




# A "---" line is a horizontal rule in these documents, but pandoc's yaml_metadata_block
# extension reads one ANYWHERE in a file as the start of YAML metadata, then fails on the first
# prose colon it meets. The teaching editions use --- as a section divider; the publication
# edition happens not to, which is why only two of the exports failed.
MD_FLAVOUR = "markdown+pipe_tables+backtick_code_blocks-yaml_metadata_block"

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# Print styling. Sized for reading rather than for a journal: generous margins, a serif body
# for prose and a mono face for the code blocks, and page-break rules that stop a heading
# stranding at the foot of a page or a code block splitting across one.
PRINT_CSS = """
@page { size: A4; margin: 18mm 16mm; }
body { font-family: -apple-system, "Helvetica Neue", sans-serif; font-size: 10.5pt;
       line-height: 1.45; color: #1a1a1a; max-width: none; }
h1 { font-size: 20pt; border-bottom: 2px solid #333; padding-bottom: 4pt; }
h2 { font-size: 15pt; margin-top: 18pt; border-bottom: 1px solid #bbb; padding-bottom: 2pt; }
h3 { font-size: 12.5pt; margin-top: 14pt; }
h1, h2, h3, h4 { break-after: avoid; page-break-after: avoid; }
pre { background: #f6f6f6; border: 1px solid #e0e0e0; border-radius: 3px;
      padding: 7pt 9pt; font-size: 8.5pt; line-height: 1.35; white-space: pre-wrap;
      word-wrap: break-word; break-inside: avoid; page-break-inside: avoid; }
code { font-family: "SF Mono", Menlo, monospace; font-size: 0.9em; }
pre code { font-size: inherit; }
table { border-collapse: collapse; font-size: 9pt; margin: 8pt 0;
        break-inside: avoid; page-break-inside: avoid; }
th, td { border: 1px solid #ccc; padding: 3pt 6pt; text-align: left; }
th { background: #f0f0f0; }
blockquote { border-left: 3px solid #bbb; margin-left: 0; padding-left: 10pt; color: #444;
             break-inside: avoid; }
img { max-width: 100%; }
"""


def md_to_pdf(md: Path, css_file: Path) -> Path | None:
    """markdown -> standalone HTML (pandoc) -> PDF (headless Chrome)."""
    html, pdf = md.with_suffix(".html"), md.with_suffix(".pdf")
    if not run(["pandoc", str(md), "-o", str(html), "--standalone",
                "--from", MD_FLAVOUR,
                "--css", css_file.name, "--embed-resources",
                "--toc", "--toc-depth=3",
                f"--metadata=title:{md.stem.replace('_', ' ')}"]):
        return None
    ok = run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
              "--virtual-time-budget=20000",
              f"--print-to-pdf={pdf}", html.resolve().as_uri()])
    html.unlink(missing_ok=True)
    return pdf if ok and pdf.exists() else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--md-only", action="store_true", help="skip the docx and pdf conversions")
    ap.add_argument("--no-pdf", action="store_true", help="skip the pdf conversion only")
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
                      "--from", MD_FLAVOUR,
                      "--standalone", "--toc", "--toc-depth=3",
                      f"--metadata=title:{md.stem.replace('_', ' ')}"])
            if ok:
                print(f"  {docx.name:<32} {docx.stat().st_size / 1024:>7.0f} KB")
                made_docx.append(docx)

    made_pdf = []
    if not args.md_only and not args.no_pdf:
        if not Path(CHROME).exists():
            print(f"\nChrome not found at {CHROME} — skipping PDF.")
        else:
            print("\nMarkdown -> pdf (via HTML and headless Chrome)\n")
            css_file = OUT / "print.css"
            css_file.write_text(PRINT_CSS)
            for md in made_md:
                pdf = md_to_pdf(md, css_file)
                if pdf:
                    print(f"  {pdf.name:<32} {pdf.stat().st_size / 1024:>7.0f} KB")
                    made_pdf.append(pdf)
            css_file.unlink(missing_ok=True)

    print(f"\nDone. {len(made_md)} markdown, {len(made_docx)} docx, "
          f"{len(made_pdf)} pdf, in {OUT}/")
    print("""
  NotebookLM : upload the .md files as separate sources, so citations identify
               which document a claim came from.
  LeapSpace  : upload the .docx or .pdf files.
""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
