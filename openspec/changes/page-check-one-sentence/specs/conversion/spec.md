## ADDED Requirements

### Requirement: A page can be put next to its text

`converter/page_check.py pages <book>` SHALL write, for each chosen page, the page rendered from the
source PDF as a PNG (long edge 1,100 px) and the text that `full_text.md` holds for that page, and
one PDF holding only the chosen pages. `<book>` is a book folder under `OUTPUT_DIR`. `--pages 3,10-12`
chooses pages; without it the choice is the one in "The pages to look at are chosen by position and by
oddness". The files go to `OUTPUT_DIR/_page_check/<book>/`. `--pdf-only` writes the PDF alone, for a local
OCR engine.

#### Scenario: named pages
- **GIVEN** a converted 33-page book
- **WHEN** `page_check.py pages <book> --pages 3,10-12` runs
- **THEN** the output folder holds four PNG files, four text files and a four-page PDF, stdout lists the
  four page numbers, and the exit code is 0

#### Scenario: the source PDF is gone (failure case)
- **GIVEN** a book whose source PDF cannot be found
- **WHEN** the command runs
- **THEN** stdout names the missing path, no image is written and the exit code is 2

**Negative constraints**
- MUST NOT write to the source PDF or change `full_text.md`.
- MUST NOT call a model or the network.

### Requirement: Page images beyond 60 need the user's yes

`page_check.py pages` SHALL count the page images it writes for a book since its last record, a page
written twice counting twice, and SHALL refuse a call that would bring the count above 60 unless
`--user-agreed` is given.

#### Scenario: the 61st image
- **GIVEN** a book for which 50 page images were written since its last record
- **WHEN** `pages <book> --pages 1-12` runs
- **THEN** no image is written, stdout names the count, the limit of 60 and the approximate cost, and the
  exit code is 3

#### Scenario: pages for a local OCR engine
- **GIVEN** the same book
- **WHEN** `pages <book> --pages 1-300 --pdf-only` runs
- **THEN** the PDF is written, the count stays at 50 and the exit code is 0

**Negative constraints**
- The agent MUST NOT pass `--user-agreed` unless the user agreed to a stated cost.

### Requirement: The pages to look at are chosen by position and by oddness

Without `--pages`, the command SHALL choose 20 pages: 12 random pages, one from each of 12 equal parts
of the book, and the 8 further pages whose text in `full_text.md` is least like the rest of the same book,
at most 3 of them with less text than a tenth of the book's median page (`ODD_SHORT`) as long as there are
others. A book of 20 pages or fewer is taken whole. The random seed is printed and can be given with `--seed`.

#### Scenario: a third of the book is broken
- **GIVEN** a 33-page book whose pages 13-23 carry number codes and whose other pages are correct
- **WHEN** the command runs with any seed
- **THEN** at least one of pages 13-23 is chosen

#### Scenario: a single empty page
- **GIVEN** a 33-page book in which one page that has text in the PDF is empty in `full_text.md`
- **WHEN** the command runs
- **THEN** that page is chosen

#### Scenario: a book with many title and picture pages
- **GIVEN** a 60-page book with 12 pages that hold only a page number, and number codes on page 40 only
- **WHEN** the command runs with any seed
- **THEN** page 40 is chosen

#### Scenario: a sound book (failure case for a gate)
- **GIVEN** a correct book
- **WHEN** the command runs
- **THEN** it still lists 20 pages, prints no judgement about the book and exits 0

**Negative constraints**
- MUST NOT call a page or a book good or bad, and MUST NOT stop a book.
- MUST NOT contain a rule for one kind of broken text.

### Requirement: A book is finished only after its pages were looked at

The agent SHALL compare the image and the text of every chosen page before it reports a book as
finished. A page is good when all running text of the page is there, in reading order, no number
differs, and at most 1 word (for Chinese, 1 character) in 100 is wrong. The result SHALL be stored with
`page_check.py record <book>` in `OUTPUT_DIR/<book>/_page_check.json`: pages looked at, bad pages, pages
redone and how, pages given up, and the hash of `full_text.md`. A record counts only while that hash
matches: a new conversion or `replace` that changes the text makes the book unchecked until pages are
looked at and recorded again. `give-up` updates the hash of a record that still matched before it ran,
because it only removes text. `record` SHALL refuse, with exit code 2, when a page named with `--bad` was
not given up, when fewer than 20 pages (or all, when there are fewer) were looked at, replaced or given up,
and when fewer than 12 of the replaced pages (or all) were looked at in their new text.

#### Scenario: a sound book
- **GIVEN** a book whose 20 chosen pages are good
- **WHEN** the result is recorded
- **THEN** `page_check.py status <book>` prints `checked` and exits 0

#### Scenario: nobody looked
- **GIVEN** a book with no record
- **WHEN** `--batch-dir`, a single-file conversion, `--resplit` or `post_convert.py` handles it
- **THEN** stdout names the book as not checked in one line per run (the first 10 books and a count when
  there are more), and `status` prints `unchecked` and exits 1

#### Scenario: a bad page nobody dealt with (failure case)
- **GIVEN** a book whose page 14 is bad and was not given up
- **WHEN** `record <book> --looked 1-20 --bad 14` runs
- **THEN** nothing is recorded, stdout names page 14 and the exit code is 2

#### Scenario: an EPUB
- **GIVEN** a book converted from an EPUB, which has no pages
- **WHEN** it is converted, and `status` runs
- **THEN** it is not named as not checked, and `status` prints `no pages to check` and exits 0

#### Scenario: the text changed afterwards (failure case)
- **GIVEN** a checked book whose `full_text.md` was then converted again with a different text
- **WHEN** `status` runs
- **THEN** it prints `unchecked`

**Negative constraints**
- MUST NOT accept a record that names no page.
- MUST NOT change the exit code of `--batch-dir`, a single-file conversion or `--resplit`; a book converted without an agent stays
  usable and is named as unchecked.
- The agent MUST NOT read the whole book to check it.

### Requirement: A bad page widens the check

When a looked-at page is bad, the agent SHALL look at further pages until it can name the first and last
page of the damage or knows that the whole book is affected, redo those pages by another route, and look
at redone pages again: 12 of them, or all when there are fewer. It SHALL go on until the pages are good as
defined in "A book is finished only after its pages were looked at"; there is no limit on the number of
rounds. It stops earlier only when every route usable on this computer has been tried, or when two changes
of route in a row made the pages no better. It then keeps the best text it has, gives up the pages that are
still not good ("A page that cannot be read is empty and says so") and names them. When the whole book would
be given up, it SHALL NOT be put into the library; the agent offers the three routes of a scan instead.

#### Scenario: part of the book
- **GIVEN** a book with number codes on pages 13-23 and an OCR engine available
- **WHEN** the agent finishes
- **THEN** the record lists pages 13-23 as redone with the route used, and the other pages of
  `full_text.md` are byte-identical to the first conversion

#### Scenario: no route works (failure case)
- **GIVEN** the same book and no usable OCR engine
- **WHEN** the agent finishes
- **THEN** pages 13-23 are given up, the other 22 pages are in the library, and the report to the user
  names pages 13-23 as unreadable and says what is missing

#### Scenario: a fourth route is the one that works
- **GIVEN** a book whose pages got better with each of three routes and are still not good, and a fourth
  route that has not been tried
- **WHEN** the agent decides what to do next
- **THEN** it tries the fourth route

**Negative constraints**
- MUST NOT report the book as fully readable while a page is listed as given up.
- MUST NOT relax what counts as a good page to finish.

### Requirement: Single pages of a converted book can be replaced

`page_check.py replace <book> --pages <list> --from <file.md>` SHALL put the k-th page of the file in
place of the k-th listed page of `full_text.md`, keep every `<!-- page N -->` marker, note the route
given with `--how` in a comment on each replaced page, and split the chapters again.

#### Scenario: eleven pages
- **GIVEN** a file with 11 pages and `--pages 13-23`
- **WHEN** the command runs
- **THEN** pages 13-23 hold the new text, every other page is byte-identical, and the exit code is 0

#### Scenario: the count is off (failure case)
- **GIVEN** a file with 10 pages and `--pages 13-23`
- **WHEN** the command runs
- **THEN** nothing is written, stdout names both counts and the exit code is 2

#### Scenario: the file is numbered for other pages (failure case)
- **GIVEN** a file whose markers are pages 13, 14 and 16, and `--pages 13-15`
- **WHEN** the command runs
- **THEN** nothing is written and the exit code is 2 (markers count from 1, or are the listed pages)

**Negative constraints**
- MUST NOT touch a page that is not listed.

### Requirement: A page that cannot be read is empty and says so

`page_check.py give-up <book> --pages <list>` SHALL replace the text of each listed page with
`<!-- ⚠️ page N could not be read; see the PDF -->`, split the chapters again, and add the pages to the
book's record. A book without a record, or with one that no longer matches, stays unchecked.

#### Scenario: search does not hit junk
- **GIVEN** a book with a current record whose pages 13-23 hold number codes
- **WHEN** `give-up --pages 13-23` runs
- **THEN** none of the codes is left in `full_text.md` or the chapter files, the 11 comments are there,
  and `status` prints `checked, 11 pages unreadable`

#### Scenario: a page outside the book (failure case)
- **GIVEN** a 33-page book
- **WHEN** `give-up --pages 40` runs
- **THEN** nothing is written and the exit code is 2

**Negative constraints**
- MUST NOT remove a page marker.

### Requirement: One sentence puts a book into the library

The `textbook-to-md` skill and `AGENTS.md` SHALL let an agent that is given one PDF and a sentence such
as "把這本書轉成你能讀的，收進書庫" convert it, check it, redo what is bad, write it into `CORPUS_DIR` and
report, asking only what the negative constraints below allow. The report SHALL state in the user's language: number
of pages, how many were looked at, pages in doubt or unreadable, that the looked-at pages were sent to
the model provider, and one example of how to ask the book a question.

#### Scenario: a sound PDF
- **GIVEN** a fresh agent, the sentence and a born-digital PDF
- **WHEN** it finishes
- **THEN** `CORPUS_DIR/<book>/_manifest.json` exists, `page_check.py status` prints `checked`, and the
  report contains all five statements

#### Scenario: the agent may not look at images (failure case)
- **GIVEN** the same on a computer whose rules forbid the agent to read page images
- **WHEN** it finishes
- **THEN** `CORPUS_DIR/<book>/_manifest.json` exists, `page_check.py status` prints `unchecked`, and the report
  begins by saying that nobody has compared the text with the pages and what would have to be allowed

#### Scenario: a broken old text layer
- **GIVEN** the same with a PDF whose text layer is number codes, and an OCR engine available
- **WHEN** it finishes
- **THEN** the text in `CORPUS_DIR` is what is printed on the pages, and the report says that the
  old text layer was not used

#### Scenario: a scan on a computer without a graphics card (failure case)
- **GIVEN** the same with a scan and no OCR engine
- **WHEN** the agent has looked at the PDF
- **THEN** it says that the book is a scan and offers, in this order, a PDF with selectable text, local
  OCR on the processor with the expected time for this page count, and reading by the model with the
  expected cost, and waits for the answer

**Negative constraints**
- MUST NOT ask about anything but these three: which route to take for a scan, permission to install an OCR
  engine, and the cost of going over 60 pages.
- MUST NOT send more than 60 pages of one book to a model without the user agreeing to the stated cost.
- The documents MUST NOT prescribe which redo route fits which kind of damage; they list the tools.

## MODIFIED Requirements

### Requirement: Silent extraction failure is detected, not trusted

A text layer SHALL NOT be taken as correct because it exists or because it is made of ordinary
characters. The decision that a book is readable comes from looking at its pages ("A book is finished
only after its pages were looked at"). Two cheap checks choose the first route in `--batch-dir`: fewer
than 100 characters on the first 5 pages together (`SCAN`), and less than half ordinary characters on 5
sampled pages (`FITZ-FAIL`).

#### Scenario: Book with broken font encoding is routed to OCR
- **GIVEN** a PDF whose text layer decodes to private-use characters throughout
- **WHEN** the book is converted during a `--batch-dir` run
- **THEN** the book is routed to the OCR ladder rather than written out as extracted text

#### Scenario: A wrong layer of ordinary characters
- **GIVEN** a PDF whose text layer is number codes on every page
- **WHEN** the book is converted during a `--batch-dir` run
- **THEN** both checks pass, the text is written, and the run names the book as not checked

#### Scenario: The automatic route is per book
- **GIVEN** a book in which only some pages are broken
- **WHEN** `--batch-dir` routes it
- **THEN** the entire file takes one route; single pages change only through `page_check.py replace`

**Negative constraints**
- `--batch-dir` MUST NOT write the extracted text of a book that trips one of the two checks.
- Documentation MUST NOT say that passing the two checks means that the text is right.
- Documentation MUST NOT say that the converter mixes engines page by page on its own.

### Requirement: OCR is a ladder with the frontier model last

The system SHALL attempt OCR engines in a fixed order of increasing cost: Surya → PaddleOCR-VL → local
vision model → frontier vision as a last resort, and SHALL treat every engine below the first as
optional. OCR output with more than `OCR_EMPTY_PAGE_MAX` (0.35) empty pages, or fewer than
`OCR_MIN_CHARS_PER_PAGE` (200) characters per page on average, is refused. Looking at pages to check them
is not a rung of this ladder.

#### Scenario: No OCR engine is configured
- **GIVEN** `SURYA_VENV_PY` and `SURYA_ADAPTER` are unset
- **WHEN** a book trips one of the two routing checks
- **THEN** the step is skipped with a reported reason and the run does not crash

#### Scenario: A different engine is plugged in
- **GIVEN** a script conforming to the adapter interface in `docs/surya-adapter.md`
- **WHEN** `SURYA_ADAPTER` points at it
- **THEN** it is used for that ladder rung with no change to `converter/convert.py`

#### Scenario: OCR output is nearly empty (failure case)
- **GIVEN** an OCR run that returns 25 characters per page on average
- **WHEN** `--batch-dir` receives it
- **THEN** the book is reported as an error, is not marked completed, and the exit code is 1

**Negative constraints**
- The system MUST NOT use tesseract at any rung.
- Frontier vision MUST NOT produce page text without the lower rungs having been attempted or
  explicitly unavailable.
