#!/usr/bin/env python
"""rapidocr_adapter.py — OCR adapter for computers without a graphics card (opt-in).

Plugs into the same boundary as `surya_adapter.py` (contract: `docs/surya-adapter.md`):

    python -m venv ocr-venv                                  # its own venv, not the converter's
    ocr-venv/bin/python -m pip install rapidocr onnxruntime  # Scripts/python on Windows
    export SURYA_VENV_PY=/path/to/ocr-venv/bin/python
    export SURYA_ADAPTER=/path/to/textbook-to-note/converter/rapidocr_adapter.py

RapidOCR runs the PaddleOCR text-line models with onnxruntime on the processor. It reads lines of
text and nothing else: no tables, no headings. Speed and error rate: `docs/surya-adapter.md`.

The caller renders at 300 DPI (3,300 px high). The engine shrinks such an image itself and then reads
whole lines as nonsense: 1-15% of the words of 8 test pages were lost. Shrunk here first, seven of them lost
0-0.6% and one 3.8%.
"""
from __future__ import annotations

import json
import os
import sys

LONG_EDGE = 2000   # px, the engine's own limit (Global.max_side_len)


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: rapidocr_adapter.py <image> [<image> ...]", file=sys.stderr)
        return 2
    # stdout carries JSON Lines only; whatever the engine prints or logs goes to stderr
    out = os.fdopen(os.dup(1), "w", encoding="utf-8", newline="\n")
    os.dup2(2, 1)
    import numpy as np
    from PIL import Image
    from rapidocr import RapidOCR

    engine = RapidOCR()
    for path in argv:
        with Image.open(path) as im:
            im = im.convert("RGB")
        scale = max(1.0, max(im.size) / LONG_EDGE)
        if scale > 1:
            im = im.resize((round(im.width / scale), round(im.height / scale)), Image.Resampling.LANCZOS)
        res = engine(np.asarray(im)[:, :, ::-1])   # the engine expects BGR
        blocks = []
        for box, text in zip(res.boxes if res.boxes is not None else [], res.txts or []):
            xs, ys = [float(p[0]) * scale for p in box], [float(p[1]) * scale for p in box]
            blocks.append({"text": text, "bbox": [min(xs), min(ys), max(xs), max(ys)]})
        out.write(json.dumps({"fixture": os.path.basename(path), "blocks": blocks}, ensure_ascii=False) + "\n")
        out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))   # any exception: traceback on stderr, exit 1, the batch fails
