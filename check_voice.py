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

With --code it checks the text the code prints instead: every string literal in the notebook
sources and the standalone analysis scripts, docstrings excluded. A reader sees printed output
alongside the narration, so it needs the same care; comments and docstrings are for someone
reading the code and are left alone.

    python check_voice.py                      # the three notebook sources
    python check_voice.py README.md            # any .py source or .md file
    python check_voice.py --code               # strings printed by the notebooks and scripts
    python check_voice.py --summary            # counts only

Exit status is 1 when anything is flagged, so it can gate CI once the prose is clean.
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
from collections import Counter
from pathlib import Path

DEFAULT_TARGETS = ["analysis_publication.py", "analysis.py", "analysis_beginner.py"]
# Everything whose printed output appears in an executed notebook.
CODE_TARGETS = DEFAULT_TARGETS + [
    "abca4_core.py", "exploratory_ecd1.py", "sensitivity_esm_threshold.py",
    "sensitivity_envision_substitution.py", "sensitivity_small_sample.py",
    "sensitivity_permutation_strata.py",
]
# These two rules describe markdown layout, so they mean nothing inside a printed string.
MARKDOWN_ONLY = {"bold-lead-in", "heading-emoji"}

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


def string_lines(path: Path):
    """Yield (line number, text) for each line of every non-docstring string literal.

    A jupytext source parses as ordinary Python (its markdown cells are comments), so ast sees
    exactly the code cells. The pieces of an f-string are separate constants, so the
    placeholders drop out and only the literal text is checked.
    """
    tree = ast.parse(path.read_text())
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            first = node.body[0] if node.body else None
            if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)):
                docstrings.add(id(first.value))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
            # Line numbers inside a multi-line or implicitly joined string are approximate.
            for k, text in enumerate(node.value.split("\n")):
                yield node.lineno + k, text


def check(path: Path, code: bool = False) -> list[tuple[int, str, str]]:
    """Every (line, rule, snippet) hit in one file: its prose, or with code=True its strings."""
    hits = []
    for n, text in (string_lines(path) if code else prose_lines(path)):
        for name, pattern, _ in RULES:
            if code and name in MARKDOWN_ONLY:
                continue
            for m in pattern.finditer(text):
                start = max(0, m.start() - 40)
                hits.append((n, name, text[start:m.end() + 40].strip()))
    return hits


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--code", action="store_true",
                    help="check strings printed by the code instead of the markdown prose")
    ap.add_argument("--summary", action="store_true", help="print counts only")
    args = ap.parse_args()

    total = 0
    for p in map(Path, args.paths or (CODE_TARGETS if args.code else DEFAULT_TARGETS)):
        hits = check(p, code=args.code)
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
