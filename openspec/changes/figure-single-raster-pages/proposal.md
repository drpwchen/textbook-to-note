# figure-single-raster-pages

Tier 2 (touches `figures/figure_qc_gate.py`). One new threshold, `LEFT_OUT_PANEL_MIN`; no existing
value changes. Approved by the maintainer on 2026-12-24.

## Why

On the bundled sample (OpenStax A&P ch. 1, 19 figures) `figure_remap.py extract` answers
`status: pass, match_quality: exact` for crops that are not the figure: Fig 1.15 and 1.18 are a
paragraph of body text, 1.3, 1.4, 1.5, 1.14 and 1.19 are a slice of the figure. Fig 1.11 is refused.
A note would embed the wrong picture under the right caption.

Two causes:

1. `_select_backend()` sends every page with fewer than two rasters and fewer than ten text blocks
   to the backend written for scanned pages. A born-digital page with one picture and a few
   paragraphs is exactly that. The scanned backend guesses the figure from ink density and does not
   check for body text, because on a real scan the OCR text covers the whole page.
2. `geometric_match_bbox()` joins every raster nearest to a caption. On the page of Fig 1.11 that
   includes a QR code and an icon two paragraphs above the figure.

## What changes

- A page whose own text lies mostly outside its pictures is treated as born-digital, and its figure
  is the picture the caption owns.
- When the scanned backend does run on a page with no scan behind the text, a crop holding a
  body paragraph is refused.
- A running header is no longer taken for a label of the figure under it.
- A raster separated from the caption's nearest raster by a body paragraph is not part of the figure.
- A caption whose nearest raster lies behind a body paragraph gets no raster: the page is refused
  instead of returning an unrelated photo for a vector figure.

## Not doing

- No change to `WHITESPACE_FILL_MIN`, `TEXT_BLEED_CHAR_MAX`, `PROSE_LINE_MIN` or any pre-gate value.
- No change for real scans: a page image under the text keeps the scanned backend and its checks.
- No new environment variable and no new contract key.
- No detection of vector figures: such a page is refused. A vector figure with an unrelated picture and
  no body paragraph between that picture and the caption can still return the picture.

## Risk

A scan wrongly taken for born-digital would lose its figures. Covered by synthetic scans in the
tests and by the measurement in `tasks.md`.

A legend, description or credit of three or more lines of 35 characters or more, in its own text
block between a picture and its caption, counts as a body paragraph: the correct picture is then
refused. Seen on synthetic pages only; 0 of the 1,718 (page, figure number) pairs of the three sampled books
changed.

The refusal covers the page asked for. The search of the neighbouring pages can still return a
picture from there.

## Affected specs

- `openspec/specs/figure-extraction/spec.md` — five requirements added
