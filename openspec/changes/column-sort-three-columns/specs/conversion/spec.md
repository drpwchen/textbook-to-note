# Delta — conversion

## ADDED Requirements

### Requirement: Three text columns veto the page-centre column split on the text-layer path

When `column_order_boxes()` accepts a fitz page at the page centre, `column_sorted_text()` SHALL
return `None` if `centre_split_misfiles_three()` is true, so that the page keeps its plain
`get_text()` text. `T2N_COLUMN_GUTTER_CHECK=0` turns this check off together with the off-centre
gutter check.

**`find_three_columns()`** returns the left, middle and right column lines, or `None`.

- Only upright, non-blank lines whose width is between `COLUMN3_LINE_FRAC` = (0.15, 0.33) of the
  page width, inclusive, are used.
- One gutter is searched in each band of `COLUMN3_SEARCH` = (0.25, 0.48) and (0.52, 0.78) of the
  page width, by the same rule as `find_text_gutter()`: the widest run of x at the lowest crossing
  count, that count at most `COLUMN_GUTTER_MAX_CROSS_FRAC` = 0.10 of the lines used, the run at
  least `COLUMN_GUTTER_MIN_PT` = 4 pt wide.
- Each of the three columns must hold at least `COLUMN3_MIN_SIDE` = 5 of those lines.

**`find_three_columns_in_part()`** runs it on the whole page. If that finds nothing (a table wider
than one column closes the gutters), it runs it on the lines above and on the lines below each of
the 9 cuts that divide the text height into `COLUMN3_CUTS` = 10 equal parts, and returns the part
whose three columns hold the most lines.

**`centre_split_misfiles_three()`** is true when all three hold:

- at least one middle-column line is filed as full-width by the centre split and overlaps
  vertically a line of the left or right column;
- the content stream switches between the three columns fewer times than the centre split's order;
- the page does not also hold two-column prose listed right column first (`prose_right_first()`).
  That is: of the other
  column lines (`COLUMN_GUTTER_LINE_FRAC` wide), at least 5 end at or before centre + tol and 5
  start at or after centre - tol, and in fewer than half of the vertically overlapping
  left/right pairs the left line comes first in the stream.

**`three_column_block_in_stream_order()`** handles the page that fails only the last condition.
The three-column block is the lines entirely below the lowest, or entirely above the highest,
two-column prose line (a column line wider than 0.33 of the page width, on one side of the centre
± tol). If the block itself has three columns by `find_three_columns()` and its content stream
switches column less often than the sorted text, the block's lines are output in stream order and
every other line keeps its sorted order, block after or before the rest by position. Otherwise the
page keeps its pre-change text.

#### Scenario: three-column page (the defect)
- **GIVEN** a 603 pt page with columns at x 54-194, 223-363 and 398-538, 20 lines each, side by
  side, and a content stream that lists the columns in order
- **WHEN** it is rendered with defaults
- **THEN** every left line precedes every middle line, every middle line precedes every right
  line, and the text equals the `T2N_COLUMN_SORT=0` text

#### Scenario: two-column page (unchanged)
- **GIVEN** columns at x 50-290 and 305-545 on a 595 pt page
- **THEN** no three columns are found and the column-sorted text is unchanged

#### Scenario: a column with too few lines (failure case)
- **GIVEN** the three-column page with only 4 lines in the middle column
- **THEN** `find_three_columns()` returns `None`

#### Scenario: a table lies across the gutters
- **GIVEN** the three-column page with a table above it whose cells cover both gutters
- **THEN** `find_three_columns()` returns `None` for the whole page, the columns are found below
  the table, and the check fires

#### Scenario: the stream is interleaved too (failure case)
- **GIVEN** three columns whose content stream is row by row
- **THEN** the check does not fire and the page keeps its pre-change text

#### Scenario: two-column prose listed right column first (failure case)
- **GIVEN** a three-column table above two-column prose, and a content stream that lists the
  right prose column before the left one
- **THEN** the page is not declined; the table is output in stream order, followed by the left
  prose column and then the right one. With the left column first in the stream it is declined

#### Scenario: kill switch
- **GIVEN** the three-column page and `T2N_COLUMN_GUTTER_CHECK=0`
- **THEN** the text is the centre-split text from before this change

#### Negative constraints
- MUST NOT sort lines into three columns: a line comes out in the centre split's order or in the
  content stream's order, nothing else.
- MUST NOT drop or duplicate a line.
- MUST NOT change `column_order_boxes()`, the value of an existing `COLUMN_*` constant, or the
  OCR path.

## MODIFIED Requirements

### Requirement: Reading order of two-column text-layer pages can be measured

`converter/reading_order_check.py` SHALL measure, read-only, whether a converted book's
two- and three-column pages come out one column at a time. `check_book(pdf, full_text_md)` returns
`pages_measured`, `interleaved_pages` (`[page, rate]`) and `verdict`
(`interleaved` / `ok` / `unmeasured`).

Per PDF page:

- The columns are the three of `convert.find_three_columns()` over the page's upright lines; when
  it finds none, the column lines (`convert._column_lines()`) lying entirely on one side of
  `convert.find_text_gutter()`. Neither → the page is not measured.
- Each of those lines is located
  in that page's section of the md (`<!-- page N -->` to the next marker, whitespace collapsed)
  by the first `KEY_CHARS` = 24 characters of its `clean_text()`. A line whose key is shorter,
  ends in `-`, is absent or occurs more than once is not used.
- With at least `MIN_LINES` = 10 located lines, rate = adjacent located lines (in md order) on
  different columns / (located − 1). The page is interleaved when rate > `MAX_SWITCH_RATE` = 0.30.

#### Scenario: interleaved columns are reported
- **GIVEN** an off-centre two-column page (columns at x 141.7–347.5 and 357.5–563.2, 20 lines
  each) and an md whose page-1 section alternates one left and one right line
- **THEN** `verdict` is `interleaved` and page 1 is listed with a rate above 0.30

#### Scenario: one column after the other is ok
- **GIVEN** the same page and an md with all left lines before all right lines
- **THEN** `verdict` is `ok` and `pages_measured` is 1

#### Scenario: three columns interleaved line by line
- **GIVEN** a page with columns at x 54, 223 and 398, 20 lines each, and an md whose page-1
  section alternates left, middle, right
- **THEN** page 1 is listed in `interleaved_pages`

#### Scenario: three columns in order
- **GIVEN** the same page and an md with the columns one after another
- **THEN** `verdict` is `ok` and `pages_measured` is 1

#### Scenario: converter output, before and after 0.9.0
- **GIVEN** that page converted by `convert_pdf()` with `T2N_COLUMN_GUTTER_CHECK=0`
- **THEN** `verdict` is `interleaved`; converted with the default, `verdict` is `ok`

#### Scenario: single-column page (failure case: nothing to measure)
- **GIVEN** a page of 30 lines 0.70 of the page width wide
- **THEN** `verdict` is `unmeasured`, `pages_measured` 0

#### Scenario: md does not hold the page's lines (failure case: OCR'd or edited text)
- **GIVEN** the two-column page and an md whose page-1 section holds other text, or no
  `<!-- page 1 -->` marker
- **THEN** `verdict` is `unmeasured`, never `interleaved`

#### Negative constraints
- MUST NOT write any file except the `--json` report the CLI is asked for.
- MUST NOT be used as a gate: no exit code, hold or move depends on it.
