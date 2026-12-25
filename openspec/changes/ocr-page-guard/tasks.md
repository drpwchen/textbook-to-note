# Tasks — ocr-page-guard

## Implementation
- [x] `converter/ocr_pages.py`: ink measure, repeated-passage check, resume file, report  → Requirements 1, 2, 3
- [x] `surya_ocr_pdf()`: per-batch rendering, line-by-line reading, flags  → Requirements 1–4
- [x] `paddleocr_vl_adapter.py`: optional `figures` field  → Requirement 2
- [x] `ocr_pages.render()`: huge pages at a lower resolution  → Requirement 5
- [x] docs: `docs/surya-adapter.md`  → all

## Verification
- [x] `python converter/test_ocr_pages.py` (one test per Scenario, no GPU)
- [x] No flag set: output byte-identical to the previous code on the same PDF and adapter

## Ship
- [x] CHANGELOG entry under Unreleased
- [ ] Version bump + tag, archive this change: at the next release
