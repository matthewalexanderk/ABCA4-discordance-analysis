#!/usr/bin/env python3
"""Flag prose that reads as machine-written in the notebook narration.

The notebooks are presented and examined as the author's own work, so their prose should sound
like a person explaining their analysis. Certain patterns give machine-written text away: long
dash chains, "X, not Y" reversals, bold lead-ins, stock phrases. None of them is wrong on its
own, but a page full of them reads as generated. This script finds them so they can be
rewritten by hand; it does not rewrite anything itself.

It reads the jupytext sources (the .py files are the source of truth), checks only markdown
cells, and skips fenced code blocks and inline code, where dashes and symbols are content
rather than style. Markdown files passed on the command line are checked whole.

    python check_voice.py                      # the three notebook sources
    python check_voice.py README.md            # any .py source or .md file
    python check_voice.py --summary            # counts only

Exit status is 1 when anything is flagged, so it can gate CI once the prose is clean.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

DEFAULT_TARGETS = ["analysis_publication.py", "analysis.py", "analysis_beginner.py"]

# Each rule: a name, a pattern, and why it reads as machine-written. The patterns are
# deliberately narrow, because a checker that flags ordinary sentences gets ignored.
RULES: list[tuple[str, re.Pattern, str]] = [
    ("dash", re.compile(r"—"),
     "long dashes used to bolt clauses together; split into sentences or use commas"),
    # Only the parallel form ("not a bug, but a feature"; "not just X"). A verb after "not"
    # ("does not use the labels, but...") is an ordinary contrast and is left alone.
    ("not-x-but-y", re.compile(r"\bnot (?:just |only |merely |simply )?(?:a|an|the|about|because)\b"
                               r"[^.;:!?]{0,50}, but\b|\bnot (?:just|merely|simply)\b", re.I),
     "the 'not X, but Y' reversal; say the positive thing directly"),
    # "**Figure 1.**" and "**Table 2.**" captions are standard academic style, not lead-ins.
    ("bold-lead-in", re.compile(r"^(?:>\s*)*(?:[-*]\s+|\d+\.\s+)?\*\*(?!(?:Figure|Table) \d)"
                                r"[^*]{2,70}[.:!?]\*\*"),
     "a bold phrase opening a paragraph as a mini-heading"),
    ("colon-lead-in", re.compile(
        r"\b(?:the (?:takeaway|point|lesson|short answer|bottom line|honest summary|good news|bad news)"
        r"|in (?:one sentence|short|other words|plain terms)|put simply|stated plainly|here's the thing)\b",
        re.I),
     "a stock phrase that announces a point instead of making it"),
    ("setup-question", re.compile(r"\?\s+(?:Because|Yes|No|Simple|Not quite|Short answer)\b"),
     "a question asked only so the next sentence can answer it"),
    ("stock-word", re.compile(
        r"\b(?:crucially|notably|importantly|interestingly|honest(?:ly)?|genuinely|arguably"
        r"|delve|tapestry|landscape|seamless(?:ly)?|leverag(?:e|es|ing)|underscores?|pivotal"
        r"|worth (?:noting|noticing|stressing|admitting)|it is worth|let's)\b", re.I),
     "a word far more common in generated text than in how people write"),
    ("heading-emoji", re.compile(r"^#+\s.*[\U0001F300-\U0001FAFF☀-➿]"),
     "decorative emoji in a heading"),
]

INLINE_CODE = re.compile(r"`[^`]*`")
# A dash alone in a table cell means "none" or "not applicable"; that is notation, not style.
EMPTY_CELL = re.compile(r"\|\s*—\s*(?=\|)")


def prose_lines(path: Path):
    """Yield (line number, text) for every line of prose in a notebook source or markdown file."""
    lines = path.read_text().splitlines()
    is_md_file = path.suffix == ".md"
    in_markdown_cell = is_md_file
    in_fence = False
    for n, raw in enumerate(lines, 1):
        if not is_md_file and raw.startswith("# %%"):
            in_markdown_cell = "[markdown]" in raw
            in_fence = False
            continue
        if not in_markdown_cell:
            continue
        # In a jupytext percent file every markdown line is a comment; strip the "# " prefix.
        text = raw if is_md_file else re.sub(r"^# ?", "", raw)
        if text.lstrip(" >").startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        yield n, EMPTY_CELL.sub("|", INLINE_CODE.sub("", text))


def check(path: Path) -> list[tuple[int, str, str]]:
    """Every (line, rule, snippet) hit in one file."""
    hits = []
    for n, text in prose_lines(path):
        for name, pattern, _ in RULES:
            for m in pattern.finditer(text):
                start = max(0, m.start() - 40)
                hits.append((n, name, text[start:m.end() + 40].strip()))
    return hits


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", default=DEFAULT_TARGETS)
    ap.add_argument("--summary", action="store_true", help="print counts only")
    args = ap.parse_args()

    total = 0
    for p in map(Path, args.paths):
        hits = check(p)
        total += len(hits)
        counts = Counter(rule for _, rule, _ in hits)
        print(f"{p}: {len(hits)} flagged" +
              (f"  ({', '.join(f'{r} {c}' for r, c in counts.most_common())})" if hits else ""))
        if not args.summary:
            for n, rule, snippet in hits:
                print(f"  {p}:{n}  [{rule}]  {snippet}")
    if total:
        print("\nRules:")
        for name, _, why in RULES:
            print(f"  {name:<15} {why}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
