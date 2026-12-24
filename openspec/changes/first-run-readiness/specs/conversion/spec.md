## ADDED Requirements

### Requirement: An unusable input is named in one line

For a missing file, a folder given as a file, a type other than PDF or EPUB, a PDF that cannot be
opened, a password-protected PDF and a PDF without pages, the converter SHALL print one line, in
Chinese and English, naming the problem and the next step, and exit 1.

#### Scenario: Password-protected PDF
- **GIVEN** a PDF that needs a password
- **WHEN** it is converted
- **THEN** stdout contains `有密碼保護` and `password-protected`, no traceback, and the exit code is 1

#### Scenario: Incomplete download
- **GIVEN** the sample PDF cut to half its size, or a web page saved as `.pdf`
- **WHEN** it is converted
- **THEN** stdout contains `沒下載完整`, no `[SCAN]`, no traceback, and the exit code is 1

#### Scenario: Cut-off download that still shows its page count
- **GIVEN** a PDF cut off so that fitz repairs it and counts its pages, while a page object or a
  page's content stream is gone, and the file would not be sent to OCR (no engine is set up, or
  the file's text layer is readable and `--force-surya` is not given)
- **WHEN** it is converted
- **THEN** stdout contains `沒下載完整`, no traceback, and the exit code is 1

#### Scenario: Cut-off file that is sent to OCR (failure case)
- **GIVEN** the same file, an OCR engine set up, and `--force-surya`
- **WHEN** `--batch-dir` runs
- **THEN** the file is handed to OCR, not called damaged

#### Scenario: Repaired file with a real blank page (failure case)
- **GIVEN** a complete PDF with a wrong `startxref` offset and a page without `/Contents`
- **WHEN** it is converted
- **THEN** it is converted, not called damaged

#### Scenario: Missing folder (failure case)
- **GIVEN** `--batch-dir nothere` and no such folder
- **THEN** stdout contains `找不到資料夾` and the exit code is 2

#### Scenario: Word file among the books
- **GIVEN** a `--batch-dir` folder that holds `handout.docx`
- **THEN** stdout names `handout.docx` and says to save it as PDF

**Negative constraints**
- MUST NOT describe a locked or damaged PDF as a scan that needs OCR.

### Requirement: One unusable book does not stop a batch

`--batch-dir` SHALL convert the remaining books after a scanned (without OCR), locked or damaged
one, and exit 1.

#### Scenario: Scan first, good book second
- **GIVEN** a new output folder, and a source folder with a scan, a locked PDF and the sample
- **WHEN** `--batch-dir` runs
- **THEN** the sample's `full_text.md` exists and the exit code is 1

#### Scenario: A book fails while it is converted (failure case)
- **GIVEN** a book whose conversion raises an error, such as an EPUB without pandoc
- **WHEN** `--batch-dir` runs
- **THEN** the exit code is 1; a table warning alone leaves it 0

#### Scenario: OCR stops part-way (failure case)
- **GIVEN** a scanned book and an OCR engine that fails while reading it
- **WHEN** `--batch-dir` runs twice
- **THEN** both runs try the book and it is not recorded as completed

#### Scenario: Failure after the full text was written
- **GIVEN** a book whose chapter split fails after `full_text.md` was written
- **WHEN** `--batch-dir` runs again
- **THEN** the book is converted again, not skipped because `full_text.md` is newer than the PDF

**Negative constraints**
- A book that failed MUST NOT be recorded as completed.

### Requirement: An empty result is not reported as a plain success

When a single converted PDF has almost no text (the scan test of `--batch-dir`), the converter SHALL
print a `[WARN]` line saying that the file looks like a scan.

#### Scenario: Scanned PDF, single-file mode
- **GIVEN** a PDF of page images without text
- **WHEN** it is converted on its own
- **THEN** stdout contains `[WARN]` and `掃描檔`

## MODIFIED Requirements

### Requirement: Run-in glossary entries can be rejoined on the text-layer path (opt-in)

With `T2N_RUNIN_PAIRS=1` or `--glossary-pairs`, a born-digital (fitz text-layer) page that column
sort declined SHALL have each stream-separated run-in term/definition pair emitted as one paragraph,
`**<term>** <definition>`, with entries separated by a blank line. With neither, output SHALL be
byte-identical to 0.8.1.

A pair is two upright lines on one baseline (within `RUNIN_BASELINE_TOL` = 1.5 pt): the term,
every inked span bold (font flag bit 4, or `bold|black|heavy|semibold|demi` in the font name),
and the definition, whose first inked span is not bold, starting between −1 pt and
`RUNIN_MAX_GAP_FRAC` (0.04) of the page width right of the term's end. A pair is rejected when
another line starts within that same gap right of the definition (a third cell on the row), or
when two terms claim the same definition. A pair is stream-separated when the definition is not
the line immediately after the term in content-stream order. A page is rewritten only when it
holds at least `RUNIN_MIN_PAIRS` (3) stream-separated pairs.

The definition carries its first line plus the following lines of its fitz block, up to the next
term or definition line. A line above the first entry that the stream stores after it, set at least
`RUNIN_HEADING_MIN_RATIO` (1.2) times as large as the terms, is emitted before the first entry.
Every other line keeps content-stream order.

#### Scenario: terms-then-definitions stream (OpenStax Key Terms)
- **GIVEN** the bundled sample `OpenStax_Anatomy-and-Physiology-Ch1_1e_2013.pdf`, whose Key Terms
  pages 28–30 store all terms before all definitions, `T2N_RUNIN_PAIRS=1`
- **WHEN** it is converted
- **THEN** pages 28–30 hold 70 entries in the form `**<term>** <definition>`, e.g.
  `**anatomy** science that studies the form and composition`, and no other page changes

#### Scenario: heading stored after the terms
- **GIVEN** the same sample and `--glossary-pairs`
- **THEN** `KEY TERMS` comes before `**abdominopelvic cavity**`, and the chapter file before the
  glossary holds no entry

#### Scenario: a multi-line definition
- **GIVEN** a definition that wraps to a hanging indent within its fitz block
- **THEN** the wrapped lines are inside the entry's paragraph, before the next blank line

#### Scenario: stream already in reading order (failure case: nothing to fix)
- **GIVEN** a glossary whose stream interleaves term, definition, term, definition
- **THEN** the page output is byte-identical to the flag unset

#### Scenario: fewer than three separated pairs (failure case)
- **GIVEN** a page with two stream-separated pairs
- **THEN** the page output is byte-identical to the flag unset

#### Scenario: figure panel letters beside their labels (failure case)
- **GIVEN** panel letters and labels in the same, non-bold weight, letters first in the stream
- **THEN** nothing is paired and the page is unchanged

#### Scenario: table rows (failure case)
- **GIVEN** rows `bold label | value | value` with 12 pt column gaps, stored column by column
- **THEN** nothing is paired and the page is unchanged

#### Scenario: rotated text on a rewritten page
- **GIVEN** a rewritten glossary page that also carries a rotated margin line
- **THEN** the rotated line is still in the page output

#### Scenario: off by default
- **GIVEN** `T2N_RUNIN_PAIRS` unset
- **THEN** every page's text equals 0.8.1's (`render_page_text()` of 0.8.1 and of this change
  agree on every page of the measured books)

#### Negative constraints
- MUST NOT run on pages that `column_sorted_text()` reordered (two-column pages keep the column
  sort's output exactly).
- MUST NOT change OCR routing, the OCR path, or anything in table extraction or table gating
  (`T2N_TABLE_*`, figure QC).
- MUST NOT drop or duplicate a line: every line of the page appears exactly once.
- MUST NOT become default-ON without a corpus measurement showing corrections only.
