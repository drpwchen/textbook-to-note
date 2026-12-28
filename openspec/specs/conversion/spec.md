# conversion — PDF/EPUB → markdown

## Purpose

Turn a book the user owns into greppable markdown with page markers, preserving reading
order and detecting the cases where extraction *looks* fine but silently lost content.
Entry point: `converter/convert.py`. Target cost: zero LLM tokens.

## Requirements

### Requirement: Local text extraction is the default path

The system SHALL extract text from born-digital PDFs using PyMuPDF locally, without calling
any network service or language model.

#### Scenario: Born-digital PDF converts offline
- **GIVEN** a PDF with a usable native text layer
- **WHEN** `converter/convert.py` runs against it with no OCR environment configured
- **THEN** markdown is written under `OUTPUT_DIR` and no network request is made

#### Scenario: CPU-only machine is a supported end state
- **GIVEN** a machine with no GPU, no ollama, and no Surya venv
- **WHEN** conversion runs on a born-digital PDF
- **THEN** conversion completes and the absence of a GPU is not reported as an error

#### Scenario: Source PDFs are never modified
- **GIVEN** any conversion run
- **WHEN** the run finishes, whether it succeeded or failed
- **THEN** the source file under `BOOKS_DIR` is byte-identical to before the run

**Negative constraints**
- The converter MUST NOT write to, move, or delete anything inside `BOOKS_DIR` other than
  its own bookkeeping files (`books.json`, `already_converted.json`).
- The converter MUST NOT send page images or page text to a remote API on the default path.

### Requirement: Chapter detection never writes to the input PDF

The system SHALL treat every input PDF as read-only in every mode (`--batch-dir`, `--batch`,
single file), including after a chapter split that found chapters in a PDF without bookmarks.
There is no flag that enables writing to it.

#### Scenario: Bookmark-less PDF split by pattern detection
- **GIVEN** a PDF with 0 bookmarks whose text yields ≥2 chapters via `detect_chapters()`
- **WHEN** `--batch-dir` converts it (fitz path)
- **THEN** the PDF's sha256, size and mtime are identical before and after the run, and
  `fitz.open(pdf).get_toc()` still returns `[]`

#### Scenario: Same on the OCR path
- **GIVEN** a scan-only PDF with 0 bookmarks routed to Surya, whose OCR text yields ≥2 chapters
- **WHEN** `--batch-dir` converts it
- **THEN** the PDF's sha256, size and mtime are identical before and after the run

#### Scenario: Split output unaffected
- **GIVEN** any PDF converted by v0.7.3 and by this version with the same env
- **WHEN** both outputs are compared
- **THEN** `full_text.md` and every chapter file are byte-identical

#### Scenario: Read-only PDF
- **GIVEN** a PDF with the filesystem read-only attribute set and 0 bookmarks
- **WHEN** `--batch-dir` converts it
- **THEN** conversion completes with no PDF write attempted and no warning about it

**Negative constraints**
- The converter MUST NOT write to the input PDF's path by any means (`save`/`saveIncr` targeting
  it, `set_toc` followed by a save, opening it for writing). Saving a repaired copy to a
  separate temp path (the pdfplumber 0-page repair, `convert.py` ~:1115) remains allowed.
- No `T2N_*` variable or CLI flag MAY re-enable the write-back.
- Documentation MUST NOT claim the converter adds bookmarks to source PDFs.

### Requirement: Bookmarks that share a split line produce one chapter file

When splitting by PDF bookmarks, the system SHALL collapse level-1/2 bookmarks that resolve to
the same `<!-- page N -->` line into a single split point, and SHALL NOT write a chapter file
for the collapsed bookmarks. Survivors keep their original sequence number (`idx + 1` over the
uncollapsed list), so gaps in `chNN` are expected. Default ON; `T2N_SPLIT_SAME_PAGE_MERGE=0`
disables it.

#### Scenario: Part and chapter bookmark on the same page
- **GIVEN** a PDF whose bookmarks are `[1, "Part I", 12]`, `[2, "Chapter 1 Gait", 12]`,
  `[2, "Chapter 2 Balance", 30]` (plus ≥1 more so `get_pdf_bookmarks` returns them) and a
  `full_text.md` with markers for pages 12 and 30
- **WHEN** the book is split with no `T2N_*` variables set
- **THEN** `ch01_Part_I.md` does not exist, `ch02_Chapter_1_Gait.md` starts at the page-12
  marker and ends before the page-30 marker, and `ch03_Chapter_2_Balance.md` exists

#### Scenario: No empty chapter file is written
- **GIVEN** any book split by bookmarks with the behaviour on, whose level-1/2 bookmark pages
  never decrease (out-of-order bookmarks are out of scope, see the negative constraints)
- **WHEN** the split finishes
- **THEN** every written `ch*.md` has a size > 0 bytes **and** at least 1 non-whitespace
  character outside `<!-- page N -->` lines

#### Scenario: Kill switch restores prior output
- **GIVEN** the same PDF and `full_text.md`, and `T2N_SPLIT_SAME_PAGE_MERGE=0`
- **WHEN** the book is split
- **THEN** the set of file names and every file's bytes equal the v0.7.3 output, including the
  0-byte `ch01_Part_I.md`

#### Scenario: Every bookmark resolves to one page (broken bookmarks)
- **GIVEN** a PDF with 235 level-1/2 bookmarks that all resolve to page 1 (Lanken 2e shape)
- **WHEN** the book is split
- **THEN** the bookmark split is still used (the `< 2` check counts bookmarks before
  collapsing, as today), `ch00_Front_Matter.md` and `ch235_<last title>.md` are written with the
  same bytes as v0.7.3, and no other `ch*.md` is written

**Negative constraints**
- Files that are non-empty today MUST keep their exact file name and bytes; no file is renamed
  or renumbered. Sole exception: a file with 0 non-whitespace characters outside
  `<!-- page N -->` lines is not written.
- The system MUST NOT move any text between files; collapsing only removes empty files.
- The system MUST NOT switch a book from the bookmark split to pattern detection because of
  collapsing.
- The system MUST NOT change behaviour for bookmarks whose page is lower than the previous
  bookmark's page (out of scope; a separate future change).
- `full_text.md` MUST NOT change.

### Requirement: A bookmark split cuts at the chapter's heading line, not at the top of its page

When splitting by PDF bookmarks, for a level-1/2 bookmark whose title is found as a line of its
own page (see below), the system SHALL start that chapter's file at the heading line and SHALL
leave the non-blank lines above the heading on that page at the end of the previous file.
The new file SHALL begin with a copy of the page's `<!-- page N -->` marker line, followed by
the heading line. The previous file keeps its original marker for page N. Default ON;
`T2N_SPLIT_AT_HEADING=0` disables it.

"Found" means: within the lines of page N (after its marker, before the next marker), the
**first** line whose normalised text (`split_manifest._heading_key`) equals the normalised
bookmark title, or equals it when 2 or 3 consecutive non-blank lines are joined by a space; the
normalised title has ≥ 4 characters (spaces ignored). Directly above the match, lines that are
only a chapter label belong to the heading and move with it: `Chapter 5`, `PART II`, `Unit 3`,
a letter-spaced `C H A P T E R 105`, or a bare number equal to the chapter number the bookmark
title carries. Any other bare number (a printed page number) does not.

The cut applies only when all of these hold; otherwise the file starts at the page marker, as
before:
1. The bookmark's page is strictly greater than the previous level-1/2 bookmark's page and
   strictly less than the next one's. Bookmarks that share one page form a run: every member's
   title must be found on that page in increasing line order, and the whole run starts at its
   first member's heading. The files written do not change (a run still writes only its last
   bookmark, `T2N_SPLIT_SAME_PAGE_MERGE`). With `T2N_SPLIT_SAME_PAGE_MERGE=0` a run is not cut.
2. At least one line between the marker and the heading (after moving the label lines) is
   non-blank and is not only a printed page number (`523`, `xxi`).
3. The text the cut would append to is real: if the previous file has no text besides page
   markers today (so is not written), nothing is cut. A cut never brings a file into existence.

#### Scenario: Previous chapter's last sentence runs onto the new chapter's page
- **GIVEN** `full_text.md` with `<!-- page 18 -->` holding "…beginning up to 2 cm below the
  ramus" and `<!-- page 19 -->` holding "of the mandible and arcing upward.", a blank line,
  "FACIAL MUSCLES", then body; bookmarks `[1, "Facial Nerve", 3]`, `[1, "Facial Muscles", 19]`,
  `[1, "Conclusion", 30]`
- **WHEN** the book is split with no `T2N_*` variables set
- **THEN** the file for "Facial Nerve" ends with the line "of the mandible and arcing upward.",
  the file for "Facial Muscles" is `<!-- page 19 -->` followed directly by "FACIAL MUSCLES",
  and the sentence appears in no other line of any file

#### Scenario: Pages and manifest after the cut
- **GIVEN** the split of the scenario above, resplit with a manifest
- **WHEN** the manifest is written and `split_manifest.py --validate` runs
- **THEN** the "Facial Nerve" entry has `pdf_page_end` 19, the "Facial Muscles" entry has
  `pdf_page_start` 19, and the book passes with no `page_overlap` error

#### Scenario: Heading is the first line of its page
- **GIVEN** a chapter whose heading line is the first non-blank line after its marker, or the
  only lines above it are a chapter label or a bare page number
- **WHEN** the book is split
- **THEN** every file's bytes equal the page-top split (no marker is duplicated)

#### Scenario: Chapter label above the heading
- **GIVEN** page 19 holds "of the mandible.", a blank line, "Chapter 5", "FACIAL MUSCLES"
- **WHEN** the book is split
- **THEN** the new file is the marker, "Chapter 5", "FACIAL MUSCLES"; "of the mandible." stays in
  the previous file

#### Scenario: Title not found on its page
- **GIVEN** a bookmark title that equals no line of its page (page text that never prints that
  title, an OCR variant, an image-only heading), or a title shorter than 4 characters
- **WHEN** the book is split
- **THEN** that chapter starts at its page marker, byte-identical to the page-top split, and
  no error is raised

#### Scenario: Heading broken mid-word by the extractor
- **GIVEN** page 19 holds "RE HABILITATION OF THE FACIAL" / "PARALYSIS PATIENT" and, below it, a body
  line "Rehabilitation of the facial paralysis patient"; the bookmark title is "Rehabilitation of
  the Facial Paralysis Patient"
- **THEN** the cut is at the broken heading (spaces are not compared), so the heading is not left
  in the previous file

#### Scenario: Title printed twice on the page
- **GIVEN** the title's text is equal to two lines of its page
- **THEN** the cut is at the first of them; the text after it stays in the chapter

#### Scenario: Two bookmarks on one page
- **GIVEN** bookmarks `[1, "Part I", 12]` and `[2, "Chapter 1 Gait", 12]`, page 12 holding a
  tail sentence, then "Part I", then "Chapter 1 Gait"
- **WHEN** the book is split
- **THEN** the same files are written as before (no `ch01_Part_I.md`), the Gait file starts at
  the marker followed by "Part I" — i.e. at the run's first heading — and the tail sentence
  stays in the previous file

#### Scenario: Previous file would not exist
- **GIVEN** the previous bookmark's file holds only page markers (not written today)
- **THEN** no cut is made and no file appears that the page-top split does not write

#### Scenario: Neighbour pages not increasing
- **GIVEN** a bookmark whose page is not greater than the previous bookmark's, or not less than
  the next one's
- **THEN** that chapter keeps the page-top split

#### Scenario: Kill switch
- **GIVEN** the same inputs as the first scenario and `T2N_SPLIT_AT_HEADING=0`
- **WHEN** the book is split
- **THEN** the set of file names and every file's bytes equal the page-top split

**Negative constraints**
- File names, `chNN` numbering and the set of written files MUST NOT change.
- No line is removed or reordered: with the one duplicated marker line per cut removed, joining
  the files in order with `\n` gives the same text as the page-top split.
- A heading is never located by similarity, only by exact normalised equality.
- `full_text.md`, `_split_config.json` semantics and `T2N_SPLIT_SAME_PAGE_MERGE` MUST NOT change.
- `--resplit`'s reconstruction of `full_text.md` from the chapter files (drops the copied marker)
  and the manifest's `sections` mapping (prefers the file whose title matches when two files
  share a page) MUST give the same answer as for the page-top split.

### Requirement: Re-conversion removes the book's own stale split files before splitting

When `--batch-dir` re-converts a PDF or EPUB whose output directory already exists (`--force` or
the source being newer than `full_text.md`), the system SHALL,
after `full_text.md` has been written successfully and before the chapter split writes, remove
from that book's output directory every file whose name matches the converter's split naming:

- `^ch\d{2,}[a-z]?(_[A-Za-z0-9_]*)?\.md$` (bookmark / pattern / EPUB split, incl.
  `ch00_Front_Matter.md`; the optional letter covers EPUB `Chapter 12a` → `ch12a_*.md`)
- `^pages_\d{4}-\d{4}\.md$` (`_force_split`)

Removal is a direct delete (`os.remove`); the run log prints the removed file names, one line
per book. Default ON; `T2N_CLEAR_STALE_CHAPTERS=0` disables it.

#### Scenario: A chapter the new split no longer produces disappears
- **GIVEN** `OUTPUT_BASE/BookA/` holds `full_text.md`, `ch01_Part_I.md` (0 bytes),
  `ch02_Gait.md`, and the new split produces only `ch02_Gait.md`
- **WHEN** `--batch-dir --force` re-converts `BookA.pdf`
- **THEN** `OUTPUT_BASE/BookA/ch01_Part_I.md` does not exist and `ch02_Gait.md` has the new bytes

#### Scenario: Source-newer re-conversion and EPUB clear too
- **GIVEN** a stale `ch01_Part_I.md` in `OUTPUT_BASE/BookA/`, and the source (PDF, or an EPUB
  `BookA.epub`) is newer than `full_text.md`; no `--force`
- **WHEN** `--batch-dir` runs
- **THEN** `ch01_Part_I.md` does not exist after the run and the log names it

#### Scenario: Unrelated files survive
- **GIVEN** the same directory also holds `notes.md`, `Ch12_Hand.md` (capital C), `ch1.md`
  (one digit), `figures/ch03_x.md`, `_manifest.json`
- **WHEN** the book is re-converted
- **THEN** all five still exist with unchanged bytes

#### Scenario: Failed conversion keeps the old chapters
- **GIVEN** a book with existing chapter files
- **WHEN** `convert_pdf` raises before `full_text.md` is written
- **THEN** every pre-existing `ch*.md` / `pages_*.md` still exists with unchanged bytes

#### Scenario: Kill switch
- **GIVEN** `T2N_CLEAR_STALE_CHAPTERS=0`
- **WHEN** the same re-conversion runs
- **THEN** the directory listing after the run equals v0.7.3's (stale `ch01_Part_I.md` remains)

**Negative constraints**
- The system MUST NOT copy or move the removed files to a holding folder inside `OUTPUT_BASE`
  (the indexer would pick them up again).
- The system MUST NOT recurse into subdirectories or follow symlinks/junctions.
- The system MUST NOT remove `full_text.md`, or any file not matching the two patterns above.
- The system MUST NOT touch any directory other than `OUTPUT_BASE/<stem of the PDF being
  converted>`; a resolved path outside `OUTPUT_BASE` aborts the clear for that book with a
  warning and no removal.
- The system MUST NOT clear a book that is skipped in this run (already converted,
  `already_converted.json`, OCR unavailable).

### Requirement: `--resplit` re-splits an existing corpus into a new directory without touching the source

`converter/convert.py --resplit <corpus> --out <dir> --pdf-root <dir>…` SHALL, for every
immediate sub-folder not starting with `.` of `<corpus>` that contains a `.md` file (or only the `--book` names), write
`<out>/<book>/` holding: each unit's `full_text.md` (byte copy) plus the split produced from it
and its PDF's outline, every other non-figure file of the book, and `_manifest.json`; then
validate the book and record the result in `<out>/_resplit_report.json`.

#### Scenario: Normal resplit
- **GIVEN** `<corpus>/BookA/` with `full_text.md`, an empty `ch01_Preface.md`, a stale
  `ch07_Stale.md`, `notes/n.md`, and `BookA.pdf` under `--pdf-root` with ≥3 outline entries
- **WHEN** `--resplit` runs
- **THEN** `<out>/BookA/full_text.md` equals the source bytes, `ch07_Stale.md` is absent,
  `notes/n.md` is present, `_manifest.json` exists, and every file under `<corpus>` and
  `--pdf-root` has the same size, mtime and sha256 as before

#### Scenario: Same result as conversion
- **GIVEN** a book whose outline pages never decrease, no `T2N_SPLIT_*` set
- **WHEN** it is resplit
- **THEN** the `ch*.md` names and bytes equal those `split_into_chapters` writes for the same
  `full_text.md` and PDF

#### Scenario: Carried titles from publisher file names
- **GIVEN** a book without `full_text.md` holding `ch04_ListofContributors_2019_StrokeRehabilitation.md`
- **THEN** its manifest title is `ListofContributors` (the `_<year>_<BookName>` tail dropped);
  `ch12_Stroke_After_2019.md` keeps `Stroke After 2019`

#### Scenario: Book without full_text.md
- **GIVEN** a book folder holding only `ch01_x.md` with text
- **THEN** `<out>/<book>/ch01_x.md` is a copy and the manifest says `carried`

#### Scenario: No PDF found
- **GIVEN** a book with `full_text.md` and old split files, and no matching PDF
- **THEN** the old split files with text are copied, the report lists the unit with
  `"split": "carried", "reason": "no pdf"`, and the run continues

#### Scenario: Unsafe output path
- **GIVEN** `--out` equal to, inside, or containing `<corpus>`, or inside a `--pdf-root`
- **THEN** the command exits 2 before reading any book and writes nothing

#### Scenario: bookkeeping inside a book folder is not copied
- **GIVEN** `<corpus>/_Guidelines/batch_progress.json` (left there by a `--batch-dir` run with
  `OUTPUT_DIR=<corpus>/_Guidelines`)
- **WHEN** `--resplit` runs
- **THEN** `<out>/_Guidelines/batch_progress.json` does not exist; every other file is as before

#### Scenario: Resume
- **GIVEN** `<out>/BookA/_manifest.json` exists
- **WHEN** `--resplit` runs without `--force`
- **THEN** it prints `BookA: skipped (output exists)` and BookA's files are unchanged; with
  `--force` the folder is rebuilt and no `.tmp-*` folder remains

**Negative constraints**
- MUST NOT create, modify or delete any file under `<corpus>` or a `--pdf-root`.
- MUST NOT open a PDF for writing.
- MUST NOT run text extraction, OCR or table extraction, nor write a `full_text.md` (the config
  `method: reconstruct` rebuilds the text in memory only).
- MUST NOT write `batch_progress.json` / `already_converted.json` bookkeeping.
- MUST NOT copy a file named `batch_progress.json`, `conversion_summary.json` or
  `already_converted.json` at any depth.
- An exception in one book MUST NOT abort the run; that book is reported as `error` and its
  temp folder removed.
- MUST NOT set any `T2N_SPLIT_*` environment variable.

### Requirement: `--resplit --force` keeps figure folders and links

When `--resplit` replaces an existing `<out>/<book>` folder, every folder in it, at any depth,
whose name matches the folders resplit never reads (`figures*`, `images`, `_epub_src`,
`__pycache__`, `.drafts_bak`, `*.bak`) SHALL be moved to the same relative path in the new
folder, unless that path already exists there. A junction or symlink SHALL be moved as a link,
without opening its target. The run report entry SHALL list the moved paths as `kept_dirs`.

#### Scenario: Junction and real folder survive a forced resplit
- **GIVEN** `<out>/BookA/figures` is a junction (symlink off Windows) to a folder outside
  `<out>`, `<out>/BookA/images` is a real folder with one file, and `<out>/BookA/notes_by_hand/`
  exists
- **WHEN** `--resplit --force` runs for BookA
- **THEN** `figures` is still a link to the same target, the target's files are unchanged,
  `images/` still holds its file, `notes_by_hand/` is gone, no `.tmp-*` folder remains, the
  report has `kept_dirs: ["figures", "images"]`, and BookA validates

**Negative constraints**
- MUST NOT follow a link while moving it or while looking for folders to keep.
- MUST NOT keep a folder whose name resplit can write.

### Requirement: Every resplit book carries a schema-1 manifest

`--resplit` SHALL write `<out>/<book>/_manifest.json` (schema 1) for every book it writes,
listing every chapter `.md` file under the book folder (all depths, figure folders excluded,
`full_text.md` excluded) with `seq`, `chapter_number`, `title`, `pdf_page_start`, `pdf_page_end`
(the first and last `<!-- page N -->` marker in that file, null when it has none) and `kind`,
and every outline entry of the source PDF in `sections` with `level`, `title`, `pdf_page`
(null when it could not be placed), `file` (the listed file holding that page, else null) and
`kind`.

#### Scenario: Bookmark book
- **GIVEN** a book with `full_text.md` and a PDF whose outline is Preface (p1), Part I (p3),
  Chapter 1 Gait (p3) › References (p3), Chapter 2 Balance (p6), Chapter 3 Spasticity (p9), Index (p12)
- **WHEN** it is resplit
- **THEN** `split_method == "bookmarks"`, `source_pdf == "<pdf file name>"`, the files titled
  `Chapter 1 Gait` / `Chapter 2 Balance` / `Chapter 3 Spasticity` have `chapter_number` 1 / 2 / 3,
  the Index file has `kind == "back"`, `toc_chapters == 3`, and `sections` contains
  `{"level": 3, "title": "References", "pdf_page": 3, "kind": "references", …}`

#### Scenario: Book without full_text.md
- **GIVEN** a book folder holding only `ch01_x.md`
- **WHEN** it is resplit
- **THEN** the manifest has `split_method == "carried"`, `source_pdf == null`, and lists `ch01_x.md`

**Negative constraints**
- MUST NOT write an absolute path or a directory into `source_pdf`.
- MUST NOT write a sequence number into `chapter_number`; an unparseable title yields `null`.
- MUST NOT modify any markdown text to record `kind`.
- MUST NOT write or modify `_chapter_index.chapters.json` or `_chapter_index.json`.

### Requirement: Printed page labels come only from the PDF's own page-label table

`page_labels` SHALL map each 1-based physical PDF page to its non-empty label from the PDF's
page-label table, and SHALL be `null` with `page_confidence == "pdf_only"` when the PDF defines
no labels. For a book with several PDFs, top-level `page_labels` is `null` and each PDF's map is
in `page_label_sets[<pdf file name>]`.

#### Scenario: Roman front matter
- **GIVEN** a 12-page PDF labelled `i`, `ii` on pages 1–2 and `1`… from page 3
- **WHEN** the manifest is written
- **THEN** `page_labels["1"] == "i"`, `page_labels["3"] == "1"`, it has 12 entries, and
  `page_confidence == "printed"`

#### Scenario: No label table
- **GIVEN** a PDF with no page labels
- **THEN** `page_labels` is `null` and `page_confidence` is `"pdf_only"`

**Negative constraints**
- MUST NOT derive a label from an offset, a running header or OCR.

### Requirement: The validator fails a book whose split breaks the contract

`converter/split_manifest.py --validate <corpus>` SHALL report a book as FAIL, naming the
check, when any of these holds:
`empty_file` (a listed file has no text outside page markers) ·
`unlisted_file` / `missing_file` (md on disk vs manifest differ) ·
`page_range` (manifest pages ≠ the file's own markers) ·
`page_overlap` (two files of the same folder and source PDF share a page; a file whose entry
carries `page_unit` — a chapter-per-PDF file — is its own page sequence) ·
`page_gap` (pages between consecutive files hold text in `full_text.md`) ·
`chapter_order` (a chapter number lower than an earlier one, in seq order) ·
`chapter_gap` (a number missing between the lowest and highest, unless listed in the config's
`missing_chapters_ok`) ·
`toc_count` (distinct chapter numbers ≠ `toc_chapters` when that is not null) ·
`chapter_unmapped` (a `sections` entry whose title starts with `Chapter N` / `Chap. N` names a
number no file carries, unless listed in `missing_chapters_ok`; books with
`split_method == "per_chapter_pdf"` are exempt, their outline numbers belong to each chapter PDF) ·
`chapter_numbers_missing` (no file carries a chapter number although the manifest's
`chapter_level` is set or it carries `chapter_numbers_expected`) ·
`title_mismatch` (a `body` file's numbering-stripped title is neither a substring of its first
two pages, punctuation and whitespace ignored, nor has ≥ 80% of its ≥3-letter words there);
a file named in the manifest's `title_check_skip` {file: reason}, copied from the split config,
is a `title_check_skipped` warning instead).
Folders whose name starts with `.`, or with `_` other than `_Guidelines`, are not books and are
never validated (nor resplit, nor planned by `post_convert.py`).
Exit code 0 when every book passes, 1 otherwise, 2 for a missing corpus.

#### Scenario: Marker-only file
- **GIVEN** a listed `ch99_Empty.md` containing only `<!-- page 12 -->`
- **THEN** the book FAILs with `empty_file`

#### Scenario: Chapter numbers out of order
- **GIVEN** a manifest whose files carry chapter numbers 2, 1, 3 in seq order
- **THEN** the book FAILs with `chapter_order`

#### Scenario: A chapter-per-PDF book
- **GIVEN** 50 files, each from its own PDF and each starting at page 1
- **THEN** no `page_overlap` is reported (page sequences are per source PDF)

#### Scenario: Two chapter PDFs with the same file name
- **GIVEN** a chapter-per-PDF book holding `基礎_00_目錄.md` and `臨床_00_目錄.md`, both from a PDF
  named `00_目錄.pdf` (two folders), both pages 1-2, each entry with its own `page_unit`
- **THEN** no `page_overlap` is reported

#### Scenario: Chapters merged into the previous file
- **GIVEN** a manifest whose `sections` list `CHAPTER 26 Z` and no file has `chapter_number` 26
- **THEN** the book FAILs with `chapter_unmapped` naming 26

#### Scenario: Title check skipped by config
- **GIVEN** a section-divider file whose title is printed only as an image, and
  `title_check_skip: {"<file>": "<reason>"}` in the book's config entry
- **THEN** the book passes, with a `title_check_skipped` warning naming the file and the reason

**Negative constraints**
- The validator MUST NOT modify any file.
- A pattern / carried book with chapter numbers and no `toc_chapters` is a warning
  (`toc_unverified`), not a pass of `toc_count`.

**Mid-page cut (split-at-heading, 0.9.0).** `page_overlap` SHALL NOT be reported for two adjacent files of one folder and source PDF
when they share exactly one page N, B's first line is the `<!-- page N -->` marker, A's last
marker is page N, and A has at least one non-blank line after that marker (a mid-page cut).
Any other shared page is still a `page_overlap`.

#### Scenario: Mid-page cut is not an overlap
- **GIVEN** file A ending `<!-- page 19 -->` then `of the mandible…` and file B starting
  `<!-- page 19 -->` then `FACIAL MUSCLES`, manifest pages A …-19, B 19-…
- **THEN** no `page_overlap` is reported

#### Scenario: Real overlap still fails
- **GIVEN** A ending with `<!-- page 19 -->` and nothing after it, and B starting with the
  same marker; or B's range starting at 18 while A ends at 19
- **THEN** the book FAILs with `page_overlap`

### Requirement: One or two `Chapter N` outline entries still make a chapter level

When no outline level has at least 3 numbered titles and no level's numbers go backwards,
`choose_chapter_level()` SHALL return the level whose numbered titles (with the book's
`chapter_regex`, if any) are all written `Chapter N` / `Chap. N` with that same N, number 1 or 2,
and strictly increase (most such titles wins; ties → the shallower level), with reason
`few chapters, titled `Chapter N``. Bare numbers (`5 Stroke`) never qualify on their own.
Any book for which `choose_chapter_level()` returned a level before still gets the same level.

#### Scenario: a one-chapter excerpt
- **GIVEN** an outline `[1 "Chapter 1. An Introduction", 2 "1.1. Overview", 2 "1.2. Homeostasis"]`
  and no split config
- **WHEN** `--resplit` runs
- **THEN** the manifest's `chapter_level` is 1, every body file carries chapter number 1, and
  the validator passes (before: `chapter_unmapped`)

#### Scenario: a bare number
- **GIVEN** an outline `[1 "5 Stroke", 2 "Overview"]`
- **THEN** no chapter level is chosen (as before)

#### Scenario: three or more numbers
- **GIVEN** any outline with a level of ≥ 3 increasing numbers, or a level of ≥ 3 numbers that go
  backwards
- **THEN** the result is the previous release's

### Requirement: The validator fails a book that was supposed to be numbered but is not

`--validate` SHALL fail a book with `chapter_numbers_missing` when no file carries a chapter
number and either the manifest's `chapter_level` is not null, or the manifest carries
`chapter_numbers_expected`. `--resplit` SHALL write `chapter_numbers_expected` (text naming the
config keys) only when the book's split config sets `chapter_regex` or `chapter_level`, does not
set `chapter_numbers: false`, and no file ended up with a chapter number (after
`chapter_number_overrides`). A book whose outline and config say nothing about chapter numbers
keeps passing with no numbers.

#### Scenario: numbers lost to a regex (failure case)
- **GIVEN** outline titles `7.`, `8a.`, `8b.`, `9.` and config `chapter_regex: "^(\d+)[a-z]?\b"`
  (8, 8 is not increasing, so every number is dropped)
- **THEN** the manifest has `chapter_numbers_expected` and the book FAILs with
  `chapter_numbers_missing` (before: PASS with no numbers)

#### Scenario: a guideline with no numbered chapters
- **GIVEN** outline `Introduction`, `Methods`, `Recommendations` and no config
- **THEN** the book passes and its manifest has no `chapter_numbers_expected`

### Requirement: A `Chapter N` outline entry is a chapter at whatever level it sits

When `--resplit` has a chapter level for a PDF outline (from the config's `chapter_level` or
chosen automatically), every entry whose title starts with `Chapter N` / `Chap. N` (case
ignored, `N` = 1–3 digits) at another level, whose `N` no chapter-level entry carries, SHALL be
split as a chapter: it and the entries below it (until the next entry at its original level or
shallower) move by the same level difference. The file it starts carries `chapter_number` N.
`sections` keep the PDF's original levels. The run report counts moved entries as
`promoted_chapters`. A config entry `promote_chapters: false` turns this off for that book; a book whose config
entry has `chapter_number_overrides` is never promoted (its split was numbered by hand).

#### Scenario: Chapters nested one Section deeper
- **GIVEN** an outline `CHAPTER 24 X` (L2, p600), `CHAPTER 25 Y` (L2, p615), `SECTION IV` (L3,
  p650), `CHAPTER 26 Z` (L4, p650) › `Introduction` (L5, p650), `CHAPTER 27 W` (L4, p670)
- **WHEN** the book is resplit
- **THEN** files with `chapter_number` 26 and 27 start at pages 650 and 670, the chapter-25 file
  ends at page 649, and `sections` still lists `CHAPTER 26 Z` with `level: 4`

#### Scenario: First chapter one level shallower
- **GIVEN** `CHAPTER 1: Family-Centered Care` (L1, p19) › 6 sections (L2), `PART I` (L1, p33),
  `CHAPTER 2: Motor Development` (L2, p35)
- **THEN** pages 19–32 are one file with `chapter_number` 1 and `kind: body`, not six unnumbered files

#### Scenario: Number already taken
- **GIVEN** chapter-level entries `Chapter 1`…`Chapter 5` and an L3 entry `Chapter 3 summary`
- **THEN** nothing is promoted

#### Scenario: Turned off
- **GIVEN** the first scenario's book with config `{"promote_chapters": false}`
- **THEN** the output is identical to before this change

**Negative constraints**
- MUST NOT promote when the book has no chapter level.
- MUST NOT promote in a book whose config entry has `chapter_number_overrides`.
- MUST NOT promote a title that only starts with a number (`26 Female Athlete`), except as
  "Bare-numbered chapters at another level fill a numbering gap" allows.

### Requirement: Bare-numbered chapters at another level fill a numbering gap

When `--resplit` has a chapter level for a PDF outline and the book may be promoted (no
`chapter_number_overrides`, `promote_chapters` not `false`), then after `Chapter N` promotion,
for every two consecutive numbered chapter-level entries with numbers `a < b` and `b − a > 1`:
if the entries between them at one other level whose titles carry a chapter number are exactly
`a+1, …, b−1` in outline order, and their pages are non-decreasing, not lower than `a`'s page
and not higher than `b`'s, each of them SHALL move to the chapter level with its subtree (until
the next entry at its original level or shallower, and never past `b`). The files they start
carry those numbers. They are counted in the run report's `promoted_chapters`; `sections` keep
the PDF's original levels.

#### Scenario: Chapters one Section deeper in the middle of the book (Ropper shape)
- **GIVEN** an outline `1 Gait` (L2, p3), `Section A` (L2, p5), `2 Balance` (L3, p6) ›
  `Overview` (L4, p6), `3 Spasticity` (L2, p9), config `chapter_level: 2`
- **WHEN** the book is resplit
- **THEN** a file with `chapter_number` 2 starts at page 6, the chapter-1 file ends at page 4,
  the book validates, and the report has `promoted_chapters`

#### Scenario: Subsection numbers inside a gap
- **GIVEN** chapter-level `1 Gait` (p3) and `3 Spasticity` (p9) with level-3 entries
  `1 Intro` (p4), `2 Methods` (p5) between them
- **THEN** nothing is promoted (the run 1, 2 is not exactly 2)

#### Scenario: Run overshoots the gap
- **GIVEN** chapter-level `1` and `3` with level-3 entries `2` and `4` between them
- **THEN** nothing is promoted

#### Scenario: Page before the previous chapter
- **GIVEN** chapter-level `1` (p5) and `3` (p9) with a level-3 `2` at page 3
- **THEN** nothing is promoted

#### Scenario: Hand-numbered book
- **GIVEN** the first scenario's book with a non-empty `chapter_number_overrides`
- **THEN** nothing is promoted

**Negative constraints**
- MUST NOT promote outside an interior gap (before the first or after the last chapter-level number).
- MUST NOT promote in a book whose config has `chapter_number_overrides` or `promote_chapters: false`.
- MUST NOT promote when the book has no chapter level.

### Requirement: A per-book split config steers `--resplit` without code changes

`--resplit` SHALL read `--split-config FILE`, else `<out>/_split_config.json`, and apply the
entry named after the book folder (unit entries under `units` override it for that sub-folder)
before splitting: `drop_titles`, then `page_offset`, then `anchor_titles`, then removal of
split-level entries whose page is lower than an earlier one. With `anchor_titles`, a split-level
entry is placed at the line whose normalised text equals its numbering-stripped title (also
over up to 3 joined lines), preferring lines that carry the entry's own chapter number
(including such a line that is the title cut short or with a typo, similarity ≥ 0.85); among
candidates the longest increasing sequence is kept; pages where ≥ 5 distinct titles match are
treated as a contents listing and skipped. Deeper entries are placed inside their chapter's span.

#### Scenario: Broken outline repaired by anchoring
- **GIVEN** a PDF whose outline entries all point at page 1, `full_text.md` with `CHAPTER 1 /
  GAIT` on page 3, `CHAPTER 2 / BALANCE` on page 6, `CHAPTER 3 / SPASTICITY` on page 9, and the
  config `{"BookA": {"anchor_titles": true}}`
- **WHEN** BookA is resplit
- **THEN** the files with `chapter_number` 1 / 2 / 3 start at PDF pages 3 / 6 / 9,
  `split_method == "config"`, and the book validates

#### Scenario: Without the entry
- **GIVEN** the same book, no config entry
- **THEN** the book fails validation (its text lands in one file)

#### Scenario: Title not found
- **GIVEN** an anchored entry whose title occurs nowhere after the previous placed entry
- **THEN** it is not a split point, its `sections` row has `pdf_page: null`, and the run report
  counts it in `split_total` but not `split_anchored`

#### Scenario: A file whose title cannot be verified
- **GIVEN** a config entry `title_check_skip: {"ch26_SECTION_1.md": "divider page, title is an image"}`
- **THEN** the manifest carries the same `title_check_skip` map and that file is not title-checked

#### Scenario: Outline given by the config
- **GIVEN** a PDF with no usable outline (none, or one written by converter ≤ 0.7.3) and the entry
  `toc: [[1, "Chapter 1 Gait", 3], [1, "Chapter 2 Balance", 6], [1, "Chapter 3 Spasticity", 9]]`
- **THEN** the files with `chapter_number` 1 / 2 / 3 start at PDF pages 3 / 6 / 9 and
  `split_method == "config"`; with `anchor_titles: true` the pages may be `null` and the
  titles are located in the text as for a PDF outline

#### Scenario: Book folder starting with `_`
- **GIVEN** a config entry for the book folder `_Guidelines` (a dict) next to the `_doc` note
- **THEN** the `_Guidelines` entry is applied; `_doc` (a string) is ignored

#### Scenario: Override makes a chapter of a front-by-position file
- **GIVEN** an unnumbered chapter-1 file marked `front` because it precedes the first numbered
  chapter, and `chapter_number_overrides` giving it 1
- **THEN** its `kind` is `body`; a file before it whose title is front matter stays `front`

#### Scenario: Reconstruct over pages the old splitter duplicated
- **GIVEN** `method: reconstruct` and old split files in which page 252 appears in two files with
  identical text
- **THEN** page 252 appears once in the rebuilt text; when the two copies differ the book is
  refused (`error`, "page markers not strictly increasing") and nothing is written for it

#### Scenario: Reconstruct honours `exclude_files`
- **GIVEN** `method: reconstruct` and an excluded old whole-book duplicate `ch08_x.md`
- **THEN** none of its text appears in the reconstructed book

**Negative constraints**
- Every config entry MUST carry a `reason`; `title_check_skip`, `missing_chapters_ok` and
  `exclude_files` are only for a cause written in it (image-only title, chapter absent from the
  source, duplicate file), never to make a wrong split pass.
- The converter MUST NOT write or modify the config file.
- A book without an entry MUST be split exactly as without the config file.
- An entry MUST NOT be placed at a guessed position when no line matches.

### Requirement: Deep bookmarks become markdown headings when opted in

With `T2N_SPLIT_DEEP_HEADINGS=1`, after a bookmark split the system SHALL insert one line per
bookmark below the split levels into the chapter file containing that bookmark's page — level 3
→ `## <title>`, level ≥4 → `### <title>` — directly above the first line on that page whose
normalised text equals the normalised title, or equals it when joined with the next line; and
SHALL print `deep headings: <inserted>/<total> inserted`. Default OFF.

#### Scenario: Matched section title
- **GIVEN** bookmarks `[2, "Chapter 1 Gait", 3]`, `[3, "Overview", 3]`, and page 3 of
  `full_text.md` containing a line `Overview`
- **WHEN** the book is split with `T2N_SPLIT_DEEP_HEADINGS=1`
- **THEN** the chapter file contains `## Overview` directly above `Overview`, and `Overview`
  occurs in it exactly as often as without the flag

#### Scenario: Level 4
- **GIVEN** `[4, "Overview", 6]` and a line `Overview` on page 6
- **THEN** `### Overview` is inserted above it

#### Scenario: Title not found on its page
- **GIVEN** `[3, "Missing Title", 4]` with no such line on page 4
- **THEN** nothing is inserted for it and the summary reads `deep headings: 2/3 inserted` for
  the three deep bookmarks of this book

#### Scenario: Flag unset
- **GIVEN** any outline with level-3+ entries
- **WHEN** the book is split with the flag unset or `0`
- **THEN** every chapter file's bytes equal the 0.7.6 output

**Negative constraints**
- MUST NOT delete, reorder or edit an existing line; removing the inserted `## ` / `### ` lines
  restores the flag-off output exactly.
- MUST NOT change file boundaries or names.
- MUST NOT write to `full_text.md` or `ch00_Front_Matter.md`.
- MUST NOT insert a heading where the title does not match.

### Requirement: A resplit output root is marked as a `t2n-corpus/1` textbook corpus

`convert.py --resplit <corpus> --out <dir>` SHALL ensure `<dir>/corpus.json` exists with the
JSON object `{"format": "t2n-corpus/1", "kind": "textbook"}`. When `<dir>/corpus.json`
already exists it SHALL NOT be written, whatever its content.

#### Scenario: fresh output directory
- **GIVEN** `--out` names a directory with no `corpus.json`
- **WHEN** `--resplit` runs (with or without `--book`)
- **THEN** `<out>/corpus.json` parses to exactly `{"format": "t2n-corpus/1", "kind": "textbook"}`
- **AND** every other file the run writes is byte-identical to a run of 0.8.0

#### Scenario: an existing marker with the same content
- **GIVEN** `<out>/corpus.json` already holds the expected object (any whitespace)
- **WHEN** `--resplit` runs, including with `--force`
- **THEN** the file's bytes and mtime are unchanged and nothing is printed about it

#### Scenario: an existing marker with different content (failure case)
- **GIVEN** `<out>/corpus.json` holds anything else — another `kind`, another `format`, or
  text that is not JSON
- **WHEN** `--resplit` runs
- **THEN** the file's bytes are unchanged
- **AND** stderr carries one line starting `[resplit] corpus.json` that names the file and
  says it was left as is
- **AND** the exit code is the same as without the file (0 for a normal run)

#### Scenario: the source corpus carries its own corpus.json
- **GIVEN** `<corpus>/corpus.json` exists (any content) and `<out>` has none
- **WHEN** `--resplit` runs, with or without `--force`
- **THEN** `<out>/corpus.json` is the expected object, not a copy of the source's file

#### Negative constraints
- `corpus.json` is never written by `--batch-dir`, `--batch` or single-file conversion.
- An existing `<out>/corpus.json` is never overwritten, deleted, or rewritten to normalize it.

### Requirement: `post_convert.py --index` hands the corpus to ask-your-library and never indexes itself

`post_convert.py --index [--corpus DIR]` SHALL, after the resplit chain of the requirement
"`post_convert.py` keeps the corpus in step with the converted output", choose exactly one
route, in this order (`<root>` = `CORPUS_DIR`, which `--corpus DIR` sets):

1. `INDEXER_SCRIPT` set — print a deprecation warning to stderr that contains
   `INDEXER_SCRIPT is deprecated` and the text `corpus.py add`, then behave as 0.8.0 did
   (`<INDEXER_SCRIPT> --incremental`; `[skip]` when the path does not exist).
2. else `VAULT_SEARCH_DIR` set and `<VAULT_SEARCH_DIR>/server/corpus.py` exists — run
   `<python> <VAULT_SEARCH_DIR>/server/corpus.py add <root>`, where `<python>` is
   `VAULT_SEARCH_PY` when set, else the current interpreter; exit with that process's exit code.
3. else — run nothing, print `[skip]` and the exact command to run once ask-your-library is
   installed (`python <VAULT_SEARCH_DIR or path/to/ask-your-library>/server/corpus.py add <root>`),
   exit 0.

The full pipeline (no flag) runs the same route after verification, `INDEX.md` and the
figure registry. The coverage audit (`--audit`, and the audit step of the full pipeline) runs
only on route 1; on routes 2 and 3 it prints `[skip]` and that the audit is part of
`corpus.py add`.

#### Scenario: ask-your-library checkout configured
- **GIVEN** `INDEXER_SCRIPT` unset, `VAULT_SEARCH_DIR=<vs>` with `<vs>/server/corpus.py`
- **WHEN** `post_convert.py --index --corpus <root>` runs
- **THEN** exactly one subprocess runs, with argv `[<python>, <vs>/server/corpus.py, "add", <root>]`
- **AND** `post_convert.py` exits with that subprocess's exit code (0 → 0, 3 → 3)

#### Scenario: legacy INDEXER_SCRIPT
- **GIVEN** `INDEXER_SCRIPT=<script>` that exists (and `VAULT_SEARCH_DIR` set or not)
- **WHEN** `post_convert.py --index` runs
- **THEN** stderr contains `INDEXER_SCRIPT is deprecated` and `corpus.py add`
- **AND** exactly one subprocess runs, with argv `[<python>, <script>, "--incremental"]`
- **AND** `corpus.py` is not run

#### Scenario: nothing configured (failure case)
- **GIVEN** neither `INDEXER_SCRIPT` nor `VAULT_SEARCH_DIR` is set, and `<root>/corpus.json` exists
- **WHEN** `post_convert.py --index --corpus <root>` runs
- **THEN** no subprocess runs, stdout contains `[skip]` and the command
  `python "<path/to/ask-your-library>/server/corpus.py" add "<root>"`, exit 0

#### Scenario: nothing configured and the root is not a corpus yet (failure case)
- **GIVEN** as above, but `<root>/corpus.json` is absent (e.g. a `CORPUS_DIR` no book has been resplit into yet)
- **WHEN** `post_convert.py --index` runs
- **THEN** no subprocess runs, stdout contains `[skip]`, the command
  `--resplit "<root>" --out "<CORPUS_ROOT>"` and the command
  `python "<path/to/ask-your-library>/server/corpus.py" add "<CORPUS_ROOT>"`, exit 0

#### Scenario: VAULT_SEARCH_DIR is not an ask-your-library checkout (failure case)
- **GIVEN** `INDEXER_SCRIPT` unset, `VAULT_SEARCH_DIR=<d>` with no `<d>/server/corpus.py`
  (e.g. an old index cache dir)
- **WHEN** `post_convert.py --index` runs
- **THEN** no subprocess runs, stdout contains `[skip]`, the path `<d>` and the words
  `ask-your-library checkout`, exit 0

#### Negative constraints
- `post_convert.py` never imports `lancedb` or opens an index on routes 2 and 3.
- No route passes `--incremental` or `--book` to `corpus.py`.
- Route 2 never runs when `INDEXER_SCRIPT` is set.

### Requirement: A book that needs OCR while Surya is unavailable fails the batch

In `--batch-dir`, when a PDF is routed to OCR (`SCAN`, `FITZ-FAIL` or `FORCE-SURYA`, decided
exactly as before) and the Surya rung cannot run (`SURYA_VENV_PY` or `SURYA_ADAPTER` unset or
not an existing file), the system SHALL treat that book as FAILED: print one line starting
`  [FAIL] [<reason>] <rel>: FAILED` that names each missing piece and its env var
(`SURYA_VENV_PY`, `SURYA_ADAPTER`), add that line to the progress file's `errors`, leave the
book out of `completed`, continue with the next PDF, and exit 1 at the end of the run.

#### Scenario: scanned PDF, no Surya
- **GIVEN** a PDF with no text layer and `SURYA_ADAPTER` pointing at a missing file
- **WHEN** `convert.py --batch-dir <dir>` runs
- **THEN** stdout contains `[FAIL]` and `SURYA_ADAPTER`, the progress file's `completed` does
  not contain the PDF, its `errors` contains a line with `FAILED` and the PDF's name, and the
  exit code is 1

#### Scenario: the next run retries
- **GIVEN** the run above
- **WHEN** `--batch-dir` runs again (without `--force`), still without Surya
- **THEN** the book is reported FAILED again (not skipped as completed)

#### Scenario: born-digital books in the same run (failure isolation)
- **GIVEN** the scanned PDF plus a born-digital PDF in the same directory
- **WHEN** `--batch-dir` runs without Surya
- **THEN** the born-digital book is converted and marked completed exactly as before; only the
  exit code and the scanned book's bookkeeping differ

#### Negative constraints
- MUST NOT change which PDFs are routed to OCR.
- MUST NOT write any file under `OUTPUT_DIR/<book>/` for the failed book, and MUST NOT run the
  stale-chapter clear for it.
- A run in which no book needs OCR, or Surya is available, MUST exit 0 as before.

### Requirement: OCR pages can be split at a measured gutter (opt-in)

With `T2N_OCR_GUTTER=1`, `order_ocr_blocks()` SHALL first look for a measured gutter
(`find_ocr_gutter()`) and, when one is found, split the page's OCR blocks there; when none is
found, or the split at it is not trusted, it SHALL use the page-center split as before. With
`T2N_OCR_GUTTER` unset or not `1`, OCR output SHALL be byte-identical to 0.8.0.

`find_ocr_gutter()` scans x from 0.25 to 0.75 of the page width in steps of 0.0025 of the width.
A candidate is eligible when at most 0.15 of the blocks straddle it. Eligible candidates rank
by (1) fewest straddling blocks narrower than 0.30 of the width, (2) most text characters on
the lighter side, (3) nearest the page center; the result is the midpoint of the best-ranked
contiguous run, rejected when either side holds fewer than `COLUMN_MIN_LINES` (2) blocks.

#### Scenario: off-center boxed layout
- **GIVEN** OCR blocks with a left column ending at 0.38 of the width, a right column of eight
  lines and a banner over the right column, `T2N_OCR_GUTTER=1`
- **WHEN** the page is ordered
- **THEN** the gutter found is within 0.02 of the width of 0.38, and every left-column line
  comes before every right-column line

#### Scenario: single-column page (failure case)
- **GIVEN** twenty prose blocks spanning most of the width, `T2N_OCR_GUTTER=1`
- **THEN** no gutter is found and the order is top-to-bottom

#### Scenario: off by default
- **GIVEN** the off-center blocks above and `T2N_OCR_GUTTER` unset
- **THEN** the order equals 0.8.0's (page-center split)

#### Negative constraints
- MUST NOT change the fitz text path: `column_order_boxes()` called without `gutter_x` splits
  at the page center exactly as before.
- `T2N_COLUMN_SORT=0` still disables all column sorting, gutter included.

### Requirement: One Docling worker serves a whole batch run

With `T2N_DOCLING=1`, `--batch-dir` and `--batch` SHALL keep one live Docling worker per
process and pass it to every `convert_pdf()` call; the GPU lease `t2n_docling` SHALL be taken
once, just before the first worker is created, and held until process exit. When the worker
reports `disabled` (it gave up after repeated restart failures), the next book SHALL get a
freshly created worker under the same lease, as a per-book worker would have been. With
`T2N_DOCLING` unset, or with `T2N_TABLE_MERGE=1` (where `convert_pdf()` does not use Docling),
no worker and no lease are created. Converted output SHALL be identical to building a worker
per book.

#### Scenario: two books, Docling on
- **GIVEN** `T2N_DOCLING=1` and a batch of two PDFs
- **WHEN** the batch runs
- **THEN** the worker constructor is called once and both `convert_pdf()` calls receive it

#### Scenario: the shared worker disabled itself (failure case)
- **GIVEN** the shared worker's `status()` reports `disabled`
- **WHEN** the next book asks for the worker
- **THEN** the old worker is closed, a new one is created and returned, and no second lease is
  taken

#### Scenario: cross-page merge on
- **GIVEN** `T2N_DOCLING=1` and `T2N_TABLE_MERGE=1`
- **THEN** no worker is created and no lease is taken

#### Scenario: Docling off (failure case: nothing to share)
- **GIVEN** `T2N_DOCLING` unset
- **THEN** `convert_pdf()` receives `table_worker=None` and no lease is taken

#### Negative constraints
- A single-PDF conversion (`convert.py <pdf>`) MUST keep creating and closing its own worker.

### Requirement: `post_convert.py` keeps the corpus in step with the converted output

`post_convert.py` SHALL treat `CORPUS_DIR` (env; default `<repo>/corpus`; `--corpus DIR`
overrides) as the resplit target of `OUTPUT_DIR`:

- `resplit_plan()`: every top-level folder of `OUTPUT_DIR` holding a `.md` file (skipping
  `misc`, `scripts`, `figures_test`, `__pycache__`, `.drafts` and `.`-folders) is planned when
  `CORPUS_DIR/<book>/_manifest.json` is missing (plain), or older than the book's newest `.md`
  (forced rebuild). Up-to-date books are not planned; a held book (`_held/<book>/`) only when
  its markdown or the split config is newer than its held manifest.
- `run_resplit()`: each planned book is resplit with `--pdf-root` = the folder(s) of the PDFs
  named by its `full_text.md` `Source:` lines that exist (a book with no `full_text.md`: by its
  chapter files' `Source:` lines), else the `T2N_PDF_ROOTS` folders
  (`os.pathsep`-separated; default `BOOKS_DIR`) that exist. Each root is walked at most once
  per run, and only when a lookup needs it (see "PDF roots are walked only on demand"). A book
  whose manifest is still missing afterwards is a failure.
- `ensure_figure_links()`: every `figures*` / `images` folder of a book (names containing
  `.bak` or `undo` excluded) is linked into `CORPUS_DIR/<book>/` (a junction on Windows, a
  symlink elsewhere); an existing entry is left alone; a link that cannot be made is a failure.

Flags: `--resplit-only` runs plan + resplit + links. `--index` runs them and then the 0.8.1
hand-off on `CORPUS_DIR`; `--backfill` is the hand-off alone. The default (no flag) runs
verify, `INDEX.md`, the figure registry, then what `--index` runs. Any failure SHALL be listed
after `[FAIL]` (held books included, see "An invalid split is held alone, with a fix
request"; they never stop the hand-off) and the process SHALL exit 1 (or the hand-off's own
non-zero code, if that is the only failure). With `INDEXER_SCRIPT` set, `--index` and the default skip the resplit
chain and behave as in 0.8.1.

#### Scenario: plan
- **GIVEN** books `New` (no corpus manifest), `Reconverted` (md newer than its manifest),
  `Current` (manifest newer), `scripts`, and an empty folder
- **THEN** `resplit_plan()` returns `[("New", False), ("Reconverted", True)]`

#### Scenario: pdf roots
- **GIVEN** `full_text.md` whose `Source:` names an existing PDF in `pdfs/sub/`
- **THEN** the roots are `[pdfs/sub]`; with the PDF gone, they are the existing `T2N_PDF_ROOTS`

#### Scenario: pdf roots of a book with no full_text.md
- **GIVEN** a book holding only chapter files, its `ch00_Front_Matter.md` carrying
  `Source:` → an existing `pdfs/sub/Book.pdf`
- **THEN** the roots are `[pdfs/sub]` (before 0.8.2: the `T2N_PDF_ROOTS`, so a book split by
  `method: reconstruct` found no PDF there and was carried)

#### Scenario: figure links
- **GIVEN** `figures`, `figures_Part_I`, `figures.old.bak`, `figures.x_undo` in `OUTPUT_DIR/Book`
  and `CORPUS_DIR/Book` existing
- **THEN** exactly `figures` and `figures_Part_I` appear in `CORPUS_DIR/Book`, a file inside
  `figures` is readable through the link, a second run creates nothing and fails nothing, and
  no link is made for a book absent from `CORPUS_DIR`

#### Scenario: a resplit that leaves no manifest (failure case)
- **GIVEN** a planned book whose resplit errors
- **WHEN** `post_convert.py --resplit-only` runs
- **THEN** stdout lists `resplit: <book>` after `[FAIL]` and the exit code is 1

#### Negative constraints
- MUST NOT write under `OUTPUT_DIR` other than `INDEX.md` (the resplit guarantee applies).
- MUST NOT copy figure files into `CORPUS_DIR`.
- MUST NOT import any ask-your-library module.

### Requirement: An invalid split is held alone, with a fix request

`post_convert.py` SHALL read `<corpus>/_resplit_report.json` after the resplit chain (default
run, `--index`, `--resplit-only`) and, for `--backfill`, before the hand-off (not on the
deprecated `INDEXER_SCRIPT` route). A book is *held* when its entry has `status == "ok"` and
`valid == false` and `<corpus>/<book>/` or `<corpus>/_held/<book>/` exists. For each held book:

- `<corpus>/<book>/`, if present, SHALL move to `<corpus>/_held/<book>/` (replacing an older
  held copy; links inside a removed copy are unlinked, never followed).
- `<corpus>/_held/<book>/_fix_request.md` SHALL be (re)written: the book, each failing check
  with the validator's detail lines, the config keys per check, the config file path, the
  re-split and validate commands, the chapter-check command, the done criterion, and the rules.
- stdout SHALL list it after `[FAIL]` as `invalid split: <book> [<checks>]`, with the path of
  its fix request; the exit code SHALL be 1.

The hand-off SHALL run whether or not books are held (they are under `_held/`, which
ask-your-library skips). A `_held/<book>/` whose report entry is valid and whose
`<corpus>/<book>/` exists SHALL be removed (the book was fixed).

`resplit_plan()` SHALL plan a held book (no `<corpus>/<book>/_manifest.json`, a
`_held/<book>/_manifest.json`) as forced when the book's newest `.md` or
`<corpus>/_split_config.json` is newer than the held manifest, and SHALL NOT plan it otherwise.

#### Scenario: held book
- **GIVEN** a corpus whose report marks `BookA` `valid: false, errors: ["chapter_gap"]` and
  `BookB` valid, both folders present, an ask-your-library checkout configured
- **WHEN** `post_convert.py --index` runs
- **THEN** `BookA` is at `_held/BookA/` (not at `BookA/`), `_held/BookA/_fix_request.md` contains
  `chapter_gap`, `missing_chapters_ok` and `--book "BookA" --force`; stdout contains
  `invalid split: BookA [chapter_gap]`; `corpus.py add <root>` runs once; exit code 1

#### Scenario: fixed book
- **GIVEN** `_held/BookA/` and a fresh `BookA/` whose report entry is valid
- **THEN** `_held/BookA/` is removed, a file the held copy linked to still exists, nothing is
  held, and the exit code is the hand-off's own

#### Scenario: plan for a held book
- **GIVEN** `_held/BookA/_manifest.json` newer than BookA's markdown and the split config
- **THEN** BookA is not planned; after the config is touched it is planned as `("BookA", True)`

#### Scenario: stale entries
- **GIVEN** a `valid: false` entry for a book with neither folder, an entry with
  `status: "error"`, and an entry without a `valid` key
- **THEN** nothing is held or moved

**Negative constraints**
- MUST NOT re-run resplit to decide whether a book is held (the report is the record).
- MUST NOT hold a book on a warning.
- MUST NOT follow a link when removing a held copy.
- MUST NOT change the `INDEXER_SCRIPT` route.

### Requirement: Books resplit in a run get a chapter-number check

`converter/chapter_check.py` SHALL, for each `body` file with a `chapter_number` n, give a
verdict from the file's first two pages: `confirmed` (`Chapter n`, a line that is just `n`,
a line `n` + one of the title's first three ≥3-letter words, or `n.x` figure/table/section
numbering), `contradicted` (no such evidence and `Chapter m`, m ≠ n, present) or `unknown`.
`post_convert.py` SHALL run it on every book resplit successfully in this run and print
`chapter check <book>: confirmed X, unknown Y, contradicted Z`; when Z > X it SHALL print
`[WARN]` with up to 5 contradicted files. It SHALL NOT add a failure or change the exit code.
CLI: `python converter/chapter_check.py <corpus> [--book B]… [--sample N] [--seed S] [--json FILE]`
(read-only; exit 0).

#### Scenario: numbers off by a constant
- **GIVEN** a book whose files open with `Chapter 1`, `Chapter 2`, `Chapter 3` but carry
  `chapter_number` 8, 9, 10
- **THEN** all three are `contradicted` and the run prints `[WARN]`; the exit code is unchanged

#### Scenario: correct numbers
- **GIVEN** files opening `CHAPTER 4` / a bare line `5` / `6 Gait Training` with numbers 4, 5, 6
  (title of the third: `Gait Training`)
- **THEN** all three are `confirmed`

### Requirement: An OCR'd book records its source PDF

`surya_ocr_pdf()` SHALL write `Source: `<pdf path>`` as the first line of `full_text.md`,
followed by a blank line, then the `<!-- page N -->` blocks as before — the same `Source:`
form the text-layer path writes. Routing (which PDFs go to OCR) and the OCR text are unchanged.

#### Scenario: OCR output
- **GIVEN** a PDF converted through the OCR path
- **THEN** line 1 of its `full_text.md` is exactly ``Source: `<the PDF path as passed>` ``
- **AND** every `<!-- page N -->` block is byte-identical to the previous release's

### Requirement: Library settings can live outside `BOOKS_DIR`

`books.json`, `already_converted.json`, `rename_skip.json` and `rename_fixes.json` SHALL be read
from `T2N_CONFIG_DIR` when set, else from `BOOKS_DIR` (the previous location).

A `books.json` value that is a list SHALL be an alias: `--batch <alias>` (exact, case-insensitive
match, checked before the substring match) converts every key it lists, in order; an alias
naming a key that is not a book is an error naming that key. `src` and `out` SHALL accept a
leading `~`.

#### Scenario: config dir set
- **GIVEN** `T2N_CONFIG_DIR=C` and `BOOKS_DIR=B`
- **THEN** the four files are read from `C`, none from `B`

#### Scenario: config dir unset
- **THEN** the four files are read from `BOOKS_DIR`, as before

#### Scenario: alias
- **GIVEN** `{"a_one": {...}, "a_two": {...}, "a": ["a_one", "a_two"]}`
- **WHEN** `--batch a` runs
- **THEN** the run converts `a_one` then `a_two`; `--batch one` still converts `a_one` alone

#### Scenario: broken alias (failure case)
- **GIVEN** `"x": ["a_one", "missing"]`
- **WHEN** `--batch x` runs
- **THEN** it stops with an error naming `missing` and converts nothing

### Requirement: PDF roots are walked only on demand

A `PdfIndex` SHALL NOT list any root at construction or in `combine()`. A root SHALL be walked
the first time a lookup needs the file-name / stem tables, and at most once per index. A unit
whose `Source:` PDF exists under a root SHALL resolve by path without any walk.

#### Scenario: every Source PDF present
- **GIVEN** a resplit of books whose `Source:` PDFs all exist
- **THEN** no PDF root is listed (`os.walk` is never called) and the output is unchanged

#### Scenario: a Source PDF gone
- **GIVEN** a unit whose `Source:` path no longer exists
- **THEN** each root is walked once, and the lookup finds the PDF by name as before

### Requirement: `T2N_REQUIRE_SOURCE_PDF=1` fails a book instead of searching for its PDF

With `T2N_REQUIRE_SOURCE_PDF=1` (default off), `post_convert.py`'s resplit SHALL refuse a planned
book when any of its `full_text.md` files has no `Source:` line, or names a PDF that does not
exist and that no single file of the same name under `T2N_PDF_ROOTS` replaces. Each such file
SHALL be printed as `[FAIL] resplit <book>: …` naming the file, the missing path when there is
one, and the fix (put the PDF back / copy it into `T2N_PDF_ROOTS` / edit the `Source:` line);
the book SHALL NOT be resplit (its corpus copy is left as it was) and counts as a failure
(exit 1).

#### Scenario: missing PDF (failure case)
- **GIVEN** `T2N_REQUIRE_SOURCE_PDF=1`, book `Gone` whose `Source:` PDF is missing, and no
  `Gone.pdf` under `T2N_PDF_ROOTS`
- **THEN** stdout carries `source PDF not found: <path>` and `Fix:`, `Gone` is not resplit,
  and the exit code is 1

#### Scenario: moved PDF found by name
- **GIVEN** the `Source:` PDF missing but a file of the same name under `T2N_PDF_ROOTS`
- **THEN** the book is resplit as before

#### Scenario: unset
- **GIVEN** `T2N_REQUIRE_SOURCE_PDF` unset
- **THEN** every planned book is resplit; a book with no PDF carries its existing split, as before

#### Negative constraints
- MUST NOT list any folder other than the `T2N_PDF_ROOTS` folders to make this decision, and
  those only when a `Source:` PDF is actually missing.

#### Scenario: a book with no full_text.md and no findable PDF (failure case)
- **GIVEN** `T2N_REQUIRE_SOURCE_PDF=1` and a book of chapter files only, none with a `Source:`
  line naming an existing PDF (or found by name under `T2N_PDF_ROOTS`), and no `pdf` entry for
  it in `<corpus>/_split_config.json`
- **THEN** stdout carries `[FAIL] resplit <book>: <book> has no full_text.md …` with
  `Fix: add "pdf": "<path to the book's PDF>" to the "<book>" entry of <corpus>/_split_config.json`
  and the `--pdf-map` alternative; the book is not resplit; exit 1
- **AND** with a resolvable `pdf` entry, or every chapter `Source:` resolvable, it is resplit

### Requirement: Guidelines are listed one by one in verification and INDEX.md

`verify_conversion()` and `update_index_md()` SHALL list each `OUTPUT_DIR/_Guidelines/<Name>/`
as its own entry named `_Guidelines/<Name>`, and SHALL NOT list `_Guidelines` itself or any
other top-level folder whose name starts with `_` or `.`.

#### Scenario: two guidelines and a book
- **GIVEN** `Book/`, `_Guidelines/G1/`, `_Guidelines/G2/` (each with `.md`), and `_figure_remap/`
- **THEN** `INDEX.md` has rows `Book`, `_Guidelines/G1`, `_Guidelines/G2` and no other

#### Negative constraints
- A book folder whose name does not start with `_` MUST be listed exactly as in 0.8.0.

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

### Requirement: Reading order survives multi-column layout

The system SHALL reconstruct true reading order on multi-column pages by clustering lines
into columns, and SHALL leave single-column pages byte-identical to trivial extraction.

A column boundary requires a line to clear the gutter by `COLUMN_TOL_FRAC` (0.05) of page
width, and each column requires at least `COLUMN_MIN_LINES` (2) lines before it is trusted.

#### Scenario: Two-column page is not interleaved
- **GIVEN** a two-column textbook page
- **WHEN** the page is extracted with column sort enabled (the default)
- **THEN** the left column's text appears in full before the right column's

#### Scenario: Exact fallback on single-column pages
- **GIVEN** a single-column page
- **WHEN** the page is extracted with column sort enabled
- **THEN** the output is byte-identical to the output with `T2N_COLUMN_SORT=0`

**Negative constraints**
- A garble check that inspects characters alone MUST NOT be treated as evidence that
  reading order is correct — interleaved columns pass any such check.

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

### Requirement: Run-in glossary entries can be rejoined on the text-layer path (opt-in)

With `T2N_RUNIN_PAIRS=1`, a born-digital (fitz text-layer) page that column sort declined SHALL
have each stream-separated run-in term/definition pair emitted as one paragraph,
`**<term>** <definition>`, with entries separated by a blank line. With `T2N_RUNIN_PAIRS` unset
or not `1`, output SHALL be byte-identical to 0.8.1.

A pair is two upright lines on one baseline (within `RUNIN_BASELINE_TOL` = 1.5 pt): the term,
every inked span bold (font flag bit 4, or `bold|black|heavy|semibold|demi` in the font name),
and the definition, whose first inked span is not bold, starting between −1 pt and
`RUNIN_MAX_GAP_FRAC` (0.04) of the page width right of the term's end. A pair is rejected when
another line starts within that same gap right of the definition (a third cell on the row), or
when two terms claim the same definition. A pair is stream-separated when the definition is not
the line immediately after the term in content-stream order. A page is rewritten only when it
holds at least `RUNIN_MIN_PAIRS` (3) stream-separated pairs.

The definition carries its first line plus the following lines of its fitz block, up to the next
term or definition line. Every other line keeps content-stream order.

#### Scenario: terms-then-definitions stream (OpenStax Key Terms)
- **GIVEN** the bundled sample `OpenStax_Anatomy-and-Physiology-Ch1_1e_2013.pdf`, whose Key Terms
  pages 28–30 store all terms before all definitions, `T2N_RUNIN_PAIRS=1`
- **WHEN** it is converted
- **THEN** pages 28–30 hold 70 entries in the form `**<term>** <definition>`, e.g.
  `**anatomy** science that studies the form and composition`, and no other page changes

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

### Requirement: Every behaviour-changing flag has an off switch and a documented default

The system SHALL expose each optional conversion behaviour as a `T2N_*` environment
variable, and SHALL default to ON only for behaviours that correct demonstrably wrong
output.

#### Scenario: Correction behaviours default ON
- **GIVEN** no environment variables are set
- **WHEN** conversion runs
- **THEN** page-frame pseudo-table rejection, spanned-header collapse, the table gate,
  column sort, and the whole-book table check are all active

#### Scenario: Additive behaviours default OFF
- **GIVEN** no environment variables are set
- **WHEN** conversion runs
- **THEN** cross-page table merge (`T2N_TABLE_MERGE`) and the out-of-band review queue
  (`T2N_REVIEW_QUEUE`) are inactive

#### Scenario: Disabling a default-ON behaviour restores prior output
- **GIVEN** a behaviour documented as "restores byte-identical output when disabled"
- **WHEN** its flag is set to `0`
- **THEN** the markdown matches the output produced before that behaviour existed

**Negative constraints**
- A new default-ON behaviour MUST NOT be added without a measurement over the real corpus
  showing it corrects wrong output; "seems better" is not sufficient.

### Requirement: The converter CLIs tell the user when a newer release exists

`convert.py main()` and `post_convert.py main()` SHALL call `shared.update_check.register()`,
which, unless `T2N_UPDATE_CHECK=0`, runs `update_check.run()` at interpreter exit.

`run()` SHALL print exactly one line to stdout, as the last line of the output,

    textbook-to-note 有新版 {latest}（你現在是 {current}），對 AI 說『幫我更新轉檔工具』 · New version {latest} (you have {current}): ask your AI agent to update textbook-to-note

when and only when the latest release is strictly newer than the installed version, compared as
integer tuples (`v0.10.0` > `0.9.9`).

- **Installed version:** the `version = "…"` line of the checkout's `pyproject.toml`, else the
  installed package metadata; none → nothing is checked or printed.
- **Latest release:** `tag_name` of `GET https://api.github.com/repos/drpwchen/textbook-to-note/releases/latest`,
  unauthenticated, header `User-Agent: textbook-to-note-update-check`, timeout `TIMEOUT_S` = 3 s.
- **Rate-limit fallback:** when that GET answers HTTP 403 or 429, one
  `GET https://raw.githubusercontent.com/drpwchen/textbook-to-note/main/pyproject.toml` with the
  same header and timeout, whose first `version = "…"` line is the latest version. No fallback
  for any other failure.
- **At most once per `CHECK_INTERVAL_S` = 86,400 s:** the time of the last attempt and its answer
  are stored in `~/.cache/textbook-to-note/update_check.json` (`T2N_UPDATE_CACHE` overrides the
  path); within the interval the stored answer is used and no request is made. A failed attempt
  is stored too (keeping the previous answer).

#### Scenario: a newer release exists
- **GIVEN** the API answers `{"tag_name": "v99.0.0"}`
- **WHEN** `python converter/convert.py` runs
- **THEN** stdout is the output with the check off, followed by exactly the line above with
  latest `99.0.0`, and no fallback request is made

#### Scenario: rate limited, the fallback answers
- **GIVEN** the API answers HTTP 403 (or 429) and the fallback serves `version = "99.0.0"`
- **THEN** stdout is the output with the check off followed by the line with latest `99.0.0`;
  exactly two requests were made, API first, both with the User-Agent above

#### Scenario: already the latest
- **GIVEN** the API (or, after a 403, the fallback) answers the installed version
- **THEN** stdout is byte-identical to the output with the check off

#### Scenario: no network, rate limited without fallback, or malformed (failure cases)
- **GIVEN** the URL is unreachable; or the API answers HTTP 403 and the fallback is unreachable;
  or the API answers a body that is not JSON (no fallback is tried)
- **THEN** stdout is byte-identical to the output with the check off, the run does not fail,
  and a second run within 24 h makes no request and does not wait

#### Scenario: kill switch
- **GIVEN** `T2N_UPDATE_CHECK=0`
- **THEN** stdout is byte-identical to the build before this change, no request is made and no
  cache file is created

#### Scenario: unwritable cache (failure case)
- **GIVEN** the cache path cannot be created
- **THEN** the run does not fail and the line is still printed when a newer release exists

#### Negative constraints
- MUST NOT send anything but those GETs — at most two per check, the second only after a 403 /
  429 — (no version, path, book, machine or user data).
- MUST NOT require a GitHub account or token.
- MUST NOT pull, install or modify anything.
- MUST NOT raise out of `run()` or change any exit code.
- MUST NOT run from library functions — only the two CLIs' `main()`.

### Requirement: A command line refuses a Python older than 3.10 in one line

Every CLI the docs tell a user to run (`converter/`: `convert.py`, `post_convert.py`,
`split_manifest.py`, `chapter_check.py`, `expand_ligatures.py`, `reading_order_check.py`,
`rename_books.py`, `scan_fix_negatives.py`, `scan_table_pass.py`, `strip_fake_tables.py`,
`triage_report.py`; `figures/`: `figure_remap.py`, `batch_remap.py`, `figure_embed_lint.py`,
`figure_qc_gate.py`, `pregate.py`, `qc_metrics.py`, `visual_check.py`,
`visual_check_batch.py`; `citations/`: `textbook_chapter_index.py`, `textbook_ref_lint.py`;
`shared/config.py`) SHALL, as its first statement after the module docstring and
`from __future__` imports, check `sys.version_info < (3, 10)`, and on an older Python write

    textbook-to-note needs Python 3.10 or newer (this is X.Y.Z)

as the only line on stderr and exit with code 2.

#### Scenario: Python 3.9
- **GIVEN** a Python 3.9 interpreter (with or without the dependencies installed)
- **WHEN** any of the CLIs above runs with `--help`
- **THEN** the exit code is 2, stdout is empty, and stderr is exactly that line with X.Y.Z the
  running version

#### Scenario: Python 3.10 or newer
- **GIVEN** Python 3.10, 3.12 or later
- **THEN** the check has no effect: output and exit codes are those of the build before it

#### Negative constraints
- The check MUST precede every import other than `sys` and every annotation evaluated at import.
- `converter/surya_adapter.py` and `converter/docling_tables.py` (run inside the OCR / Docling
  engine environments) MUST NOT carry the check.

### Requirement: A command line does not crash on a stdout that cannot encode its markers

Each CLI of the previous requirement except `rename_books.py` (which reconfigures stdout to
UTF-8 at import) SHALL, at the start of `main()` (`convert.py`, `post_convert.py`,
`split_manifest.py`) or of its `if __name__ == "__main__":` block (the others), set
`errors="replace"` on `sys.stdout` and `sys.stderr` when the stream has a `reconfigure` method
and its current `errors` is `strict`. The encoding itself SHALL NOT be changed.

#### Scenario: cp1252 stdout
- **GIVEN** `PYTHONUTF8=0 PYTHONIOENCODING=cp1252`, the quickstart's converted sample in
  `OUTPUT_DIR` and its split config in the corpus
- **WHEN** `post_convert.py --resplit-only --corpus <dir>` runs a second time (nothing to resplit)
- **THEN** the exit code is 0, stderr has no traceback, and stdout contains
  `? nothing to resplit` where the UTF-8 output has `✓ nothing to resplit`

#### Scenario: figure_embed_lint on cp1252 (failure case)
- **GIVEN** the same encoding and a note embedding a file that does not exist
- **WHEN** `figures/figure_embed_lint.py <notes> --notes-dir <notes>` runs
- **THEN** the exit code is 1 (broken embed found, as documented), stdout contains
  `? 1 note(s)`, and stderr has no traceback

#### Scenario: UTF-8 stdout
- **GIVEN** a UTF-8 stdout
- **THEN** stdout is byte-identical to the build before this change (`✓`, `❌` unchanged)

#### Negative constraints
- MUST NOT change `sys.stdout.encoding`.
- MUST NOT replace or remove any marker in source code.

### Requirement: `--batch-dir` finds books whatever the letter case of their suffix

`--batch-dir <dir>` SHALL convert every regular file under `<dir>` (recursively) whose suffix,
lower-cased, is `.pdf` or `.epub` — all PDFs sorted by path, then all EPUBs sorted by path — and
SHALL skip every file whose name starts with `._` (macOS AppleDouble metadata).

#### Scenario: upper-case suffix on macOS / Linux
- **GIVEN** `books/` holding the quickstart sample renamed to `…_2013.PDF`
- **WHEN** `convert.py --batch-dir books` runs on any OS
- **THEN** stdout contains `Found 1 PDFs` and `output/…_2013/full_text.md` is written

#### Scenario: AppleDouble files (failure case)
- **GIVEN** `books/._…_2013.pdf` (a 4 KB metadata file, not a PDF) next to the real PDF
- **THEN** it is not counted, not opened and not reported as an error

#### Negative constraints
- MUST NOT pick up a folder whose name ends in `.pdf`.
- MUST NOT change the order or the progress keys of a library whose files all end in lower-case
  `.pdf` / `.epub`.

### Requirement: Junctions are links on every supported Python

`resplit.is_junction(p)` SHALL return `Path.is_junction()` where it exists (3.12+), and
otherwise whether `os.lstat(p).st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT`; a missing
`st_reparse_tag` attribute (any non-Windows OS) or an `OSError` gives False.
`resplit._is_dir_link` and `post_convert._is_link` SHALL use it.

#### Scenario: Windows, Python 3.10
- **GIVEN** `corpus/<book>/figures` is a junction made by `post_convert.py`
- **WHEN** `post_convert.py` or `--resplit --force` checks it
- **THEN** it is treated as a link (not copied, not descended into, moved as a link) — the
  checks `test_private_upport.py` and `test_resplit.py` make on 3.12 pass on 3.10

#### Scenario: not a junction (failure case)
- **GIVEN** a plain folder, a missing path, or (macOS / Linux) a symlink
- **THEN** `is_junction` is False and raises nothing

### Requirement: A figure reference never takes the first letter of the next word

The figure-reference pattern of `converter/convert.py` SHALL take a trailing
`and` / `to` / `,` + panel letter into the reference only when that letter is not followed by
another letter.

#### Scenario: two references
- **GIVEN** the page text `Figure 1.4 and Figure 1.5`
- **WHEN** the page is annotated (page 5)
- **THEN** the text is
  `Figure 1.4 <!-- REF: Figure 1.4 → see PDF page 5 --> and Figure 1.5 <!-- REF: Figure 1.5 → see PDF page 5 -->`;
  likewise `Figure 1.4, which` and `Figure 1.4 to Figure 1.6` end the first reference at `1.4`

#### Scenario: panel letters
- **GIVEN** `Figure 2.3a and b show` or `(Fig. 5.1A to C).`
- **THEN** the reference is `Figure 2.3a and b` / `Fig. 5.1A to C`, as before

#### Negative constraints
- MUST NOT insert a marker inside a word.
- MUST NOT change table, box or CJK reference patterns.

### Requirement: A command line names a missing package in one line instead of a traceback

**Given** a Python ≥ 3.10 in which `pymupdf`, `pdfplumber`, `PIL` (Pillow) or `numpy` cannot be
imported, **when** any of the 22 CLIs that carry the Python-version guard is run (any
arguments, including `--help`), **then** stderr is exactly one line
`textbook-to-note: missing package(s): <pip names, comma-separated> - run: pip install -r requirements.txt (inside the tool's venv; AGENTS.md Step 2)`,
stdout is empty, the exit code is 2, and no traceback is printed.

**Given** all four are importable, **then** the check prints nothing and the CLI's output is
byte-identical to 1.0.0.

**Given** `scan_fix_negatives.py --verify-dark` runs without `requests`, **then** it prints one
line `textbook-to-note: --verify-dark needs the optional package requests - run: pip install requests`
and exits 2 instead of a traceback.

- MUST NOT install, download or import any package to perform the check.
- MUST name pip package names (`Pillow`, not `PIL`).
- The line is ASCII: it is printed before the CLI sets `errors="replace"`, so it must encode on any console (cp950, cp1252).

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
as "把這本書轉成你能讀的，收進書庫" check it for patient data unless it is a published book, convert it, ask how to go on, have every page looked at, redo what is wrong, write it into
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
- MUST NOT ask about anything but these: pages that may hold patient data (never for a published book), whether it is urgent, which route to take, permission to install an OCR
  engine, and the cost of sending pages.
- MUST NOT show any page to a model before the user has agreed and, unless it is a published book, the patient check has run.
- The documents MUST NOT prescribe which local redo route fits which kind of damage; they list the tools.

### Requirement: Pages that look like patient data are named before anything is sent

`converter/patient_check.py <pdf>` SHALL read the text of every page on this computer and name the pages that hold a chart
number, an ID number, a date-of-birth field, a name field or a phone number, and the pages it cannot check because they hold
fewer than 20 characters and are not blank. `--text FILE` adds page-marked text of the same PDF from a local OCR
engine. For the named pages it writes thumbnails with `look_yourself.html` to `OUTPUT_DIR/_patient_check/<name>/`, for the user.
Exit code: 0 nothing found or not searched, 1 something found or not checked, 2 not done.

The check is for slides, handouts, own scans, files from a hospital and files nobody can place. A published book is not searched, by this script
or by `look`: when the user says that it is one (`look --kind book`, remembered for the book), or when the file has 100 pages or more (`BOOK_PAGES`), at most 3 of 12
sampled pages are landscape and at most 3 are scans, and one of its first 12 pages holds an ISBN together with an imprint. `--kind other` searches it all the same.

#### Scenario: a published book
- **GIVEN** a 120-page PDF with an ISBN and a copyright line on page 4 and `MRN` on page 61
- **WHEN** `patient_check.py` or `look` runs
- **THEN** stdout says that it is a published book and why, page 61 is not named, and `look` asks about the cost only

#### Scenario: looks like a book, but nobody can be sure (failure case)
- **GIVEN** the same file as slides, as a scan, with 70 pages, or without the copyright line
- **WHEN** `patient_check.py` runs
- **THEN** page 61 is named as `chart number` and the exit code is 1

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
patient check (or that a published book is not searched), the cost of looking at every page and of typing out 3 in 10 or all of them, and the estimated share of a weekly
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

`look` SHALL write folders of consecutive pages: the page image, and a text file that holds the full instruction and
the page's text without the converter's comments. The model writes one answer file per page. The instruction is the measured
one and says that a table which has fallen apart is an error. Each further call takes the answers that are there and hands out what is missing.
Images SHALL have a long edge of 2,576 px, less where more than 4,784 patches of 28 px would result.

How many pages a folder holds SHALL follow from the pages (`next_batch`): their load, one for each Chinese character and a quarter for each other character, adds up to
at most 5,500 (`LOOK_LOAD`) and there are at most 7 (`LOOK_PAGES`); for `retype` 11,000 and 10. A page above the limit is alone. The height of a line of print is measured on the
image of the whole page (`line_height`). Below 16 px (`LINE_MIN`) the page SHALL be alone in its folder and be cut into the fewest parts, at most 9, on which a line is
18 px high; the parts overlap by 6% on each side and lie next to the image of the whole page as `part_NNNN_1.jpg` and so on, and `PROMPT.md` says how to use them.
The printed cost SHALL count the text of every page, and the parts by a sample of at most 24 pages.

#### Scenario: ordinary pages and small pages
- **GIVEN** 12 pages A4 with 5,300 characters each, or 16 pages of 360 x 540 points in 13-point type
- **WHEN** `look` hands them out
- **THEN** the folders hold 5, 5 and 2 pages, or 7, 7 and 2

#### Scenario: a spread, a large sheet and ordinary pages in one book
- **GIVEN** nine pages: 3 is a spread and 6 an A3 sheet, both in 8-point type, 8 an A3 sheet in 22-point type
- **WHEN** `look` hands them out
- **THEN** the folders hold 1-2, 3, 4-5, 6 and 7-9; only pages 3 and 6 are cut, and every word of them stands whole on a part

#### Scenario: a scanned spread (failure case)
- **GIVEN** a spread as a picture without text, on a sheet of any size
- **WHEN** it is handed out
- **THEN** it is cut like the printed one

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
- MUST NOT hand out more than 7 pages to look at, or 10 to type out, in one folder.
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
