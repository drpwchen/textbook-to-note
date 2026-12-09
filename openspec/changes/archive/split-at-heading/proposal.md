# split-at-heading

Tier 1 — drafted 2026-12-02, approved by the maintainer 2026-12-09 (release go-ahead), shipped in 0.9.0.

## Why

`split_by_bookmarks()` resolves every level-1/2 bookmark to the `<!-- page N -->` line of
its page, so a chapter file starts at the top of the page its heading is on. When the previous
chapter ends mid-page, that page's first lines (the previous chapter's last sentence) are
written into the *next* file. A search index that chunks file by file cannot rejoin them:
the sentence becomes two fragments, each citing one page.

Measurement (obsidian-vault-search r1201-27, 2026-12-01, live corpus): a heuristic scan of
15,828 adjacent chapter-file pairs found **153** pairs (28 books) where file A ends without
sentence punctuation and file B starts lower-case; 4 of 4 real cases and 1 synthetic case
failed a "every chunk holding part of the sentence cites every page the sentence is on" check.

## What changes

- The split point of a chapter is the line of its heading **inside** the bookmark's page, not
  the page's marker line. Text above the heading on that page stays in the previous file.
- The new file begins with a copy of that page's marker, then the heading line. The previous
  file keeps the original marker followed by the carried-over text. So the page is shared by
  two adjacent files: `pdf_page_end` of A = `pdf_page_start` of B = N.
- Validator: that one shared page is not a `page_overlap`.
- `T2N_SPLIT_AT_HEADING=0` restores today's output byte for byte.

## Not doing

- Not changing which bookmarks become files, file names, or numbering.
- Not cutting a bookmark whose neighbour pages do not increase (out-of-order), whose previous
  file is not written today, or whose only text above the heading is a chapter label / bare page
  number: those keep the page-top split. A run of same-page bookmarks is cut once, at its first
  heading, and writes the same files as today.
- Not touching `detect_chapters()` (pattern split), `_force_split()` or the EPUB splitter.
- Not fuzzy-matching titles: a title is located only by exact normalised equality of a line
  (or 2-3 wrapped lines). No match → page-top split as today.
- Not changing `full_text.md`, any QC threshold, or table/figure behaviour.

## Risk

Changes default-ON output for books where a chapter starts mid-page (text moves between
adjacent files; file names and numbering do not change). Needs the corpus measurement
(in the run report: before/after per affected book, unaffected books byte-identical).
Downstream indexes must be rebuilt for the affected books. A consumer that assumes page
ranges of adjacent files never touch breaks; the in-repo validator is updated for that.

## Affected specs

- `openspec/specs/conversion/spec.md` — added requirement; `page_overlap` wording modified
