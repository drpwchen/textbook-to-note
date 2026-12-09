# Tasks — column-sort-offcentre-gutter

## Implementation

- [x] `find_text_gutter()` + `centre_split_misfiles()` in `converter/convert.py`, constants at the
      definition site  → Requirement: An off-centre gutter vetoes the page-centre column split
- [x] `column_sorted_text()` returns `None` when the check fires; `T2N_COLUMN_GUTTER_CHECK=0`
      kill switch  → same

## Verification

- [x] `converter/test_column_gutter_check.py`, one check per Scenario, added to CI
- [x] Flag default: check ON when unset
- [x] Byte-identical with the flag `0` (test) and on the symmetric Frontiers paper (`cmp`)
- [x] Corpus measurement (run report): every changed page = its `T2N_COLUMN_SORT=0` text; changed
      pages read in full

## Ship

- [x] `CHANGELOG.md` entry under [Unreleased]
- [x] Maintainer approval of this delta spec (Paul, 2026-12-09)
- [x] Version bump + tag (v0.9.0)
- [x] Archive: fold delta into `openspec/specs/`, move this directory to `changes/archive/`
