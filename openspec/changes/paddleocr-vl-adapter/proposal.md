# paddleocr-vl-adapter

Tier 1 (additive, opt-in, default OFF, no routing change).

## Why

On a measured 20-page Traditional-Chinese scan set, PaddleOCR-VL 1.8 left 0.09% of characters
unread against Surya 0.17's 1.74%, with no repeated-garbage pages (Surya: 7 of 20). In-process
it runs at 1.3 pages/min; with its VLM served by vLLM the same 28 pages ran at ~26 pages/min
with text identical or >98.9% similar page by page, and the same accuracy scores.

## What changes

A second reference adapter, `converter/paddleocr_vl_adapter.py`, satisfies the existing adapter
contract (`docs/surya-adapter.md`). A user selects it by pointing `SURYA_ADAPTER` /
`SURYA_VENV_PY` at it. `PADDLEOCR_VL_SERVER_URL` points it at a vLLM server.

## Not doing

- No change to OCR routing, `--force-surya`, or which engine runs by default.
- No language detection / automatic engine choice.
- No Simplified-to-Traditional conversion of the output.
- No bundled vLLM/WSL setup beyond the documented command.

## Risk

None for existing users: the file is not imported or selected anywhere. A wrong adapter would
only affect a user who opted in.

## Affected specs

- `openspec/specs/conversion/spec.md` — added requirement (adapter)
