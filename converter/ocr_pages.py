"""Per-page checks and bookkeeping for the OCR path (`surya_ocr_pdf()` in convert.py).

All of it is opt-in; with no flag set convert.py calls nothing here that changes its output:

    T2N_OCR_PAGE_GUARD=1     withhold text for a page without ink, cut passages the engine repeats
    T2N_OCR_FIGURE_NOTES=1   say on the page that labels inside its figures were not read
    T2N_OCR_RESUME=1         keep finished pages on disk, continue there after an interruption
    T2N_OCR_BATCH_PAGES=N    pages per adapter call (default 20)

Spec: openspec, conversion, "Invented and repeated OCR text can be kept out" and the three after it.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

REPORT = "_ocr_report.json"
RESUME = "_ocr_resume.jsonl"

# Ink: on 53 measured pages (photographed, faint, scanned, born-digital) the two blank ones have
# 0.0000 ink, show-through included; the faintest printed page has 0.0053.
INK_DELTA = 0.4
INK_MIN = 0.0002
MAX_PIXELS = 178_956_970    # Pillow raises DecompressionBombError above this
OVERSIZE_LONG_EDGE = 5000   # 300 dpi on a page of 16.7 inches
INK_LONG_EDGE = 1170        # about 100 dpi for A4
INK_MARGIN = 0.05           # scanner edges and shadows are not print

REPEAT_TIMES = 10
REPEAT_TIMES_CELLS = 20      # copies in table cells or on lines of their own: real tables do repeat
REPEAT_MIN_CHARS = 60
REPEAT_WITHHOLD = 0.3       # share of the page's characters
_IGNORED = re.compile(r"[\s|#*\-_=.·…:]")
_REPEAT = re.compile(r"(.{2,40}?)\1{%d,}" % (REPEAT_TIMES - 1), re.S)

FIGURE_MIN_AREA = 0.01


def flag(name: str) -> bool:
    return os.environ.get(name, "0") == "1"


def batch_pages(default: int) -> int:
    try:
        n = int(os.environ.get("T2N_OCR_BATCH_PAGES", ""))
    except ValueError:
        return default
    return n if n > 0 else default


def render(page, dpi: int):
    """The page as a pixmap at `dpi`; one that Pillow would refuse to open (a scan placed on a page of 100 inches)
    with OVERSIZE_LONG_EDGE pixels on the long edge."""
    w, h = page.rect.width, page.rect.height
    if w * h * (dpi / 72) ** 2 <= MAX_PIXELS:
        return page.get_pixmap(dpi=dpi)
    z = OVERSIZE_LONG_EDGE / max(w, h)
    return page.get_pixmap(matrix=type(page.transformation_matrix)(z, z))


def ink_fraction(image_path: str) -> float:
    """Share of the page's pixels that clearly differ from the paper, in either direction."""
    import numpy as np
    from PIL import Image
    with Image.open(image_path) as im:
        im = im.convert("RGB")
        k = max(im.size) // INK_LONG_EDGE
        if k > 1:
            im = im.reduce(k)
    a = np.asarray(im, dtype=np.int16)
    h, w = a.shape[:2]
    a = a[int(h * INK_MARGIN):h - int(h * INK_MARGIN), int(w * INK_MARGIN):w - int(w * INK_MARGIN)]
    if a.size == 0:
        return 1.0  # nothing measured: never call it blank
    paper = np.percentile(a, 90, axis=(0, 1))
    limit = INK_DELTA * np.maximum(paper, 255 - paper)
    return float((np.abs(a - paper) > limit).any(axis=2).mean())


def find_repeats(text: str) -> list[tuple[int, int, int]]:
    """(start, end of the first copy, end) in `text` of every passage repeated over and over."""
    keep = [i for i, c in enumerate(text) if not _IGNORED.match(c)]
    squeezed = "".join(text[i] for i in keep)
    out = []
    for m in _REPEAT.finditer(squeezed):
        unit = m.group(1)
        if m.end() - m.start() < REPEAT_MIN_CHARS or len({c for c in unit if c.isalpha()}) < 2:
            continue
        if set(unit.upper()) <= set("N/A"):
            continue
        times = (m.end() - m.start()) // len(unit)
        between = text[keep[m.start()]:keep[m.end() - 1]]
        if times < REPEAT_TIMES_CELLS and between.count("|") + between.count("\n") >= times - 1:
            continue
        out.append((keep[m.start()], keep[m.start() + len(unit) - 1] + 1, keep[m.end() - 1] + 1))
    return out


def guard_page(page: int, text: str, ink: float) -> tuple[str, dict | None]:
    """The text to write for this page, and a report entry when it is not the engine's text."""
    if not text.strip():
        return text, None

    def withheld(reason):
        return (f"<!-- ⚠️ OCR: page {page} withheld ({reason}); see the PDF -->",
                {"page": page, "action": "withheld", "reason": reason, "engine_text": text})

    if ink < INK_MIN:
        return withheld("blank page")
    runs = find_repeats(text)
    if not runs:
        return text, None
    if sum(e - s for s, _, e in runs) >= REPEAT_WITHHOLD * len(text.strip()):
        return withheld("repeated text")
    cut = text
    for _, first_end, end in reversed(runs):
        cut = cut[:first_end] + cut[end:]
    return (f"<!-- ⚠️ OCR: page {page} repeated itself; cut to one copy, text may be missing; see the PDF -->\n{cut}",
            {"page": page, "action": "cut", "reason": "repeated text", "engine_text": text})


def unread_figures(obj: dict, page_w: float, page_h: float) -> int:
    """How many figures on the adapter's line are big enough to hold labels."""
    n = 0
    for box in obj.get("figures") or []:
        try:
            x0, y0, x1, y1 = (float(v) for v in box[:4])
        except (TypeError, ValueError):
            continue
        n += (x1 - x0) * (y1 - y0) >= FIGURE_MIN_AREA * page_w * page_h
    return n


def figure_note(n: int) -> str:
    return (f"<!-- OCR: {n} figure(s) on this page; labels and numbers inside were not read; "
            f"see the PDF -->")


def _sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class Resume:
    """Finished pages of one OCR run: the adapter's own JSON line for each, and what was measured on
    the page image (`meta`), so a finished page needs neither the engine nor a new image."""

    def __init__(self, folder: Path, pdf: str, pages: int, dpi: int, adapter):
        self.path = Path(folder) / RESUME
        self.head = {"pdf_sha256": _sha256(pdf), "pages": pages, "dpi": dpi,
                     "adapter_sha256": _sha256(adapter)}
        self.pages: dict[str, dict] = {}    # fixture name -> {"fixture", "meta", "line"}
        if self._load():
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.head) + "\n", encoding="utf-8")

    def _load(self) -> bool:
        try:
            raw = self.path.read_text(encoding="utf-8", errors="replace")
            first, *rest = raw.split("\n")
            if json.loads(first) != self.head:
                return False
        except (OSError, ValueError):
            return False
        for line in rest:
            try:
                rec = json.loads(line)
                rec["meta"], rec["line"]
                self.pages[rec["fixture"]] = rec
            except (ValueError, KeyError, TypeError):
                continue                    # the line that was being written when the run died
        if not raw.endswith("\n"):          # do not glue the next page to it
            with open(self.path, "a", encoding="utf-8") as f:
                f.write("\n")
        return True

    def add(self, line: str, metas: dict[str, dict]) -> None:
        try:
            name = json.loads(line)["fixture"]
            rec = {"fixture": name, "meta": metas[name], "line": line.strip()}
        except (ValueError, KeyError, TypeError):
            return                          # not one of our pages: the caller counts and reports it
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def done(self) -> None:
        self.path.unlink(missing_ok=True)
