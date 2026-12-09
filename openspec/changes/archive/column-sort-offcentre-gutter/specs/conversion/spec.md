# Delta — conversion

## ADDED Requirements

### Requirement: An off-centre gutter vetoes the page-centre column split on the text-layer path

When `column_order_boxes()` accepts a fitz page at the page centre, `column_sorted_text()`
SHALL measure the page's gutter (`find_text_gutter()`). It SHALL return `None` when that gutter
shows the centre split is misfiling lines (`centre_split_misfiles()`). The page then gets the
same plain `get_text()` text a declined page gets today. In all other cases the column-sorted
text is returned unchanged.

`T2N_COLUMN_GUTTER_CHECK=0` turns the check off; it is on when the variable is unset.

**Column lines.** Only upright lines (`dir` = (1, 0) within 1e-3) with non-blank text are used.
A column line is one whose width is between `COLUMN_GUTTER_LINE_FRAC` = (0.25, 0.60) of the page
width, inclusive.

**`find_text_gutter()`.**

- The search band is x from 0.30 to 0.75 of the page width (`COLUMN_GUTTER_SEARCH`).
- For each x in the band it counts the column lines with `x0 < x < x1`, computed exactly over the
  open intervals between line edges.
- The lowest count across the band must not exceed `COLUMN_GUTTER_MAX_CROSS_FRAC` = 0.10 of the
  column lines.
- The widest contiguous run of x at that lowest count must be at least `COLUMN_GUTTER_MIN_PT` =
  4 pt wide. The gutter is the midpoint of that run.
- At least `COLUMN_GUTTER_MIN_SIDE` = 5 column lines must end at or before the gutter, and 5 must
  start at or after it.
- Otherwise there is no gutter and the check does not fire.

**`centre_split_misfiles()`** is true when at least `COLUMN_GUTTER_MISFILED_MIN` = 1 column line
meets all three of these:

- it lies entirely on one side of the gutter (`x1 <= gutter` or `x0 >= gutter`);
- the centre split files it as full-width (`x0 < centre - tol` and `x1 > centre + tol`, with
  `tol = COLUMN_TOL_FRAC × width`);
- a column line on the other side of the gutter overlaps it vertically
  (`other.y0 < y1 and y0 < other.y1`).

#### Scenario: BMJ-style off-centre two-column page (the defect)
- **GIVEN** a page 595 pt wide with columns at x 141.7–347.5 and 357.5–563.2, each holding at
  least 5 lines and set side by side, with a content stream that lists the left column before
  the right
- **WHEN** it is rendered with defaults
- **THEN** the page text equals its `T2N_COLUMN_SORT=0` text, and every left-column line comes
  before every right-column line

#### Scenario: symmetric two-column page (unchanged)
- **GIVEN** columns at x 50–290 and 305–545 on a 595 pt page
- **THEN** the gutter is found within 0.02 of the width of 297.5, the check does not fire, and
  the text is byte-identical to the check disabled

#### Scenario: single-column page (failure case: no gutter)
- **GIVEN** prose lines 0.70 of the page width wide
- **THEN** `find_text_gutter()` returns `None`

#### Scenario: misfiled lines with nothing beside them (failure case)
- **GIVEN** a left block of lines at x 36–339 near the top of the page, and a right box at x
  406–575 lower down with no vertical overlap
- **THEN** the check does not fire and the column-sorted text is kept

#### Scenario: one table row crosses the gutter
- **GIVEN** the off-centre page above plus one 171 pt line at x 300–471 (crossers 1 of ≥ 11)
- **THEN** the gutter is still found between the columns and the check fires

#### Scenario: kill switch
- **GIVEN** the off-centre page and `T2N_COLUMN_GUTTER_CHECK=0`
- **THEN** the text is byte-identical to the column sort before this change

#### Negative constraints
- MUST NOT change `column_order_boxes()`, `COLUMN_TOL_FRAC`, `COLUMN_MIN_LINES`, or anything
  on the OCR path.
- MUST NOT reorder text: every page's output equals either the pre-change output or the
  `T2N_COLUMN_SORT=0` output for that page.
- MUST NOT run when `T2N_COLUMN_SORT=0`, or on a page the centre split already declines.
- MUST NOT drop or duplicate a line.
