# conversion — delta for paddleocr-vl-adapter

## ADDED Requirements

### Requirement: A PaddleOCR-VL 1.8 adapter satisfies the OCR adapter contract
`converter/paddleocr_vl_adapter.py` SHALL, given image paths, print one JSON line per image to
stdout in input order, with `fixture` equal to the filename, and nothing else on stdout.

#### Scenario: a text page
- **GIVEN** a page image the engine reads as text with an HTML table and an `<img>` marker
- **WHEN** the adapter processes it
- **THEN** its single block has the page text with table rows as ` | `-joined lines, no image
  marker, and `bbox` `[0, 0, width, height]` of the image

#### Scenario: a page with no text
- **GIVEN** a figure-only page
- **WHEN** the adapter processes it
- **THEN** a line is still emitted with `"blocks": []`

#### Scenario: engine misalignment
- **GIVEN** the engine returns other than one result for one image
- **WHEN** the adapter processes it
- **THEN** it exits non-zero and emits no guessed text

#### Scenario: served VLM
- **GIVEN** `PADDLEOCR_VL_SERVER_URL` is set
- **WHEN** the engine is constructed
- **THEN** it uses the `vllm-server` backend at that URL; unset, it runs in-process

**Negative constraints**
- The system MUST NOT select this adapter unless the user sets `SURYA_ADAPTER` to it.
- The adapter MUST NOT rewrite Simplified characters to Traditional.
