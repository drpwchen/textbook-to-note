# Delta — conversion

## ADDED Requirements

### Requirement: Reading order of two-column text-layer pages can be measured

`converter/reading_order_check.py` SHALL measure, read-only, whether a converted book's
two-column pages come out one column at a time. `check_book(pdf, full_text_md)` returns
`pages_measured`, `interleaved_pages` (`[page, rate]`) and `verdict`
(`interleaved` / `ok` / `unmeasured`).

Per PDF page:

- The gutter is `convert.find_text_gutter()` over the page's upright lines. No gutter → the page
  is not measured.
- Each column line (`convert._column_lines()`) lying entirely on one side of the gutter is located
  in that page's section of the md (`<!-- page N -->` to the next marker, whitespace collapsed)
  by the first `KEY_CHARS` = 24 characters of its `clean_text()`. A line whose key is shorter,
  ends in `-`, is absent or occurs more than once is not used.
- With at least `MIN_LINES` = 10 located lines, rate = adjacent located lines (in md order) on
  different sides / (located − 1). The page is interleaved when rate > `MAX_SWITCH_RATE` = 0.30.

#### Scenario: interleaved columns are reported
- **GIVEN** an off-centre two-column page (columns at x 141.7–347.5 and 357.5–563.2, 20 lines
  each) and an md whose page-1 section alternates one left and one right line
- **THEN** `verdict` is `interleaved` and page 1 is listed with a rate above 0.30

#### Scenario: one column after the other is ok
- **GIVEN** the same page and an md with all left lines before all right lines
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

### Requirement: Triage flags books whose two-column pages read interleaved

`triage_report.triage()` SHALL, for an entry that carries `pdf` and whose book folder holds
`full_text.md`, run `reading_order_check.check_book()` (or use a precomputed
`reading_order` in the entry). At least `READING_ORDER_PAGES` = 1 interleaved page makes the book
`REVIEW` (a `BLOCKED` book stays `BLOCKED`), with the reason
`<n> of <m> two-column pages read interleaved (pages …)` naming up to 10 pages.
`--no-reading-order` skips the measurement.

#### Scenario: interleaved book
- **GIVEN** an entry `{book, pdf, pages}` whose `full_text.md` interleaves the columns
- **THEN** the tier is `REVIEW` and a reason contains `interleaved` and `pages 1`

#### Scenario: no pdf in the entry (failure case)
- **GIVEN** the same book but no `pdf` key
- **THEN** no reading-order reason is added

#### Negative constraints
- MUST NOT change any other tier rule or threshold.
- An unreadable PDF MUST NOT abort the report (the entry gets verdict `error`, no reason).

### Requirement: `--batch-dir` writes a manifest and triages the books it converted

At the end of a `--batch-dir` run that converted at least one book, `batch_dir_convert()` SHALL
append one entry per book converted in the run (`book`, `pdf`, `chapters`, `pages`, `tables`,
`content_loss_tables`, `flag_rate`, `review_queue`, `warnings`; an OCR'd book gets a warning
naming Surya OCR) to `OUTPUT_DIR/batch_manifest.json`, then triage exactly those entries, print
the buckets and write them to `OUTPUT_DIR/batch_triage.json`. `T2N_BATCH_TRIAGE=0` skips the
triage (the manifest is still written).

#### Scenario: a run converts a book
- **THEN** `batch_manifest.json` gains its entry and `batch_triage.json` lists it in its tier

#### Scenario: kill switch
- **GIVEN** `T2N_BATCH_TRIAGE=0`
- **THEN** the manifest is appended and no `batch_triage.json` is written

#### Scenario: nothing converted (failure case)
- **GIVEN** a run in which every book was skipped
- **THEN** neither file is written

#### Negative constraints
- MUST NOT change any converted markdown file, the progress file, or the run's exit code.
- MUST NOT triage books that were skipped in this run.
