# conversion — delta for split-at-heading

## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: The validator fails a book whose split breaks the contract

(restated in full in `openspec/specs/conversion/spec.md`; only this check changes)

`page_overlap` SHALL NOT be reported for two adjacent files of one folder and source PDF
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
