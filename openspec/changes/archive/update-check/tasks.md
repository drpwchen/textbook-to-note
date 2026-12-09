# Tasks — update-check

## Implementation

- [x] `shared/update_check.py` (`register`, `run`, `latest_version`, `fetch_latest`, `notice`)
      → Requirement: The converter CLIs tell the user when a newer release exists
- [x] `register()` first thing in `convert.py main()` and `post_convert.py main()`  → same
- [x] Docs: `AGENTS.md` § Updating, `README.md` § Updating, `skills/textbook-to-md/SKILL.md`

## Verification

- [x] `converter/test_update_check.py`, one check per Scenario, added to CI (other CI tests run
      with `T2N_UPDATE_CHECK=0`)
- [x] Flag default: ON when unset
- [x] Byte-identical with `T2N_UPDATE_CHECK=0` vs the previous build (`git worktree` at `d69dd89`,
      `cmp` on stdout and md)

## Ship

- [x] `CHANGELOG.md` entry under [Unreleased]
- [ ] Version bump + tag + GitHub Release (release step of 1.0.0; the GitHub Release object is what
      `releases/latest` reads — a tag alone is never announced)
- [x] Archive: fold delta into `openspec/specs/`, move this directory to `changes/archive/`
      (2026-12-09, ships in 1.0.0; the bilingual line and the raw pyproject fallback are
      `release-1-hardening`)
