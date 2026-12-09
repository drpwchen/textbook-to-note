# Tasks — missing-deps-message

- [x] Core-package check after the version guard in the 22 CLIs
- [x] `requests` message in `scan_fix_negatives.py --verify-dark`
- [x] Test: each CLI under `python -S` (no site-packages) → one line, exit 2, empty stdout;
      `find_spec` names checked against the requirements; mutation (wrong name) goes red
- [x] CI green; CHANGELOG; version 1.0.1; archive

Mutation runs: a misspelt module name in `convert.py` (whole suite exits 2) and in
`citations/textbook_ref_lint.py` ("packages present" check goes red) — both caught.
