## ADDED Requirements

### Requirement: A page with its own text is not treated as a scan

When a page has at least one raster, none covering 92% or more of the page, and more than half of
its text characters lie outside every raster, the system SHALL match the figure by caption and
raster geometry, whatever the number of text blocks.

#### Scenario: One picture and a few paragraphs
- **GIVEN** the bundled sample, whose PDF page 21 has one raster and 9 text blocks
- **WHEN** Fig 1.15 is extracted
- **THEN** the status is `pass` and the crop contains the whole raster

#### Scenario: A scan with OCR text over it (failure case)
- **GIVEN** a page image covering 80% of the page with its text lying over that image
- **WHEN** the backend is selected
- **THEN** it is the scanned-page backend, as before

**Negative constraints**
- MUST NOT change the backend of a page that has a raster covering 92% or more of it.

### Requirement: Body text is not returned as a figure

When the scanned-page backend runs on a page whose text does not lie over a raster, the system SHALL
refuse a crop that contains a body paragraph: a text block with at least 3 lines of
`PROSE_LINE_MIN` (35) characters or more, more than half of it inside the crop.

#### Scenario: Caption with no picture
- **GIVEN** a born-digital page with a caption and body paragraphs and no raster
- **WHEN** that figure is extracted
- **THEN** the status is `fail`, `file` is null and the reason names `text_bleed`

**Negative constraints**
- MUST NOT apply this check where the text lies over a page scan: OCR text covers the whole page.

### Requirement: A running header is not part of a figure

The system SHALL NOT extend a crop to text that lies wholly within `PAGE_MARGIN_BAND` (50 pt) of
the page top and above the figure's picture.

#### Scenario: Header close above the picture
- **GIVEN** a header line ending at y = 36 and the picture starting at y = 55
- **WHEN** the figure is extracted
- **THEN** the crop holds the whole picture and not the header

### Requirement: A picture beyond a body paragraph belongs to something else

When a caption owns several rasters, the system SHALL leave out a raster that a body paragraph (at
least 3 lines of `PROSE_LINE_MIN` characters or more) separates from the raster nearest the caption.

#### Scenario: QR code two paragraphs above the figure
- **GIVEN** the bundled sample, PDF page 16
- **WHEN** Fig 1.11 is extracted
- **THEN** the status is `pass` and the crop holds the figure's raster and neither of the other two

#### Scenario: Panels with short labels between them (failure case)
- **GIVEN** two rasters above one caption with a one-line label between them
- **WHEN** the figure is extracted
- **THEN** both rasters are in the crop
