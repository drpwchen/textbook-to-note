# Delta: conversion

## ADDED Requirements

### Requirement: Pages that look like patient data are named before anything is sent

`converter/patient_check.py <pdf>` SHALL read the text of every page on this computer and name the pages that hold a chart
number, an ID number, a date-of-birth field, a name field or a phone number, and the pages it cannot check because they hold
fewer than 20 characters and are not blank. `--text FILE` adds page-marked text of the same PDF from a local OCR
engine. For the named pages it writes thumbnails with `look_yourself.html` to `OUTPUT_DIR/_patient_check/<name>/`, for the user.
Exit code: 0 nothing found, 1 something found or not checked, 2 not done.

#### Scenario: a record between the pages
- **GIVEN** a 12-page PDF with a chart number on page 2 and an ID number on page 3
- **WHEN** the check runs
- **THEN** stdout names page 2 as `chart number` and page 3 as `ID number`, and the exit code is 1

#### Scenario: a scan
- **GIVEN** a PDF whose page 9 is a picture without text
- **WHEN** the check runs without `--text`
- **THEN** page 9 is listed as not checked and the exit code is 1

#### Scenario: nothing found
- **GIVEN** the bundled sample chapter
- **WHEN** the check runs
- **THEN** stdout says `nothing found` and that the check always misses some, and the exit code is 0

#### Scenario: the file cannot be opened (failure case)
- **GIVEN** a path without a file
- **WHEN** the check runs
- **THEN** the reason is printed in one line and the exit code is 2

**Negative constraints**
- MUST NOT print any of the text it found, call a model or use the network.
- MUST NOT say, and no document may say, that a file without findings is free of patient data.
- The agent MUST NOT open the thumbnails.

### Requirement: The user learns what this computer can do

`converter/pc_check.py` SHALL print one of three ways: `gpu` (a graphics card with 7.5 GB or more, 15 GB of memory, 30 GB of
free disk), `cpu-text` (7.5 GB of memory, 4 threads, 2 GB of free disk; text only) or `online`. With `--pages N` it adds the time measured
on other computers. `--try <pdf>` SHALL read 3 pages of the book with the configured OCR engine and work out the time for the
whole book, the start of the engine counted once per batch of pages.

#### Scenario: a laptop without a graphics card
- **GIVEN** no NVIDIA card, 7.8 GB of memory, 4 threads and 100 GB of free disk
- **WHEN** the check runs
- **THEN** the way is `cpu-text` and stdout says that tables fall apart

#### Scenario: a Mac
- **GIVEN** a Mac
- **WHEN** the check runs with `--pages 600`
- **THEN** no time is given, and stdout says that it was never measured on a Mac

#### Scenario: no engine to try (failure case)
- **GIVEN** `SURYA_VENV_PY` and `SURYA_ADAPTER` are unset
- **WHEN** `--try` runs
- **THEN** stdout names what is missing and the exit code is 2

**Negative constraints**
- MUST NOT install anything or use the network.

### Requirement: Every page is looked at once, after one question

`page_check.py look <book>` SHALL hand out nothing until the user has answered: its first call prints the findings of the
patient check, the cost of looking at every page and of typing out 3 in 10 or all of them, and the estimated share of a weekly
limit, and exits 3. `--user-agreed` starts it; when pages were named by the patient check, `--hold LIST` (these are not
sent) or `--no-patient-data` (the user looked at them) is needed as well. The answer holds for the rest of this
conversion of the book, also for `retype`, and the 60-image stop of `pages` no longer applies.

#### Scenario: the first call
- **GIVEN** a converted 12-page book
- **WHEN** `look <book>` runs
- **THEN** no image is written, stdout holds the cost in US$ and the word `ESTIMATE` for the weekly share, and the exit code is 3

#### Scenario: agreed to the cost, but not about page 3
- **GIVEN** a book whose page 3 was named by the patient check
- **WHEN** `look <book> --user-agreed` runs
- **THEN** no image is written and the exit code is 3

#### Scenario: held pages (failure case)
- **GIVEN** a book with `--hold 3`
- **WHEN** `look`, `pages --pages 3` or `retype --pages 3` runs
- **THEN** page 3 is never written as an image, `pages` and `retype` exit with 2, and the final status counts it as not sent and not compared

**Negative constraints**
- The agent MUST NOT pass `--user-agreed` or `--no-patient-data` unless the user said so.
- A held page MUST stay held after the book is converted again.

### Requirement: Pages are handed out in small folders, with the instruction on every page

`look` SHALL write folders of at most 5 pages (`LOOK_PAGES`): the page image, and a text file that holds the full instruction and
the page's text without the converter's comments. The model writes one answer file per page. The instruction is the measured
one and says that a table which has fallen apart is an error. Each further call takes the answers that are there and hands out what is missing.
Images SHALL have a long edge of 2,576 px, less where more than 4,784 patches of 28 px would result.

#### Scenario: interrupted
- **GIVEN** two folders waiting, one of them answered
- **WHEN** `look` runs again
- **THEN** the answered folder is gone, the other one waits unchanged, and the next pages are handed out

#### Scenario: an unreadable answer (failure case)
- **GIVEN** an answer file that holds no JSON object with a verdict `ok` or `redo`
- **WHEN** `look` runs
- **THEN** the file is named and that page waits again

#### Scenario: nothing to compare
- **GIVEN** a page without text in the book
- **WHEN** `look` runs
- **THEN** it is not handed out: a page without print, also the scan of white paper, counts as good, any other as wrong; a redone page that
  is still empty although something is printed on it is handed out. Scans taken for blank are named by `status` and do not count as looked at

**Negative constraints**
- MUST NOT hand out more than 5 pages to look at, or 10 to type out, in one folder.
- MUST NOT count an answer for a text that has changed since.

### Requirement: Only wrong pages are done again, and then looked at again

Pages called wrong SHALL be redone with a local engine and `replace`, or with `retype`, which writes folders of at most 10
page images (`TYPE_PAGES`), takes the finished `new.md` and puts its pages into the book. `look` then hands out the redone pages once more. The
book is checked when every page that is not held or given up was looked at and every wrong page was redone or settled.
`settle --as good|doubt` stores what somebody decided who compared the page.

#### Scenario: two wrong pages
- **GIVEN** a 12-page book in which `look` found pages 7 and 8 wrong
- **WHEN** they are typed out and `look` runs again
- **THEN** only pages 7 and 8 are handed out, and all other pages of `full_text.md` are byte-identical

#### Scenario: wrong again (failure case)
- **GIVEN** a redone page that is called wrong again
- **WHEN** `look` finishes
- **THEN** the book is `checked, 1 pages in doubt`, and the page is listed with what was seen on it

#### Scenario: nobody redid them (failure case)
- **GIVEN** every page looked at and page 7 wrong
- **WHEN** `look`, `status` or `record` runs
- **THEN** the book stays unchecked

**Negative constraints**
- MUST NOT put a late result over a page that was replaced, given up or settled in the meantime.
- MUST NOT redo a page over and over on its own: after one round a page is in doubt and is named.

### Requirement: New text for a page is tested for two things a model does not notice

When a page is replaced, the script SHALL name it if its new text has less than 0.7 (`SHORTER`) of the characters it had before (from
300 characters on), and if it has text although the page carries no print. Named pages stay in doubt until they are settled as good
or replaced by a text that passes.

#### Scenario: a column is missing
- **GIVEN** a page of 3,000 characters
- **WHEN** it is replaced by a text of 900
- **THEN** stdout and `status` name the page as much shorter than before

#### Scenario: invented text (failure case)
- **GIVEN** a blank page
- **WHEN** it is replaced by a paragraph
- **THEN** stdout names the page as text on a page without print

**Negative constraints**
- MUST NOT refuse the new text for either reason: old garbage can be longer than the right text.

### Requirement: Estimates are called estimates

Every place that gives a share of a subscription's weekly limit SHALL call it an estimate that the provider does not publish.
Prices SHALL carry the month they were read.

#### Scenario: the first call of `look`
- **GIVEN** a converted book
- **WHEN** the cost is printed
- **THEN** the lines with percentages stand under the word `ESTIMATE`, and the prices name December 2026

**Negative constraints**
- MUST NOT state the share as a measured or official number.

## MODIFIED Requirements

### Requirement: OCR is a ladder with the frontier model last

`--batch-dir` SHALL use only the OCR engine configured on this computer and SHALL treat every engine as optional: Surya is the
default, PaddleOCR-VL and RapidOCR take the same place. OCR output with more than `OCR_EMPTY_PAGE_MAX` (0.35) empty pages, or fewer
than `OCR_MIN_CHARS_PER_PAGE` (200) characters per page on average, is refused. Outside `--batch-dir`, typing out pages online is a
route of its own that the user chooses, knowing the cost: at once when in a hurry, otherwise next to the time this computer needs.
Looking at pages to check them is not a rung of this ladder.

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
- No page may be typed out by an online model before the user agreed to the stated cost.

### Requirement: A page can be put next to its text

`converter/page_check.py pages <book>` SHALL write, for each chosen page, the page rendered from the
source PDF as a PNG (long edge 2,576 px, less where more than 4,784 patches of 28 px would result) and the text that `full_text.md` holds for that page, and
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
`--user-agreed` is given or the user has agreed to the look at every page (`look --user-agreed`).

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

### Requirement: One sentence puts a book into the library

The `textbook-to-md` skill and `AGENTS.md` SHALL let an agent that is given one PDF and a sentence such
as "把這本書轉成你能讀的，收進書庫" check it for patient data, convert it, ask how to go on, have every page looked at, redo what is wrong, write it into
`CORPUS_DIR` and report. The report SHALL state in the user's language: number of pages, how many were looked at, which were redone and
how, pages in doubt, unreadable or held back, what was sent to the model provider, what it cost by the printed estimate, and one example of how to ask the book a question.

#### Scenario: a sound PDF
- **GIVEN** a fresh agent, the sentence, a born-digital PDF and a user who agrees
- **WHEN** it finishes
- **THEN** `CORPUS_DIR/<book>/_manifest.json` exists, `page_check.py status` prints `checked`, and the
  report contains all of these statements

#### Scenario: the user does not want pages sent
- **GIVEN** the same and a user who says no
- **WHEN** it finishes
- **THEN** no page image was opened, the book is in the library, `status` prints `unchecked`, and the report begins by saying that
  nobody has compared the text with the pages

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
- **GIVEN** the same with a scan, no OCR engine and a user who is not in a hurry
- **WHEN** the agent has looked at the PDF
- **THEN** it offers a PDF with selectable text, local OCR on the processor with the expected time for this page count and the warning about tables, and
  typing out online with the expected cost, and waits for the answer

**Negative constraints**
- MUST NOT ask about anything but these: pages that may hold patient data, whether it is urgent, which route to take, permission to install an OCR
  engine, and the cost of sending pages.
- MUST NOT show any page to a model before the patient check has run and the user has agreed.
- The documents MUST NOT prescribe which local redo route fits which kind of damage; they list the tools.
