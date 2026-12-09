# column-sort-offcentre-gutter

Tier 1 — drafted 2026-12-09, approved by the maintainer 2026-12-09, shipped in 0.9.0.

## Why

`column_sorted_text()` splits every fitz page at the page centre. On a two-column page whose
gutter is well off centre, every line of the column that contains the centre spans
centre ± `COLUMN_TOL_FRAC` (0.05) of the width, so `column_order_boxes()` files it as a
**full-width separator**. Each such line then opens a new band, and the output alternates
one line of each column: left, right, left, right.

Measured on Meng 2026, BMJ 395:e101057 (20 pages, two 206 pt columns at x 141.7–347.5 and
357.5–563.2 on a 595 pt page, gutter at 0.59 of the width because of a left margin strip):

- **Pages 2–20:** 1,005 of 1,348 adjacent column-line pairs switch columns (0.75).
- **Page 2:** all 49 left-column lines are filed as full-width.
- **What isn't the cause:** shrinking the tolerance to 0.005 changes nothing (0.80), and
  dropping rotated margin text changes nothing.
- **What fixes it:** splitting at the true gutter, or not sorting at all (`T2N_COLUMN_SORT=0`),
  gives 0.01 and 0.02.

The content stream of this PDF is already in reading order; the sort is what scrambles it. A
symmetric two-column paper (Frontiers in Immunology 2026, gutter at 0.50) is unaffected.

## What changes

When the centre split has accepted a page, a measured gutter is used as a **check**: if the
centre split files as full-width a column line that sits entirely on one side of the measured
gutter, with a column line beside it on the other side, the centre split is declined for that
page. The page then takes the path every declined page already takes (plain `get_text()`). Each
page's output is therefore either exactly today's or exactly the `T2N_COLUMN_SORT=0` output.

`T2N_COLUMN_GUTTER_CHECK=0` restores today's output byte for byte.

## Not doing

- **Not sorting at the measured gutter.** It was tried and rejected: on the guideline corpus it
  swaps one scramble for another on table and form pages laid out as rows (NASS
  question / recommendation tables, a PVA drug table, the Novak recommendations table), where
  the content stream is row by row and already right.
- **Not touching `column_order_boxes()`**, `COLUMN_TOL_FRAC`, `COLUMN_MIN_LINES`, or the OCR
  path (`order_ocr_blocks()`, `find_ocr_gutter()`, `T2N_OCR_GUTTER`).
- **Not adding reordering to a page the centre split declines today.** The check can only
  decline.
- **Not handling rotated margin text or first-page side strips specially.** On a declined page
  they appear where the content stream puts them.
- **Not repairing a page whose stream is itself interleaved and whose gutter is off centre.**
  It stays as it is today. None was found in the measured corpus.

## Risk

This changes default-ON output, but only on pages where the check fires. Each of those pages
gets the plain `get_text()` text instead of the column-sorted text.

If a PDF's content stream is out of reading order on such a page, the page reads in stream
order. Example: CDC mTBI p5, where the stream puts a heading after its paragraph. That page
would have fired under a looser trigger; the "column line beside it" condition is what keeps it
out.

Corpus measurement (2026-12-09):
- **Guideline corpus:** 20 of 5,283 pages change. All 20 were read; the changes are
  corrections or neutral. With the check off, every page is identical to 0.8.3.
- **Textbook library:** 792 books, up to 25 sampled pages each. 118 of 16,418 sampled pages
  change. About 20 were read across 12 books; all were corrections (multi-column reference
  lists, row-laid tables, figure pages, Krajbich's off-centre body text) and none got worse.
- **Every changed page** equals its `T2N_COLUMN_SORT=0` text.

`T2N_COLUMN_SORT=0` still disables all column sorting, and the check with it.

## Affected specs

- `openspec/specs/conversion/spec.md` — one requirement added. "Reading order survives
  multi-column layout" is unchanged.
