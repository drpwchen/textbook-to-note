# column-sort-three-columns

Tier 1 — drafted 2026-12-22. Implemented on a branch; awaiting the maintainer's line-by-line
approval before it is merged or archived.

## Why

`column_sorted_text()` splits every page at the page centre. On a three-column page the middle
column contains the centre, so each of its lines is filed as a **full-width separator** and opens
a new band: the output alternates left, middle, right, line by line.

The off-centre gutter check (0.9.0) does not catch this. It looks for one gutter between lines at
least 0.25 of the page width wide; the columns of a three-column page are about 0.28 wide, so most
of their lines are narrower than that and the page usually has no measurable gutter.
`reading_order_check.py` uses the same measurement, so it under-reports the defect as well.

Measured with three-column geometry (share of adjacent column lines that switch column):

| Book | three-column pages | scrambled today | reported by `reading_order_check.py` |
|---|---|---|---|
| paediatric guideline compendium (1,368 pages) | 675 | 467 | 47 |
| spinal-control textbook (309 pages) | 82 | 73 | 9 |

The scrambled pages switch column on 48-97% of lines. In the PDFs' own content stream the same
pages switch on about 1%: the stream is right and the sort scrambles it.

## What changes

- A page the centre split accepts is also checked for **three** text columns, on the whole page or
  above/below a wide table. If the centre split files a middle-column line as full-width beside
  another column's line, and the content stream switches column less often than the sorted text,
  the centre split is declined and the page keeps its plain `get_text()` text.
- If such a page also holds two-column prose that the stream stores right column first, only the
  three-column block takes the stream's order; the prose stays sorted.
- `reading_order_check.py` measures three-column pages by their three columns.

## Not doing

- **Not sorting into three columns.** As with the off-centre check, three-column tables are laid
  out row by row in the stream, and a column sort would scramble them.
- **Not repairing a page whose own stream is out of order.** It stays as it is today.
- **Not detecting three columns of fewer than 5 lines each** (the tail page of a reference list),
  **or one text column beside a two-column-wide table.** Those pages stay as they are today.
- **Not touching** `column_order_boxes()`, any existing `COLUMN_*` value, or the OCR path.
- **Not reordering columns a stream lists right to left.** Some indexes are stored that way: each
  column now reads whole, but the right column comes first.
- **No new environment variable.** `T2N_COLUMN_GUTTER_CHECK=0` turns off both checks.

## Risk

Changes default-ON output, only on pages where the check fires; each gets exactly its
`T2N_COLUMN_SORT=0` text. Corpus measurement: see `tasks.md`.

## Affected specs

- `openspec/specs/conversion/spec.md` — one requirement added, "Reading order of two-column
  text-layer pages can be measured" modified.
