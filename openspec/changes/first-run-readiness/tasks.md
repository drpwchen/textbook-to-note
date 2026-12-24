# Tasks — first-run-readiness

- [x] `source_problem()` and its use in both modes → An unusable input is named in one line
- [x] `batch_dir_convert()` creates the output folder first and keeps going → One unusable book
- [x] single-file scan warning → An empty result is not reported as a plain success
- [x] `--glossary-pairs`, heading position → Run-in glossary entries
- [x] READMEs, quickstart, AGENTS.md, CLAUDE.md
- [x] `converter/test_first_run.py` covers every scenario; it runs in CI
- [x] CI runs the README's own commands on Windows, macOS (both chips) and Linux
- [x] Duration estimate: two whole open textbooks, 1,347 pages in 232 s and 1,229 pages in 302 s
      while both ran at once on one desktop (0.17 and 0.25 s a page)
- [ ] Archive on release
