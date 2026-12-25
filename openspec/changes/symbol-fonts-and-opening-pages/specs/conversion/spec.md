## ADDED Requirements

### Requirement: Glyphs of known symbol fonts keep their character

Before the first page of a text-layer PDF is read, the system SHALL complete, in memory, the
ToUnicode table of every simple font (Type1, MMType1, TrueType, Type3) whose `/Differences` names a
glyph listed in `converter/symbol_fonts.py`. Mathematical and European Pi names (`H…`, `HS…`, `HV…`, `L…`) apply in
every font; `C…` and `g…` names and re-used standard names (`onequarter` drawn as `=`) apply only in
the font families listed there. A listed font that names no glyphs and uses `WinAnsiEncoding` is read with
that encoding's names. Default ON; `T2N_SYMBOL_FONTS=0` disables it.

#### Scenario: A comparison sign without a Unicode table
- **GIVEN** a PDF whose font has `/Differences [2 /H11021]`, no `/ToUnicode`, and a page reading
  "PaCO2", code 2 in that font, "25 mmHg"
- **WHEN** it is converted
- **THEN** the markdown contains "<" between "PaCO2" and "25 mmHg"

#### Scenario: Each sign
- **GIVEN** the names `H11021 H11022 H11349 H11350 H11006 H11002 H11001 H11003 H11005`
- **WHEN** a page drawn with them is converted
- **THEN** the markdown contains `< > ≤ ≥ ± − + × =` in that order

#### Scenario: A standard name drawn as another shape
- **GIVEN** a font whose name ends in `AdvP4C4E74`, with `/Differences [188 /onequarter]` and a
  ToUnicode table that maps code 188 to `¼`
- **WHEN** the page is converted
- **THEN** the markdown contains `=` and no `¼`

#### Scenario: A listed font without glyph names
- **GIVEN** a font whose name ends in `AdvP4C4E74`, with `/Encoding /WinAnsiEncoding` and code 188 on the page
- **WHEN** the page is converted
- **THEN** the markdown contains `=` and no `¼`

#### Scenario: The same names in another font
- **GIVEN** a font named `AdvP4C4E46` with `/Differences [2 /C20]`, and a Helvetica font with
  `/Differences [188 /onequarter]`
- **WHEN** the page is converted
- **THEN** no `≤` is written for the first and `¼` stays `¼` for the second

#### Scenario: A table cell
- **GIVEN** a ruled table with code 2 of the first scenario's font in a cell
- **WHEN** the table is extracted by pdfplumber
- **THEN** the cell contains `<` and not `(cid:2)`

#### Scenario: A name nobody has checked
- **GIVEN** a font with `/Differences [2 /H99999]`
- **WHEN** the book is converted
- **THEN** the text is the same as with `T2N_SYMBOL_FONTS=0`, and the conversion prints one line that
  names `H99999`

#### Scenario: Switched off
- **GIVEN** `T2N_SYMBOL_FONTS=0`
- **WHEN** any of the PDFs above is converted
- **THEN** the output is what it was before this change

**Negative constraints**
- The source PDF MUST NOT be written: its bytes and modification time are unchanged.
- A usable value in the PDF's own ToUnicode table MUST NOT be replaced for a private name (`H…`, `C…`, `L…`, `g…`).
- A glyph MUST NOT be mapped from its name's pattern alone; only listed names are.

### Requirement: A pattern split keeps the page of each chapter's opening text

When chapters are detected by heading pattern (no usable outline), every chapter file SHALL begin with
the `<!-- page N -->` marker of the page its heading is on. When text stands between the marker and
the heading, the marker is copied and the previous file keeps its own; when nothing but blank lines
does, the marker line moves to the new file.

#### Scenario: Heading in the middle of a page
- **GIVEN** `<!-- page 9 -->`, "tail of chapter one", "Chapter 2", "opening text", `<!-- page 10 -->`
- **WHEN** the text is split by pattern
- **THEN** the chapter 2 file begins with `<!-- page 9 -->` followed by "Chapter 2", and the previous
  file still ends with `<!-- page 9 -->` and "tail of chapter one"

#### Scenario: Heading at the top of a page
- **GIVEN** `<!-- page 9 -->` followed directly by "Chapter 2"
- **WHEN** the text is split by pattern
- **THEN** `<!-- page 9 -->` is in the chapter 2 file only

#### Scenario: Manifest
- **GIVEN** either split above
- **WHEN** the book is resplit and validated
- **THEN** the chapter 2 entry has `pdf_page_start` 9 and there is no `page_overlap` error

#### Scenario: Split files carried over
- **GIVEN** a book folder without a usable PDF, whose `ch02` file starts with text and whose `ch01`
  file has `<!-- page 9 -->` as its last marker
- **WHEN** it is resplit
- **THEN** the carried `ch02` file begins with `<!-- page 9 -->`

#### Scenario: Carried files without any marker
- **GIVEN** a carried file without a marker between the last `<!-- page 9 -->` and the end or the next
  marker (page 9 or 10)
- **WHEN** the book is resplit
- **THEN** the file gets `<!-- page 9 -->` if all the text from that marker to the next is at most 10,000
  characters, and no marker if it is longer (files left over from another conversion)

#### Scenario: No page numbers at all
- **GIVEN** a book without any page marker (an epub), or text in front of the first marker of the book
- **WHEN** it is split or carried over
- **THEN** no marker is added

**Negative constraints**
- Apart from the added or moved marker lines no line MUST be lost, added or reordered.
- A carried file with its own `Source:` line (one PDF per chapter) MUST NOT get a marker from its
  neighbour.
