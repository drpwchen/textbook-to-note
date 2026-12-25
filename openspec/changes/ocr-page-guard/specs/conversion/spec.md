## ADDED Requirements

### Requirement: Invented and repeated OCR text can be kept out (opt-in)

With `T2N_OCR_PAGE_GUARD=1`, `surya_ocr_pdf()` SHALL check every OCR'd page before it is written.

1. **No ink.** The page image is reduced to about 100 dpi and its outer 5% on each side ignored. The paper
   colour is the 90th percentile of each colour channel. A pixel is ink when any channel differs from the paper by
   more than 0.4 of the larger of (paper, 255 − paper). When fewer than 0.0002 of the pixels are ink, the page is
   blank and any text returned for it is withheld.
2. **Repeated passage.** A unit of 2–40 characters (spaces, table bars and rule characters ignored) that holds
   at least 2 different letters, is not `N/A`, and occurs 10 or more times in a row over at least 60 characters is
   a repeated passage. Copies that stand in table cells or on lines of their own count only from 20 in a row on: real
   tables repeat a header or a value. When repeated passages are at least 0.3 of the page's characters, the page is withheld;
   otherwise each is cut to one copy and the rest of the page is kept.

A withheld page holds only `<!-- ⚠️ OCR: page N withheld (<reason>); see the PDF -->`; a cut page starts with
`<!-- ⚠️ OCR: page N repeated itself; cut to one copy, text may be missing; see the PDF -->`. A blank page for which
the engine returned nothing stays empty without a comment. Withheld pages count as empty in the book-level
quality check. `_ocr_report.json` next to `full_text.md` SHALL list each case with page, reason and the
engine's original text.

#### Scenario: blank page with show-through
- **GIVEN** a page image whose only marks are pale (show-through) and an adapter that returns 3,000 characters for it
- **THEN** the page holds the withheld comment and none of that text, and the report holds the text

#### Scenario: repeated passage inside a real page
- **GIVEN** a printed page of 1,000 characters followed by one 8-character unit 12 times
- **THEN** the 1,000 characters are kept, the unit occurs once, and the page starts with the "repeated itself" comment

#### Scenario: a printed page is not touched (failure case)
- **GIVEN** a printed page with a table of `+` signs, `N/A` cells, dotted leaders, or one value in 7 neighbouring cells
- **THEN** its text is identical to the text without the flag

#### Scenario: light text on a dark page (failure case)
- **GIVEN** a page printed white on dark
- **THEN** it is not blank

#### Scenario: off by default
- **GIVEN** `T2N_OCR_PAGE_GUARD` unset
- **THEN** the text is written as the engine returned it and no `_ocr_report.json` is written

### Requirement: Pages with unread figures can be marked (opt-in)

An adapter MAY add `"figures": [[x0, y0, x1, y1], ...]` to a page's line: the boxes of figures whose inside it
did not read. With `T2N_OCR_FIGURE_NOTES=1`, a page with at least one such box of 0.01 of the page area or more SHALL end with
`<!-- OCR: N figure(s) on this page; labels and numbers inside were not read; see the PDF -->` and the page SHALL be listed in
`_ocr_report.json`. `paddleocr_vl_adapter.py` SHALL send the field. A withheld page gets no figure note.

#### Scenario: figure page
- **GIVEN** an adapter line with one box covering 0.2 of the page
- **THEN** the page ends with the comment for 1 figure and the report lists the page

#### Scenario: small ornament, or flag unset (failure case)
- **GIVEN** a box of 0.001 of the page, or `T2N_OCR_FIGURE_NOTES` unset
- **THEN** the page has no comment

### Requirement: An interrupted OCR run can continue (opt-in)

With `T2N_OCR_RESUME=1`, each page's adapter line SHALL be appended to `_ocr_resume.jsonl` next to `full_text.md` as soon as
the adapter sends it. The first line identifies the run: SHA-256 of the PDF, page count, dpi, and SHA-256 of the
adapter file. A later run with the same identity SHALL read only the missing pages; with any other identity it
SHALL start again. The file is removed when `full_text.md` has been written.

#### Scenario: crash in the middle
- **GIVEN** a 5-page PDF and an adapter that dies after page 3
- **WHEN** the same conversion runs again
- **THEN** the adapter is asked for pages 4 and 5 only, and the result equals an uninterrupted run

#### Scenario: another PDF or adapter (failure case)
- **GIVEN** a resume file from a different PDF, dpi or adapter
- **THEN** all pages are read again

### Requirement: Pages per adapter call can be set

`T2N_OCR_BATCH_PAGES` (positive integer, default 20, anything else = 20) SHALL set how many pages one adapter call
gets. The GPU lease is held per call. The time limit of a call is 1,800 seconds or 90 seconds per page, whichever is larger.

#### Scenario: larger batch
- **GIVEN** a 45-page PDF and `T2N_OCR_BATCH_PAGES=100`
- **THEN** the adapter is started once, and the output equals the default's

### Requirement: A page with an enormous paper size is still read

A page that would be larger than 178,956,970 pixels at the chosen dpi SHALL be rendered with a long edge of 5,000 pixels
instead. Every shipped adapter opens images with Pillow, which refuses anything larger, so such a book always failed.
This needs no flag.

#### Scenario: a scan placed on a huge page
- **GIVEN** a PDF whose pages measure 7,000 x 5,500 points
- **THEN** the adapter gets images of 5,000 pixels on the long edge, and the book converts

#### Scenario: ordinary pages (failure case)
- **GIVEN** a page of 178,956,970 pixels or fewer at the chosen dpi
- **THEN** its image is the same as before

#### Negative constraints (the four flags)
- MUST NOT change routing, `--force-surya`, or the output when no flag is set.
