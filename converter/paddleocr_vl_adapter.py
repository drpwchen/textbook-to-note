#!/usr/bin/env python
"""paddleocr_vl_adapter.py — OCR adapter for PaddleOCR-VL 1.8 (opt-in; Traditional-Chinese scans).

Plugs into the same boundary as `surya_adapter.py` (contract: `docs/surya-adapter.md`):

    export SURYA_VENV_PY=/path/to/paddle-venv/bin/python     # Scripts/python.exe on Windows
    export SURYA_ADAPTER=/path/to/textbook-to-note/converter/paddleocr_vl_adapter.py

Nothing selects this adapter by default; `--force-surya` / the OCR routing are unchanged.
Use it for books where the page language is Traditional Chinese — on a measured 20-page
Traditional-Chinese scan set it left 0.09% of characters unread against Surya 0.17's 1.74%,
and produced no repeated-garbage pages (Surya: 7 of 20).

**Page-level output.** The whole page is one block (bbox = the full image), in PaddleOCR-VL's
own reading order, so the caller's column split has nothing to reorder: the engine's order is
kept. HTML tables become pipe-separated lines; `<img>` markers (figures) are dropped, and their
boxes are sent as `figures`: the engine does not read labels inside a figure.

**Serving.** Without `PADDLEOCR_VL_SERVER_URL` the VLM runs in-process (paddle backend,
~1.3 pages/min, 8 GB VRAM). With it, the VLM is served by vLLM and this adapter only runs the
layout model — measured ~26 pages/min on the same pages with identical text:

    vllm serve <PaddleOCR-VL-1.8 dir> --served-model-name PaddleOCR-VL-1.8-0.9B \
        --trust-remote-code --max-num-batched-tokens 16384 \
        --no-enable-prefix-caching --mm-processor-cache-gb 0 \
        --gpu-memory-utilization 0.45 --max-model-len 16384
    export PADDLEOCR_VL_SERVER_URL=http://127.0.0.1:8118/v1

(vLLM has no native-Windows build: run it in WSL2 and point the URL at it.)

Simplified characters: 1.8 occasionally emits a Simplified glyph inside a Traditional page
(題/礙/縮/壓/時 seen). The adapter does not convert them — a blanket Simplified-to-Traditional
pass rewrites legitimate characters too — so check a converted book for them separately.
"""
from __future__ import annotations

import html as _html
import json
import os
import re
import sys
from html.parser import HTMLParser

_BLOCK_TAGS = {"div", "p", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "table"}
_CELL_TAGS = {"td", "th"}
_DROP_TAGS = {"script", "style"}


class _Flatten(HTMLParser):
    """Engine markdown/HTML -> plain text. `<img>` is dropped, `<br>` and block tags are
    line breaks, a `<tr>` is one line with cells joined by ` | `."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self._skip = 0
        self._cell_open = False

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in _DROP_TAGS:
            self._skip += 1
        elif self._skip:
            return
        elif tag == "img":
            return
        elif tag == "br":
            self.out.append("\n")
        elif tag == "tr":
            self._cell_open = False
        elif tag in _CELL_TAGS:
            if self._cell_open:
                self.out.append(" | ")
            self._cell_open = True
        elif tag in _BLOCK_TAGS:
            self.out.append("\n")
            self._cell_open = False

    def handle_startendtag(self, tag, attrs):
        if tag.lower() == "br" and not self._skip:
            self.out.append("\n")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in _DROP_TAGS:
            self._skip = max(0, self._skip - 1)
        elif self._skip:
            return
        elif tag == "tr" or tag in _BLOCK_TAGS:
            self.out.append("\n")
            self._cell_open = False

    def handle_data(self, data):
        if not self._skip:
            self.out.append(data)


def clean_markdown(raw: str) -> str:
    """Engine page markdown -> corpus text. Never raises: malformed markup degrades to its
    tag-stripped text, because losing one page's markup is recoverable and a failed batch
    is not."""
    if not raw:
        return ""
    raw = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", raw)  # markdown images
    try:
        p = _Flatten()
        p.feed(raw)
        p.close()
        out = "".join(p.out)
    except Exception:
        out = _html.unescape(re.sub(r"<[^>]*>", " ", raw))
    out = out.replace("\r\n", "\n").replace("\r", "\n")
    out = re.sub(r"[ \t ]+", " ", out)
    out = "\n".join(line.strip() for line in out.split("\n"))
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def _emit(fixture: str, blocks: list[dict], figures: list) -> None:
    obj = {"fixture": fixture, "blocks": blocks}
    if figures:
        obj["figures"] = figures
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")


# Layout classes the engine crops out as pictures without reading what is inside them.
_FIGURE_LABELS = {"image", "chart", "header_image", "footer_image"}


def _figures(res) -> list:
    """[x0, y0, x1, y1] of every figure on the page. The text is what counts: a result without a
    usable block list means no figure notes, not a failed page."""
    try:
        return [[float(v) for v in b.bbox[:4]] for b in res["parsing_res_list"]
                if b.label in _FIGURE_LABELS]
    except (KeyError, TypeError, AttributeError, ValueError):
        return []


def _page_markdown(res) -> str:
    md = res.markdown
    if isinstance(md, dict):
        return md.get("markdown_texts") or ""
    return str(md)


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: paddleocr_vl_adapter.py <image> [<image> ...]", file=sys.stderr)
        return 2

    # Imported here so the pure helpers above are importable without a paddle install.
    from PIL import Image
    from paddleocr import PaddleOCRVL

    url = os.environ.get("PADDLEOCR_VL_SERVER_URL")
    kw = {"pipeline_version": "v1.8"}
    if url:
        kw.update(vl_rec_backend="vllm-server", vl_rec_server_url=url)
    print(f"[paddleocr-vl-adapter] {len(argv)} page(s); VLM="
          f"{url or 'in-process (set PADDLEOCR_VL_SERVER_URL to use a vLLM server)'}",
          file=sys.stderr)
    pipe = PaddleOCRVL(**kw)

    for path in argv:
        name = os.path.basename(path)
        with Image.open(path) as im:
            w, h = im.size
        results = list(pipe.predict(path))
        if len(results) != 1:
            # one image in, one page out; anything else would misalign text and page numbers
            print(f"[paddleocr-vl-adapter] {name}: engine returned {len(results)} results "
                  f"for 1 image — refusing to guess the alignment", file=sys.stderr)
            return 1
        text = clean_markdown(_page_markdown(results[0]))
        _emit(name, [{"text": text, "bbox": [0, 0, w, h]}] if text else [], _figures(results[0]))
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # non-zero exit == the caller fails the batch, by contract
        import traceback

        traceback.print_exc(file=sys.stderr)
        print(f"[paddleocr-vl-adapter] FATAL: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)
