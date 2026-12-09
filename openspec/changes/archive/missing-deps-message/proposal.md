# missing-deps-message

Tier 1. Maintainer go-ahead 2026-12-09 (Paul: 「go」 on the proposal in chat: a readable line instead of
a traceback, no automatic install).

## Why

Run any CLI without `pip install -r requirements.txt` (or outside the venv) and Python prints a
traceback ending in `ModuleNotFoundError: No module named 'pymupdf'` (measured on 1.0.0 with
`python -S converter/convert.py --help`). An engineer reads that; a student in a course does
not, and an AI agent has to guess the fix. The four core packages are already declared in
`requirements.txt` and `pyproject.toml`; what is missing is the program saying so.

## What changes

Each of the 22 documented CLIs checks, right after the Python-version guard and before any
third-party import, that the core packages are importable (`importlib.util.find_spec`, nothing
is imported or installed). If any is missing it prints one line naming the pip package(s) and
the command, and exits 2. `scan_fix_negatives.py --verify-dark` does the same for its optional
`requests`.

## Not doing

- No automatic `pip install`: it would install into the system Python when no venv is active
  (refused under PEP 668 on Homebrew / Debian), and optional engines are multi-GB.
- No change to the optional engines' messages: pandoc ("not found on PATH"), Docling
  (`DOCLING_VENV_PY not set or missing`), Surya (`[FAIL]` naming the setting) and lancedb
  (`[skip] lancedb not importable`) already say what is missing.
- No version check of the installed packages (a too-old PyMuPDF without the `pymupdf` name is
  reported as missing, which is the right fix anyway).

## Risk

Output with all packages installed is unchanged (the check prints nothing). A wrong module name
in the check would block every run — covered by the test running each CLI with the packages
present (the existing CI suite) and absent.

## Affected specs

- `openspec/specs/conversion/spec.md` — added
