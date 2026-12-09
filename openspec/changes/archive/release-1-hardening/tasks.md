# Tasks — release-1-hardening

## Implementation

- [x] Version guard as the first statement of 22 CLIs  → Requirement: A command line refuses a
      Python older than 3.10 in one line
- [x] `errors="replace"` on strict stdout/stderr in those CLIs' `main()` / `__main__`  →
      Requirement: A command line does not crash on a stdout that cannot encode its markers
- [x] `convert.batch_sources()`  → Requirement: `--batch-dir` finds books whatever the letter case
      of their suffix
- [x] `resplit.is_junction()` / `_lstat_is_junction()`, used by `_is_dir_link` and
      `post_convert._is_link`  → Requirement: Junctions are links on every supported Python
- [x] `(?![A-Za-z])` after the panel letter in `FIG_TABLE_PATTERNS`  → Requirement: A figure
      reference never takes the first letter of the next word
- [x] Bilingual `MESSAGE`, `fetch_pyproject_version()` on 403/429, `T2N_UPDATE_RAW_URL` test hook
      → Requirement: The converter CLIs tell the user when a newer release exists (MODIFIED)
- [x] `contextlib.redirect_stdout(sys.stderr)` around `extract()` / `extract_page_scanned()` in
      `figure_remap.py main()`  → Requirement: The extract CLI's stdout is the contract and
      nothing else
- [x] `import pymupdf as fitz` everywhere; `pymupdf>=1.25,<3` (requirements.txt, pyproject.toml)
- [x] Docs: `examples/quickstart.md` (EN + 繁中), `AGENTS.md` Step 2 + § Updating, README /
      README.zh-TW Requirements, feature list (0.9.0), 更新 section, SKILL.md, `docs/versioning.md`
- [x] CI: OS × Python matrix, four missing test files, `T2N_TEST_PDF`, `quickstart` job,
      `windows-cp1252` job

## Verification

- [x] `converter/test_release_hardening.py` — guard placement (22 CLIs, static), run under 3.9
      when `T2N_TEST_OLD_PYTHON` is set (22 CLIs → exit 2 + the line), cp1252 children
      (`post_convert --resplit-only` ×2, `--verify`, `figure_embed_lint`), UTF-8 children,
      `.PDF` / `._*` discovery + a real `--batch-dir`, junction fallback, five REF cases.
      Fails against the build before the fix (mutation run: the B5 and REF checks go red)
- [x] `converter/test_update_check.py` — 27 checks incl. 403/429 + fallback, one fallback
      request, same User-Agent, no fallback on a malformed answer
- [x] `figures/test_contract.py` — `json.loads(stdout)` of `extract` on the sample (pass and
      fail), red with the redirect removed
- [x] `converter/test_maintainer_config.py` — reads only `T2N:`-tagged probe lines
- [x] Full CI test list green locally on Windows: Python 3.12 + PyMuPDF 1.27.2, Python 3.10 +
      PyMuPDF 1.28.2, Python 3.10 + PyMuPDF 1.25.0 (the floor)
- [x] Corpus count of the broken REF pattern (proposal § Why)
- [x] CI run on GitHub: branch `release/1.0`, all jobs on ubuntu / windows / macos × 3.10 / 3.12 + quickstart ×3 + windows-cp1252 (3.9 now installed with uv: setup-python has none for Ubuntu 26.04)
- [x] Mac: the `quickstart (macos-latest)` and `test (macos-latest, …)` CI jobs run it on a GitHub macOS runner. A hand run on a physical Mac was not done; README claims only what CI runs

## Ship

- [x] `CHANGELOG.md` entries under [Unreleased]
- [x] Maintainer approval — Paul delegated the 1.0 release work to the agent on 2026-12-09 (「給你自己做完這些了」); scope = the independent review's findings
- [x] Version bump to 1.0.0 + tag + GitHub Release (release step)
- [x] Archive: fold delta into `openspec/specs/`, move this directory to `changes/archive/`
