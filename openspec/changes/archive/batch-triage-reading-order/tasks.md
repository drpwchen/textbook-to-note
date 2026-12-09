# Tasks — batch-triage-reading-order

## Implementation

- [x] `converter/reading_order_check.py` (module + CLI)  → Requirement: Reading order of
      two-column text-layer pages can be measured
- [x] `triage_report.reading_order()` + REVIEW rule + `report()` + `--no-reading-order`
      → Requirement: Triage flags books whose two-column pages read interleaved
- [x] `batch_dir_convert()` → `_triage_entry()` / `write_batch_manifest()`, `T2N_BATCH_TRIAGE`
      → Requirement: `--batch-dir` writes a manifest and triages the books it converted
- [x] Docs: `docs/corpus-maintenance.md` triage section

## Verification

- [x] `converter/test_reading_order_check.py`, one check per Scenario, added to CI
- [x] Flag default: triage ON when `T2N_BATCH_TRIAGE` is unset
- [x] Converted markdown unchanged (the change only adds report files)
- [x] Corpus measurement (proposal §Measured): positive control, patched pages before/after,
      false-report rate on the corpus

## Ship

- [x] `CHANGELOG.md` entry (folded into the unpublished 0.9.0)
- [x] Version tag moved
- [x] Archive: fold delta into `openspec/specs/`, move this directory to `changes/archive/`

Approval: per the maintainer's standing rule for converter work (2026-11-09: finish against an
output contract + validator, no per-spec review rounds) and his 2026-12-09 go-ahead for this
change ("三個都照建議處理完").
