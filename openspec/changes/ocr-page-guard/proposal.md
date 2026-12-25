# ocr-page-guard

Tier 1 (four opt-in flags, all default OFF; OCR routing and default output unchanged).

## Why

- A generative OCR engine writes text for a page that has none. Measured with PaddleOCR-VL 1.8 on a
  photographed book: a blank page whose back side shows through came back as 3,444 characters of invented,
  repeating text. It is counted as a good page: it is not empty and has plenty of characters.
- The same engine does not read labels inside figures. Nothing in the output says so, so a reader takes the
  page as fully read.
- A long book is one unit of work: a crash on page 800 of 866 starts again at page 1, and the whole book is
  rendered to disk before the first page is read.
- The adapter is started once per 20 pages. An engine that needs a minute or more to load pays that for every 20 pages.

## What changes

- `T2N_OCR_PAGE_GUARD=1`: text for a page without ink is withheld; a passage repeated over and over is cut
  to one copy, or the page is withheld when the passage is most of it. Each case is marked in the markdown
  and kept, with the withheld text, in `_ocr_report.json`.
- `T2N_OCR_FIGURE_NOTES=1`: pages with figures whose inside was not read get a comment saying so.
- `T2N_OCR_RESUME=1`: finished pages are kept on disk and not read again after an interruption.
- `T2N_OCR_BATCH_PAGES=N`: pages per adapter call (default 20).
- Pages are rendered per batch instead of all at the start. The output is the same.

## Not doing

- No change to which PDFs go to OCR, or to which engine runs by default.
- No reading of the labels inside figures.
- No second OCR attempt for a withheld page.
- No judgement of garbled text that neither repeats nor sits on a blank page.

## Risk

Withholding real text. Limited by the ink measure (see the delta), by the marker in the page and by keeping
the withheld text in the report. Nothing changes for a user who sets no flag.

## Affected specs

- `openspec/specs/conversion/spec.md` — four requirements added
