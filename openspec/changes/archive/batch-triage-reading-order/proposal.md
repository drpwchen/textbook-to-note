# batch-triage-reading-order

Tier 1 — 2026-12-09. Converter work under the maintainer's standing rule (output contract +
validator, no per-spec review rounds); go-ahead for this change given 2026-12-09.

## Why

Every quality check in this repo looks at characters, pages or chapters: OCR verdicts, table
QC, the split validator, `chapter_check.py`, the index audit. A page whose two columns come out
interleaved line by line has every character and every page marker right, so it passes all of
them. The BMJ defect fixed in 0.9.0 (`column-sort-offcentre-gutter`) was found by a person
reading the output, not by any check. The conversion spec already says a character-level check
is no evidence of reading order.

Second, `triage_report.py` (BLOCKED / REVIEW / ODD per book) needs a batch manifest that no
current code path writes, so it never runs unless someone builds a manifest by hand.

## What changes

- `converter/reading_order_check.py` measures reading order on two-column text-layer pages
  directly from the PDF geometry: what share of adjacent column lines in the output switch sides
  of the measured gutter. A rate above 0.30 is an interleaved page.
- `triage_report.py` runs it for every entry that names its PDF; one interleaved page makes the
  book `REVIEW`, with the pages listed.
- `--batch-dir` appends one entry per converted book to `OUTPUT_DIR/batch_manifest.json` and
  triages exactly the books of that run into `OUTPUT_DIR/batch_triage.json`
  (`T2N_BATCH_TRIAGE=0` skips the triage).

## Not doing

- Not a gate: nothing is held, moved or failed on a reading-order result; the exit code of a
  batch is unchanged.
- Not repairing interleaved pages. The check names them; a fix is a separate change.
- Not measuring OCR'd pages differently (they have no text layer, so no gutter is found and
  they come out `unmeasured`), nor single-column pages.
- Not wiring triage into `post_convert.py`: it works on the corpus after the split, where the
  per-book conversion stats no longer exist.
- Not changing any existing triage threshold.

## Risk

No converted markdown changes; the run writes two report files. A false `REVIEW` costs a human
a look: a row-laid table (whose content stream is row by row, and right) switches sides on every
row. Measured below: 3 of 560 patched pages scored worse after a correct fix, all row-laid
tables or block-order swaps.

## Measured (2026-12-09)

- **Positive control:** Meng 2026 (BMJ 395:e101057) converted with
  `T2N_COLUMN_GUTTER_CHECK=0`: 16 of 17 measured pages interleaved (rates 0.36–0.94). With 0.9.0:
  0 of 17.
- **0.9.0 corpus patch:** 640 pages in 63 books of the author's corpus were brought to the 0.9.0
  text. Of the 560 measurable ones, 513 were interleaved before and 5 after; 555 improved, 2 were
  unchanged and 3 got worse. All 3 worse pages were read: a row-laid table that now reads row by
  row, and two pages where a heading or table moved relative to the body.
- **What it finds on the corpus:** 265 single-PDF books with a `full_text.md`; 225 had at least
  one measurable page (51,967 pages measured). 24 books have ≥ 1 interleaved page (p90 of the
  count = 1, matching triage's "near p90" rule), 574 pages in all. Most are real: books converted
  before the current column sort (May 2026) whose stored text still alternates columns —
  Reichert *Palpation Techniques* (287 pages, e.g. the foreword), DeStefano *Greenman's* (81,
  technique steps), AAOS *Postoperative* (29). For 132 of these pages the stored text was exactly
  the unsorted render and today's converter measures in order; those were brought to the current
  text (132 of 132 under 0.30 afterwards). Another 370 also measure in order with today's
  converter but their stored text is not the plain unsorted render (Reichert's 287 among them),
  so only a full re-conversion fixes them. 75 flagged pages still read interleaved with today's
  converter (tables and boxed layouts, e.g. AAP 46, Hodges 9) — the residue a REVIEW points at.
- Tests: `converter/test_reading_order_check.py`, 20 checks.

## Affected specs

- `openspec/specs/conversion/spec.md` — three requirements added.
