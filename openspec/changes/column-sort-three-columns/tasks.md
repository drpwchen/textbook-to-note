# Tasks — column-sort-three-columns

## Implementation

- [x] `find_three_columns()`, `find_three_columns_in_part()`, `centre_split_misfiles_three()`,
      `prose_right_first()`, `three_column_block_in_stream_order()` in `converter/convert.py`,
      constants at the definition site  → Requirement: Three text columns veto the page-centre
      column split
- [x] `column_sorted_text()` uses them under the existing `T2N_COLUMN_GUTTER_CHECK`  → same
- [x] `reading_order_check.py` measures three columns  → Requirement: Reading order of two-column
      text-layer pages can be measured

## Verification

- [x] `converter/test_column_gutter_check.py` and `converter/test_reading_order_check.py`: a check
      per new Scenario (both already in CI), on synthetic pages only
- [x] Check ON when the variable is unset; `T2N_COLUMN_GUTTER_CHECK=0` gives the old order (test)
- [x] The two books of the proposal, all pages: 529 of 1,368 and 78 of 309 pages change, same
      characters on each; table output identical; pages `reading_order_check.py` reports on the
      converter's output 479 → 1 and 76 → 0 (the 1 is a row-laid table that reads correctly)
- [x] Four other books, all 3,476 pages: 62 pages change, each looked at or an index page
- [x] Library sample of single-, two- and three-column books: see below

Library sample (24 pages each of 760 PDFs, 15,742 pages): 408 pages change in 150 PDFs, 9 of them
only in the three-column block. On 406 the lines switch column clearly less often, on 2 about as
often, on none more often.

Pages of the first book still imperfect, unchanged by this change: 71, 226, 227, 233 (one text
column beside a wide table), 555, 830 (reference tail under 5 lines a column).

## Ship

- [x] `CHANGELOG.md` entry under [Unreleased]
- [ ] Maintainer approval of this delta spec
- [ ] Version bump + tag
- [ ] Archive: fold delta into `openspec/specs/`, move this directory to `changes/archive/`
