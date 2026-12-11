"""Check that every statement in the given Python files is commented.

A statement counts as commented when one of the following holds:
  * a comment is on one of its own lines (an inline comment);
  * a comment line sits in the same block of consecutive non-blank lines
    above it, so one comment can introduce a short group of statements;
  * it is a docstring, or a function or class whose first statement is a
    docstring (the docstring is the comment). Blank lines end a group.
    Ruff cannot enforce this rule, so this script does.

Usage: python3 -I scripts/check_comments.py FILE [FILE ...]
Exit status 0 when every statement is commented, otherwise 1.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# ast parses the files into statements.
import ast

# io turns the source text into a stream for the tokenizer.
import io

# sys gives the command line and the exit status.
import sys

# tokenize finds the comments, which ast discards.
import tokenize

# Path handles file locations independently of the operating system.
from pathlib import Path


def comment_lines(source: str) -> set[int]:
    """Return the numbers of all lines that contain a comment."""
    # Lines holding a comment token.
    found = set()
    # Tokenize the source text.
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        # Record the line of every comment token.
        if tok.type == tokenize.COMMENT:
            found.add(tok.start[0])
    # Return the set of line numbers.
    return found


def is_docstring(node: ast.stmt) -> bool:
    """Return True if ``node`` is a bare string expression."""
    # A docstring is an expression statement holding a string constant.
    return (isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str))


def has_docstring(node: ast.AST) -> bool:
    """Return True if a function or class starts with a docstring."""
    # Only definitions carry docstrings.
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                             ast.ClassDef)):
        return False
    # The first statement of the body is the candidate.
    return bool(node.body) and is_docstring(node.body[0])


def check(path: Path) -> list[int]:
    """Return the line numbers of uncommented statements in ``path``."""
    # Read the file.
    source = path.read_text()
    lines = source.splitlines()
    # Lines with comments.
    comments = comment_lines(source)
    bad = []
    # Visit every statement in the tree.
    for node in ast.walk(ast.parse(source)):
        # Skip things that are not statements.
        if not isinstance(node, ast.stmt):
            continue
        # Docstrings and definitions documented by one need no comment.
        if is_docstring(node) or has_docstring(node):
            continue
        start, end = node.lineno, node.end_lineno
        # An inline comment on one of the statement's own lines counts.
        if any(n in comments for n in range(start, end + 1)):
            continue
        # Walk up through the block of non-blank lines above the
        # statement.
        n = start - 1
        covered = False
        while n >= 1 and lines[n - 1].strip():
            # A comment anywhere in that block covers the statement.
            if n in comments:
                covered = True
                break
            n -= 1
        # Record the statement if nothing covers it.
        if not covered:
            bad.append(start)
    # Report in source order, without duplicates.
    return sorted(set(bad))


def main(argv: list[str]) -> int:
    """Check each file and return the exit status."""
    # Number of uncommented statements over all files.
    total = 0
    for name in argv[1:]:
        # Check one file.
        bad = check(Path(name))
        # Report each uncommented statement.
        for line in bad:
            print(f"{name}:{line}: statement without a comment")
        total += len(bad)
    # One-line summary.
    print(f"{total} uncommented statements in {len(argv) - 1} files")
    # Non-zero exit status if anything is uncommented.
    return 1 if total else 0


# Run only when executed as a script.
if __name__ == "__main__":
    # Check the files and pass the status to the shell.
    sys.exit(main(sys.argv))
