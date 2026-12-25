# Tasks — symbol-fonts-and-opening-pages

## Implementation
- [x] `converter/symbol_fonts.py`, called by `convert_pdf()` for PyMuPDF and pdfplumber → Glyphs of known symbol fonts
- [x] one printed line for unchecked names → Glyphs of known symbol fonts
- [x] `split_into_chapters()` pattern branch → A pattern split keeps the page
- [x] `resplit.py` carried files → A pattern split keeps the page

## Verification
- [x] one test per scenario, red on the previous code
- [x] corpus measurement: every source PDF, repair off against on, only listed replacements

## Ship
- [x] `CHANGELOG.md`, README, `docs/versioning.md`
- [ ] version and tag (release), then archive
