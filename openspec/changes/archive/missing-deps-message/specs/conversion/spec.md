# Delta — conversion

## ADDED Requirements

### Requirement: A command line names a missing package in one line instead of a traceback

**Given** a Python ≥ 3.10 in which `pymupdf`, `pdfplumber`, `PIL` (Pillow) or `numpy` cannot be
imported, **when** any of the 22 CLIs that carry the Python-version guard is run (any
arguments, including `--help`), **then** stderr is exactly one line
`textbook-to-note: missing package(s): <pip names, comma-separated> - run: pip install -r requirements.txt (inside the tool's venv; AGENTS.md Step 2)`,
stdout is empty, the exit code is 2, and no traceback is printed.

**Given** all four are importable, **then** the check prints nothing and the CLI's output is
byte-identical to 1.0.0.

**Given** `scan_fix_negatives.py --verify-dark` runs without `requests`, **then** it prints one
line `textbook-to-note: --verify-dark needs the optional package requests - run: pip install requests`
and exits 2 instead of a traceback.

- MUST NOT install, download or import any package to perform the check.
- MUST name pip package names (`Pillow`, not `PIL`).
- The line is ASCII: it is printed before the CLI sets `errors="replace"`, so it must encode on any console (cp950, cp1252).
