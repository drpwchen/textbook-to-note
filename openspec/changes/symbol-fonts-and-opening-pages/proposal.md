# symbol-fonts-and-opening-pages

## Why

Two faults in converted books that reading the text does not reveal.

1. **`<`, `>`, `≤`, `≥`, `±`, `−`, `×`, `=` disappear from born-digital books.** Some publisher fonts name
   their glyphs privately (`/H11021` is drawn as `<`, `/C20` as `≤`) and carry no Unicode table.
   PyMuPDF then returns the raw character code, which is a control character, and `clean_text()`
   removes control characters. "PaCO2 < 25 mmHg" was filed as "PaCO2 25 mmHg", "−2" as "2".
   The same fonts reuse standard names for other shapes, so `=` was filed as `¼`, `+` as `þ` and
   the prime of 5′ as the digit 0. In tables pdfplumber printed `(cid:2)`.
2. **The opening page of a chapter is cited one page too high.** When a book has no usable outline
   the split falls back to heading patterns and starts a file at the heading line, without the
   `<!-- page N -->` marker above it. The text up to the next marker then has no page of its own,
   and the manifest (and the search index) call it page N+1. A chapter shorter than a page has
   no page number at all.

## What changes

- The missing entries are added to such fonts' ToUnicode tables in memory before the first page is
  read. Text, column order and tables all get the drawn character.
- Pattern splits start every chapter file with the marker of the page its heading is on.
- `--resplit` gives the same marker to split files it carries over unchanged.

## Not doing

- No guessing: a private glyph name whose drawn shape was not checked stays as it is, and the
  conversion says so.
- No OCR, no reading of glyph shapes at run time, no change to OCR'd pages.
- Books already in a library do not change until they are converted or split again.
- The Docling rung (`T2N_DOCLING=1`) opens the PDF itself and is not repaired.
- No table threshold is touched.

## Risk

Default ON, because the output it replaces is wrong. A wrong table entry would put a wrong sign into
a dose, so each entry was checked against the glyph's outline, and `C…` names apply only to the
font families in which they were checked. `T2N_SYMBOL_FONTS=0` restores the previous output.

Tier 1. Not on the Tier 2 list: no OCR routing, table gate or threshold changes.

## Affected specs

- `openspec/specs/conversion/spec.md` — two added
