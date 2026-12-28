"""
Page check: put pages of a converted book next to their text, record what was found, repair pages.

Conversion cannot tell whether a PDF's text layer says what is printed on the page. Somebody who
can see (an AI agent, or you) has to look. This script hands out the pages, keeps the record and
replaces single pages; it never judges a page and never calls a model or the network.

Usage (<book> is a folder name under OUTPUT_DIR; page lists look like 3,10-12):
    python page_check.py look <book> [--kind book|other] [--hold LIST] [--no-patient-data] [--user-agreed] [--batches N]
    python page_check.py retype <book> [--pages LIST] [--batches N] [--how "model name"]
    python page_check.py settle <book> --pages LIST --as good|doubt
    python page_check.py pages <book> [--pages LIST] [--seed N] [--pdf-only] [--user-agreed]
    python page_check.py record <book> --looked LIST --bad none
    python page_check.py status [<book>]
    python page_check.py replace <book> --pages LIST --from pages.md --how "engine name"
    python page_check.py give-up <book> --pages LIST

The page look: every page once, by a cheap model, then only the pages with errors typed out again.
`look` first prints what sending the pages costs; nothing is handed out before --user-agreed. Slides, handouts, own
scans and files nobody can place are checked for patient data on this computer before that; a published book is not. Then each call collects the answers that are there and writes the next
folders OUTPUT_DIR/_page_check/<book>/look_NN/ (about 5 ordinary pages, fewer with much
text, more with little; a page whose print would be too small is cut into parts; with a PROMPT.md). Pages called wrong are
redone with `retype` (folders type_NN/, up to 10 pages, for a model) or with a local engine and `replace`;
`look` then hands them out once more. Call it until it prints `checked`.

A smaller check: `pages`, `record`. `pages` writes OUTPUT_DIR/_page_check/<book>/page_NNNN.png + .txt and pdf/<book>_pages.pdf.
Without --pages it picks 20: one random page from each twelfth of the book, and the 8 pages
least like the rest of the same book. The record is OUTPUT_DIR/<book>/_page_check.json; it counts
only for the exact full_text.md it was made for.

Exit code: 0 done (`status`, `look`: checked), 1 `status`: unchecked, `look`: pages are still to be looked at or
redone, 2 not done (the reason is printed; after "another program may have it open", run the same command
again), 3 the user has to agree first (`look`, `retype`; `pages` beyond 60 page images for one book).
"""

import sys
if sys.version_info < (3, 10):  # before anything that needs 3.10 is evaluated
    sys.stderr.write("textbook-to-note needs Python 3.10 or newer (this is %d.%d.%d)\n"
                     % sys.version_info[:3])
    sys.exit(2)

import argparse
import hashlib
import json
import math
import os
import random
import re
import statistics
import tempfile
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from shared.config import OUTPUT_DIR, PDF_ROOTS  # noqa: E402  (also names missing packages)

import pymupdf  # noqa: E402

import page_prompts  # noqa: E402
import patient_check  # noqa: E402

RECORD = "_page_check.json"
WORK_DIR = "_page_check"      # OUTPUT_DIR/_page_check/<book>/ : images and texts, regenerable
PARTS = 12                    # random pages: one from each of this many equal parts of the book
ODD = 8                       # further pages: the ones least like the rest of the book
ODD_SHORT = 3                 # at most this many of them with next to no text (under a tenth of the
                              # book's median page): blank and title pages are always unlike the rest
                              # and took 8 of 8 places in many of 50 real books
RELOOK = 12                   # replaced pages that must be looked at again (all, when fewer)
IMAGE_LIMIT = 60              # page images per book and check before the user has to agree
LONG_EDGE = 2576              # px, and at most
IMAGE_TOKENS = 4784           # patches of 28 px: the most a Claude model takes in. At 1,100 px a lost "not" was
                              # found on 16 of 24 pages, at this size on 21
TOKENS_PER_PAGE = 7000        # to look at one page: image, text and instruction
TOKENS_TYPED = 1300           # to type one page out, output tokens
# How many pages go into one folder. Load: Chinese characters, and a quarter of all other characters, about one token
# each. The middle page of 2,252 from 450 medical books has 1,070.
LOOK_LOAD = 5500              # per folder of `look`: 5 ordinary pages. Ten handed to a cheap model at once: wrong pages
                              # found 26 of 42, one by one with the instruction on each and 5 a folder: 39 of 42
LOOK_PAGES = 7                # and at most. The same pages by this rule, most of them 7 a folder: 38 of 42
TYPE_LOAD, TYPE_PAGES = 11000, 10    # the same for `retype`: 10 ordinary pages, never more
LOAD_UNKNOWN = 1070           # a page without text of its own (a scan before OCR)
# How large the print is on the image: the height of a line of print in px, about 0.76 of the type size.
LINE_MIN = 16                 # below this the page is cut into parts. From 17 px on errors were found as well as on
                              # larger print (24 of 25 up to 18 px); at about 11 px a lost "not" on 16 of 24 pages.
                              # Of 700 book pages 5 are below
LINE_GOOD = 18                # px a line has to reach on the parts
MOST_PARTS = 9
OVERLAP = 0.06                # of a part, on each side: a line on the cut is whole on one of the two
SHORTER = 0.7                 # new text below this share of the old: a column may be missing
SHORTER_MIN = 300             # characters the old text needs for that
US_LOOK, US_LOOK_LOAD, US_LOOK_PART = 0.00146, 0.0000002, 0.0006    # Haiku 5.5: a page, its load, each part of a page
US_TYPE, US_TYPE_LOAD, US_TYPE_PART = 0.0112, 0.000017, 0.012       # Sonnet 5.6; list prices, December 2026. Measured:
US_SEEN = 0.0016, 0.023       # US$ per page looked at and typed out, at a load of 690
SAMPLE = 24                   # pages measured for the cost
PLAN_LOOK, PLAN_TYPE = (0.1, 0.6), (1.4, 2.6)   # ESTIMATE: % of a Pro plan's weekly limit per 100 pages

MARKER = re.compile(r"^[ \t]*<!-- page (\d+) -->[ \t]*\r?\n?", re.M)
COMMENT = re.compile(r"<!--.*?-->", re.S)
SOURCE = re.compile(r"^Source: `([^`]+)`", re.M)
LOST = "<!-- ⚠️ page {} could not be read; see the PDF -->"


class Stop(Exception):
    """Nothing was done; the message says why. `code` is the exit code."""

    def __init__(self, message, code=2):
        super().__init__(message)
        self.code = code


# --- page lists and book text ----------------------------------------------------------------

def parse_pages(spec: str) -> list[int]:
    out = set()
    for part in spec.replace(" ", "").split(","):
        if part in ("", "none"):
            continue
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        if not m or int(m[2] or m[1]) < int(m[1]):
            raise Stop(f"not a page list: {spec} (write it like 3,10-12)")
        out.update(range(int(m[1]), int(m[2] or m[1]) + 1))
    return sorted(out)


def show(pages) -> str:
    """[3, 10, 11, 12] -> '3, 10-12'"""
    runs = []
    for p in sorted(pages):
        if runs and p == runs[-1][1] + 1:
            runs[-1][1] = p
        else:
            runs.append([p, p])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in runs) or "none"


def split_pages(text: str) -> dict[int, tuple[int, int]]:
    """page number -> (start, end) of what lies between its marker line and the next one."""
    marks = list(MARKER.finditer(text))
    ends = [m.start() for m in marks[1:]] + [len(text)]
    return {int(m[1]): (m.end(), e) for m, e in zip(marks, ends)}


class Book:
    def __init__(self, name: str):
        self.dir = OUTPUT_DIR / name
        self.name = self.dir.name
        self.work = OUTPUT_DIR / WORK_DIR / self.name
        self.md = self.dir / "full_text.md"
        if self.dir.parent != OUTPUT_DIR or not self.md.is_file():
            raise Stop(f"no converted book '{name}' in {OUTPUT_DIR} (expected {self.md})")
        self.text = self.md.read_bytes().decode("utf-8")  # bytes: other pages stay identical
        self.spans = split_pages(self.text)

    @property
    def is_epub(self) -> bool:
        return not self.spans and "<!-- SOURCE: epub" in self.text[:5000]

    @property
    def sha(self) -> str:
        return hashlib.sha256(self.text.encode("utf-8")).hexdigest()

    def page(self, n: int) -> str:
        a, b = self.spans[n]
        return self.text[a:b]

    def pdf(self) -> Path:
        m = SOURCE.search(self.text[:5000])
        if not m:
            raise Stop(f"{self.md} has no `Source:` line, so its PDF is not known")
        src = Path(m[1])
        for p in [src] + [r / src.name for r in PDF_ROOTS]:
            if p.is_file():
                return p
        raise Stop(f"source PDF not found: {src}")

    def need(self, pages: list[int]) -> None:
        if not pages:
            raise Stop("no page named")
        outside = [p for p in pages if p not in self.spans]
        if outside:
            raise Stop(f"not in this book ({len(self.spans)} pages): {show(outside)}")

    # The record. `text` is the hash the history belongs to, `checked` the hash that was looked
    # at; a new conversion matches neither, so its history starts empty. `images` outlives a
    # re-conversion on purpose: the 60-image stop is per check, however often the text changed.
    def record(self) -> dict:
        try:
            r = json.loads((self.dir / RECORD).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            r = {}
        # look: page -> the answer and the text it was given for; settled: what somebody decided about it;
        # held: pages the user does not want sent, kind: "book" or "other", what the user said it is (both outlive
        # a re-conversion, too)
        fresh = {"text": self.sha, "checked": None, "looked": [], "bad": [], "redone": {},
                 "given_up": [], "images": r.get("images", 0), "images_checked": r.get("images_checked", 0),
                 "agreed": False, "queue": [], "look": {}, "settled": {}, "odd": {}, "longest": {}, "held": r.get("held", []),
                 "kind": r.get("kind")}
        return {**fresh, **r} if r.get("text") == self.sha else fresh

    def save(self, rec: dict) -> None:
        write(self.dir / RECORD, json.dumps(rec, ensure_ascii=False, indent=1))

    def is_checked(self) -> bool:
        return self.record()["checked"] == self.sha

    def shown(self, n: int) -> str:
        """The text of a page as it is shown for comparison: without the converter's own comments."""
        return COMMENT.sub("", one_newline(self.page(n)).replace("\r", "\n")).strip()

    def rewrite(self, new: dict[int, str], rec: dict, checked: bool, pdf: Path) -> None:
        """Put `new` texts in place of those pages, save the record, split the chapters again."""
        import convert
        nl = "\r\n" if "\r\n" in self.text else "\n"
        out, at = [], 0
        for n, body in sorted(new.items(), key=lambda kv: self.spans[kv[0]]):
            a, b = self.spans[n]
            out += [self.text[at:a], body.replace("\r\n", "\n").strip("\n").replace("\n", nl), nl * 2]
            at = b
        self.text = "".join(out) + self.text[at:]
        write(self.md, self.text)
        self.spans = split_pages(self.text)
        rec["bad"] = sorted(set(rec["bad"]) | set(new))
        rec["text"], rec["checked"] = self.sha, self.sha if checked else None
        self.save(rec)
        convert.clear_stale_split_files(self.dir)
        convert.split_into_chapters(self.md.read_text(encoding="utf-8"), self.dir,
                                    len(self.spans), pdf_path=str(pdf))


def patiently(action, *args) -> None:
    """Windows refuses to delete or overwrite what another program has open (WinError 32 or 5): an image
    viewer, a virus scanner, a sync client. Usually it is over in a moment, so try for about 3 seconds."""
    for wait in (0.1, 0.2, 0.4, 0.8, 1.6):
        try:
            return action(*args)
        except PermissionError:
            time.sleep(wait)
    action(*args)


def clear_look(work: Path) -> None:
    for d in [*work.glob("look_*"), *work.glob("type_*")]:
        for f in d.glob("page_*.txt"):
            patiently(f.unlink)
        drop(d)


def clear_files(work: Path) -> None:
    """Remove what `pages` wrote there earlier, and nothing an agent put next to it."""
    for f in [*work.glob("page_*.png"), *work.glob("part_*.png"), *work.glob("page_*.txt"), *work.glob("pdf/*_pages.pdf")]:
        patiently(f.unlink)


def clear_work(work: Path) -> None:
    """The same, and the empty folders. What stays in use is left there: the next `pages` clears it."""
    try:
        clear_files(work)
        clear_look(work)
        for d in (work / "pdf", work):
            if d.is_dir() and not any(d.iterdir()):
                patiently(d.rmdir)
    except OSError:
        pass


def one_newline(text: str) -> str:
    """Line ends as \\n. \\r\\r\\n is what Python on Windows writes when the text already had \\r\\n."""
    return re.sub(r"\r+\n", "\n", text)


def write(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(text.encode("utf-8"))
    patiently(os.replace, tmp, path)


# --- which pages to look at --------------------------------------------------------------------

def oddness(texts: list[str]) -> list[float]:
    """1 - cosine similarity between the letter pairs of one page and those of all other pages.
    High for anything unlike the rest of this book; says nothing about why."""
    grams = [Counter(a + b for a, b in zip(t, t[1:])) for t in texts]
    total = Counter()
    for g in grams:
        total.update(g)
    t2 = sum(v * v for v in total.values())
    out = []
    for g in grams:
        gt = sum(v * total[k] for k, v in g.items())
        gg = sum(v * v for v in g.values())
        norm = math.sqrt(gg) * math.sqrt(max(t2 - 2 * gt + gg, 0))
        out.append(1 - (gt - gg) / norm if norm else 1.0)
    return out


def choose(book: Book, doc, seed: int) -> list[int]:
    pages = sorted(book.spans)
    n = len(pages)
    if n <= PARTS + ODD:
        return pages
    rng = random.Random(seed)
    edges = [round(i * n / PARTS) for i in range(PARTS + 1)]
    chosen = {pages[rng.randrange(a, b)] for a, b in zip(edges, edges[1:])}
    texts = {p: COMMENT.sub("", book.page(p)).strip() for p in pages}
    odd = dict(zip(pages, oddness(list(texts.values()))))
    ranked = sorted((p for p in pages if p not in chosen), key=lambda p: (-odd[p], rng.random()))
    little = statistics.median(map(len, texts.values())) / 10
    short = [p for p in ranked if len(texts[p]) < little]
    full = [p for p in ranked if len(texts[p]) >= little]
    first = []
    for p in short:   # an empty text is right for a page with nothing on it: no place for blank paper
        if len(first) == ODD_SHORT:
            break
        if texts[p] or p > doc.page_count or not patient_check.is_blank(doc[p - 1]):
            first.append(p)
    rest = full + [p for p in short if p not in first]
    return sorted(chosen | set((first + rest)[:ODD]))


# --- the page look: every page once, wrong pages again -----------------------------------------------

def key(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def zoom_for(w: float, h: float) -> float:
    """As large as a model takes in an image of this shape."""
    zoom = LONG_EDGE / max(w, h)
    while math.ceil(int(w * zoom) / 28) * math.ceil(int(h * zoom) / 28) > IMAGE_TOKENS:
        zoom *= 0.99
    return zoom


def picture(page, clip=None) -> "pymupdf.Pixmap":
    """The page, or the part of it inside `clip`, as large as a model takes it in."""
    box = clip or page.rect
    zoom = zoom_for(box.width, box.height)
    return page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip, alpha=False)


def line_height(pix) -> float | None:
    """Height in px of the usual line of print on an image, None when there are next to no lines. Measured on the
    image, because a scan has no type sizes and the size of the sheet says nothing: 16 strips side by side, so that
    columns do not blur each other, and in each the height of every run of rows with ink."""
    import numpy as np
    a = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.stride)[:, :pix.width * pix.n]
    a = a.reshape(pix.height, pix.width, pix.n).mean(axis=2)
    paper = np.percentile(a, 90)
    ink = np.abs(a - paper) > 0.3 * max(paper, 255 - paper)
    runs = []
    for strip in np.array_split(ink, 16, axis=1):
        rows = np.concatenate([[0], strip.any(axis=1).astype(np.int8), [0]])
        edges = np.flatnonzero(np.diff(rows))
        for a0, a1 in zip(edges[::2], edges[1::2]):
            if a1 - a0 >= 4 and strip[a0:a1].mean() >= 0.05:     # less: dust, dotted lines
                runs.append(a1 - a0)
    return float(statistics.median(runs)) if len(runs) > 10 else None


def grid(w: float, h: float, line: float | None) -> tuple[int, int]:
    """(rows, columns) a page is cut into so that its print is large enough; (1, 1) leaves it whole."""
    if line is None or line >= LINE_MIN:
        return 1, 1
    side = 1 + 2 * OVERLAP
    gain = lambda r, c: zoom_for(min(w, w / c * side), min(h, h / r * side)) / zoom_for(w, h)
    shapes = [(r, c) for r in range(1, MOST_PARTS + 1) for c in range(1, MOST_PARTS + 1) if 1 < r * c <= MOST_PARTS]
    enough = [s for s in shapes if gain(*s) * line >= LINE_GOOD]
    if enough:
        fewest = min(r * c for r, c in enough)
        return max((s for s in enough if s[0] * s[1] == fewest), key=lambda s: gain(*s))
    return max(shapes, key=lambda s: gain(*s))


def cut(page, line: float | None) -> list:
    """The parts of a page as rectangles, left to right and top to bottom; [] when it stays whole."""
    rows, cols = grid(page.rect.width, page.rect.height, line)
    if rows * cols == 1:
        return []
    x0, y0, w, h = page.rect.x0, page.rect.y0, page.rect.width / cols, page.rect.height / rows
    return [pymupdf.Rect(x0 + (c - OVERLAP) * w, y0 + (r - OVERLAP) * h,
                         x0 + (c + 1 + OVERLAP) * w, y0 + (r + 1 + OVERLAP) * h) & page.rect
            for r in range(rows) for c in range(cols)]


def load(text: str) -> float:
    """How much there is to read on a page, in about tokens. Chinese text has more in the same number of characters."""
    letters = re.sub(r"\s", "", text)
    wide = len(re.findall(r"[\u3000-\u9fff\uf900-\ufaff\uff00-\uffef]", letters))
    return wide + (len(letters) - wide) / 4


def next_batch(pages: list[int], weigh, kind: str) -> list[int]:
    """The first pages of `pages` that make one folder. `weigh(page)` gives (load, number of parts); it is asked only
    as far as needed. A page in parts is alone: it is several images already."""
    limit, most = (LOOK_LOAD, LOOK_PAGES) if kind == "look" else (TYPE_LOAD, TYPE_PAGES)
    part, total = [], 0
    for p in pages[:most]:
        size, parts = weigh(p)
        if part and (parts or total + size > limit):
            break
        part.append(p)
        total += size
        if parts:
            break
    return part


def no_print(page) -> bool:
    """Nothing is printed on it: empty, or the scan of white paper."""
    import ocr_pages
    if patient_check.is_blank(page):
        return True
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp) / "page.png"
        ocr_pages.render(page, 100).save(image)
        return ocr_pages.ink_fraction(str(image)) < ocr_pages.INK_MIN


def white_paper(rec: dict) -> list[int]:
    """Scanned pages taken for blank. Very faint print can look like that, so they are named."""
    return sorted(int(n) for n, a in rec["look"].items() if a.get("white") and n not in rec["settled"])


def refuse_held(rec: dict, pages) -> None:
    held = sorted(set(pages) & set(rec["held"]))
    if held:
        raise Stop(f"the user does not want these pages sent: {show(held)}")


class Progress:
    """Where the look stands. An answer counts only for the text it was given for."""

    def __init__(self, book: Book, rec: dict):
        self.to_look, self.to_redo, self.doubt = [], [], {}
        skip = set(rec["held"]) | set(rec["given_up"])
        for p in book.spans:
            if p in skip:
                continue
            n, k = str(p), key(book.shown(p))
            settled = rec["settled"].get(n, {})
            if settled.get("key") == k:
                if settled["as"] == "doubt":
                    self.doubt[p] = self.reason(rec, n)
                continue
            look = rec["look"].get(n, {})
            if look.get("key") != k:
                self.to_look.append(p)
            elif n in rec["odd"]:
                self.doubt[p] = self.reason(rec, n)
            elif look["verdict"] == "redo":
                if n in rec["redone"]:
                    self.doubt[p] = self.reason(rec, n)
                else:
                    self.to_redo.append(p)

    @staticmethod
    def reason(rec: dict, n: str) -> str:
        errors = rec["look"].get(n, {}).get("errors", [])
        first = f"text: {errors[0]['text_says']!r}, page: {errors[0]['page_shows']!r}" if errors else ""
        return "; ".join(x for x in (rec["odd"].get(n, ""), first) if x) or "errors were seen on it"


def put(book: Book, new: dict[int, str], how: str, pdf: Path) -> None:
    """New text for these pages, with two checks a model does not make for itself: a text that got much shorter,
    and text on a page without print."""
    how = re.sub(r"-{2,}|[<>\r\n]", " ", how).strip()
    new = {p: re.sub(r"\A\s*\[BLANK PAGE\]\s*\Z", "", t).strip() for p, t in new.items()}
    size = lambda t: len(re.sub(r"[\s|#*\-]|<[^>\n]*>", "", t))
    rec, odd = book.record(), {}
    with pymupdf.open(pdf) as doc:
        for p, t in new.items():
            old = max(size(book.shown(p)), rec["longest"].get(str(p), 0))
            rec["longest"][str(p)] = old
            empty = p <= doc.page_count and no_print(doc[p - 1])
            if t and empty:
                odd[p] = "text on a page without print: it may be invented"
            elif not empty and old >= SHORTER_MIN and size(t) < SHORTER * old:
                odd[p] = f"much shorter than before ({old:,} -> {size(t):,} characters): something may be missing"
    rec["looked"] = sorted(set(rec["looked"]) - set(new))
    rec["given_up"] = sorted(set(rec["given_up"]) - set(new))
    rec["redone"].update({str(p): how for p in new})
    for p in new:       # also when the new text is the same as before, for example empty again
        for store in ("odd", "look", "settled"):
            rec[store].pop(str(p), None)
    rec["odd"].update({str(p): why for p, why in odd.items()})
    take_back(book, rec, new, "type")
    book.rewrite({p: f"<!-- page {p} was read again: {how} -->\n{t}" for p, t in new.items()}, rec, False, pdf)
    print(f"replaced: {show(new)}")
    empty = [p for p, t in new.items() if not t]
    if empty:
        print(f"empty in the new text: {show(empty)}")
    for p, why in odd.items():
        print(f"look at page {p} yourself: {why}")


def take_answers(book: Book, rec: dict) -> None:
    """Move the answers of finished pages from the look folders into the record."""
    for d in sorted(book.work.glob("look_*")):
        for f in sorted(d.glob("page_*.txt")):
            n = f.stem[5:]
            answer = d / f"answer_{n}.json"
            if int(n) not in book.spans or f.read_text(encoding="utf-8") != page_prompts.look_page(book.shown(int(n))):
                pass                          # the text has changed since: the page is handed out again
            elif not answer.is_file():
                continue
            else:
                try:
                    raw = answer.read_text(encoding="utf-8-sig")
                    a = json.loads(raw[raw.index("{"):raw.rindex("}") + 1], strict=False)
                    if a["verdict"] not in ("ok", "redo"):
                        raise ValueError
                    errors = [{k: str(e.get(k, "")) for k in ("text_says", "page_shows")} for e in a.get("errors") or []]
                except (ValueError, KeyError, TypeError, AttributeError):
                    print(f"{answer} is not a readable answer; page {int(n)} has to be looked at again")
                    patiently(answer.unlink)
                    continue
                rec["look"][str(int(n))] = {"key": key(book.shown(int(n))), "verdict": a["verdict"], "errors": errors[:8]}
            for g in (f, answer, d / f"page_{n}.jpg", *d.glob(f"part_{n}_*.jpg")):
                if g.is_file():
                    patiently(g.unlink)
        if not list(d.glob("page_*.txt")):
            drop(d)
    book.save(rec)


def drop(folder: Path) -> None:
    """A finished folder. What an agent left in it besides our files stays."""
    for f in [folder / "PROMPT.md", folder / "new.md", *folder.glob("page_*.jpg"), *folder.glob("part_*.jpg")]:
        if f.is_file():
            patiently(f.unlink)
    if not any(folder.iterdir()):
        patiently(folder.rmdir)


def write_prompt(folder: Path) -> None:
    pages = sorted(int(f.stem[5:]) for f in folder.glob("page_*.jpg"))
    if pages:
        write(folder / "PROMPT.md", (page_prompts.look_batch if folder.name.startswith("look_")
                                     else page_prompts.type_batch)(pages, bool(list(folder.glob("part_*.jpg")))))


def take_back(book: Book, rec: dict, pages, *kinds) -> None:
    """These pages are not wanted from a model any more: out of the queue and out of the folders already written."""
    rec["queue"] = [p for p in rec["queue"] if p not in pages]
    for kind in kinds:
        for d in book.work.glob(f"{kind}_*"):
            for p in pages:
                for f in (d / f"page_{p:04d}.jpg", d / f"page_{p:04d}.txt", *d.glob(f"part_{p:04d}_*.jpg")):
                    if f.is_file():
                        patiently(f.unlink)
            write_prompt(d)


def hand_out(book: Book, doc, rec: dict, kind: str, pages: list[int], most: int) -> list[Path]:
    """Write folders for `pages` until `most` are waiting; the folders that wait, oldest first."""
    waiting = {d: [int(f.stem[5:]) for f in d.glob("page_*.jpg")] for d in sorted(book.work.glob(f"{kind}_*"))}
    todo = [p for p in pages if p not in {q for ps in waiting.values() for q in ps}]
    last = max([int(d.name.rpartition("_")[2]) for d in waiting] or [0])
    waiting = {d: ps for d, ps in waiting.items() if ps}
    seen = {}       # page -> (image, parts): measured once, also when it goes into the next folder

    def weigh(p):
        if p not in seen:
            image = picture(doc[p - 1])
            seen[p] = image, cut(doc[p - 1], line_height(image))
        text = book.shown(p)
        return load(text) or LOAD_UNKNOWN, len(seen[p][1])

    while todo and len(waiting) < most:
        part = next_batch(todo, weigh, kind)
        todo = todo[len(part):]
        last += 1
        d = book.work / f"{kind}_{last:03d}"
        d.mkdir(parents=True, exist_ok=True)
        for p in part:
            if kind == "look":
                write(d / f"page_{p:04d}.txt", page_prompts.look_page(book.shown(p)))
            image, parts = seen.pop(p)
            (d / f"page_{p:04d}.jpg").write_bytes(image.tobytes("jpeg", jpg_quality=90))
            for i, box in enumerate(parts, 1):
                (d / f"part_{p:04d}_{i}.jpg").write_bytes(picture(doc[p - 1], box).tobytes("jpeg", jpg_quality=90))
        write_prompt(d)
        rec["images"] += len(part)
        waiting[d] = part
    book.save(rec)
    for d, ps in waiting.items():
        print(f"waiting: {d} (pages {show(ps)})")
    return list(waiting)


def quote(book: Book, doc, pages: list[int]) -> str:
    """What this book costs. The text is counted on every page; how many pages have to be cut into parts comes from a
    sample, because every one of them has to be rendered for that."""
    n = len(pages)
    texts = {p: load(book.shown(p)) for p in pages}
    some = pages[::math.ceil(n / SAMPLE)] if pages else []
    parts = [len(cut(doc[p - 1], line_height(picture(doc[p - 1])))) for p in some]
    images = sum(parts) / max(len(parts), 1) * n
    us_look = n * US_LOOK + sum(texts.values()) * US_LOOK_LOAD + images * US_LOOK_PART
    us_type = n * US_TYPE + sum(v or LOAD_UNKNOWN for v in texts.values()) * US_TYPE_LOAD + images * US_TYPE_PART

    def share(per_100, us, us_seen):
        plans = []
        for name, by in (("Pro", 1), ("Max", 5), ("Ultra", 10)):
            low, high = (x * us / us_seen / 100 / by for x in per_100)
            plans.append(f"{name} {low:.1f}-{high:.1f}%" if low >= 0.05 else f"{name} up to {max(high, 0.1):.1f}%")
        return ", ".join(plans)
    large = sum(map(bool, parts))
    return (f"cost for {n} pages of this size and with this much text, at the API list prices of December 2026:\n"
            f"  a cheap model (Claude Haiku) looks at every page: about US${us_look:.2f}\n"
            f"  Claude Sonnet types out wrong pages: about US${us_type * 0.3:.2f} for 3 in 10 pages, "
            f"US${us_type:.2f} if it is every page; nothing with an OCR engine on this computer\n"
            + (f"  large pages or small print: {large} of {len(some)} pages tried have to be sent in parts as well (counted in)\n"
               if large else "")
            + f"on a subscription there is no bill; it uses up part of the weekly limit. ESTIMATE, not published by Anthropic:\n"
            f"  looking: {share(PLAN_LOOK, us_look, US_SEEN[0])}\n"
            f"  typing out every page: {share(PLAN_TYPE, us_type, US_SEEN[1])}\n"
            f"sent to the model provider: the image and the text of every page that is looked at or typed out")


def agree(book: Book, doc, rec: dict, a) -> None:
    """Patient data first, unless it is a published book, then the cost. Stops unless every question has an answer."""
    pages = [p for p in book.spans if p not in rec["held"]]
    why = "the user says so" if rec["kind"] == "book" else None if rec["kind"] else patient_check.published(doc)
    if why:
        print(f"a published book ({why}): not searched for patient data" + ("" if rec["kind"] else patient_check.NOT_A_BOOK))
        found, unread = {}, []
    else:
        found, unread = patient_findings(book, doc, pages)
    print(quote(book, doc, pages))
    ask, doubt = [], (found or unread) and not a.no_patient_data
    if doubt:
        ask.append("the pages named above: leave them out (--hold LIST), or has the user looked at them and says that "
                   "they hold no patient data (--no-patient-data)? Or is it a published book (--kind book)?")
    if not a.user_agreed:
        ask.append("may the pages be sent, at this cost (--user-agreed)?")
    if ask:
        book.save(rec)
        raise Stop("nothing was handed out. Ask the user, once, about all of it: " + " And: ".join(ask)
                   + " · 還沒送出任何一頁。請先問使用者：" + "、".join(["有疑慮的頁要不要送"] * bool(doubt) + ["這個花費可不可以"] * (not a.user_agreed)) + "。", 3)
    rec["agreed"] = True
    book.save(rec)


def patient_findings(book: Book, doc, pages) -> tuple[dict, list]:
    found, unread = patient_check.check(doc, {p: book.page(p) for p in book.spans})
    found = {p: k for p, k in found.items() if p in pages}
    unread = [p for p in unread if p in pages]
    print("patient data, checked on this computer, nothing was sent yet:")
    print(patient_check.report(found, unread, show))
    print(patient_check.MISSES)
    return found, unread


def cmd_look(a) -> int:
    book = Book(a.book)
    if book.is_epub:
        print("no pages to check (EPUB)")
        return 0
    rec, pdf = book.record(), book.pdf()
    if a.kind:
        if a.kind == "other" != rec["kind"]:
            rec["agreed"] = False             # the search for patient data was not part of the question
        rec["kind"] = a.kind
        book.save(rec)
    if a.hold == "none":
        rec.update(held=[], agreed=False)     # these pages were not part of the question
    elif a.hold:
        hold = parse_pages(a.hold)
        book.need(hold)
        rec["held"] = sorted(set(rec["held"]) | set(hold))
        take_back(book, rec, hold, "look", "type")
        book.save(rec)
    with pymupdf.open(pdf) as doc:
        if doc.page_count < max(book.spans):
            raise Stop(f"{pdf} has {doc.page_count} pages, the text has {len(book.spans)}")
        if not rec["agreed"]:
            agree(book, doc, rec, a)
        take_answers(book, rec)
        for p in Progress(book, rec).to_look:    # nothing to compare: no need to send it
            if book.shown(p):
                continue
            if no_print(doc[p - 1]):
                rec["look"][str(p)] = {"key": key(""), "verdict": "ok", "errors": [],
                                       "white": not patient_check.is_blank(doc[p - 1])}   # a guess from the ink on the scan
            elif str(p) not in rec["redone"]:
                rec["look"][str(p)] = {"key": key(""), "verdict": "redo", "errors": []}
        now = Progress(book, rec)
        if now.to_look:
            hand_out(book, doc, rec, "look", now.to_look, a.batches)
            print(f"to look at: {len(now.to_look)} of {len(book.spans)} pages. Give each waiting folder to a cheap model "
                  f"that sees images (its PROMPT.md says what to do), then run `look` again")
    if now.to_redo:
        book.save(rec)
        print(f"to redo: {show(now.to_redo)}")
        for p in now.to_redo:
            if book.shown(p):
                print(f"  page {p}: {Progress.reason(rec, str(p))}")
    if now.to_look or now.to_redo:
        return 1
    rec.update(checked=book.sha, looked=sorted(set(book.spans) - set(rec["held"]) - set(rec["given_up"]) - set(white_paper(rec))),
               images=0,
               images_checked=rec["images"] or rec["images_checked"])
    book.save(rec)
    clear_work(book.work)
    return status_of(book)


def cmd_retype(a) -> int:
    book = Book(a.book)
    rec, pdf = book.record(), book.pdf()
    if not rec["agreed"]:
        raise Stop("the user has not agreed to send pages of this book: run `look` first, it prints what to ask", 3)
    done = {}
    for d in sorted(book.work.glob("type_*")):
        if not (d / "new.md").is_file():
            continue
        text = one_newline((d / "new.md").read_bytes().decode("utf-8-sig", "replace"))
        mine = {int(f.stem[5:]) for f in d.glob("page_*.jpg")}
        got = {p: text[s:e] for p, (s, e) in split_pages(text).items() if p in mine and p not in rec["held"]}
        done.update(got)
        if mine - set(got):
            print(f"{d / 'new.md'} lacks pages {show(mine - set(got))}; they are handed out again")
    if done:
        put(book, done, a.how, pdf)
        rec = book.record()
    for d in book.work.glob("type_*"):
        if (d / "new.md").is_file():
            drop(d)
    pages = sorted(set(rec["queue"]) | set(parse_pages(a.pages) if a.pages else Progress(book, rec).to_redo))
    pages = [p for p in pages if p not in done]
    if pages:
        book.need(pages)
        refuse_held(rec, pages)
    rec["queue"] = pages
    with pymupdf.open(pdf) as doc:
        if pages and pages[-1] > doc.page_count:
            raise Stop(f"{pdf} has {doc.page_count} pages, the text has {len(book.spans)}")
        waiting = hand_out(book, doc, rec, "type", pages, a.batches)
    if waiting:
        print("Give each waiting folder to a careful model that sees images (its PROMPT.md says what to do), then run "
              "`retype <book>` again, without --pages")
        return 1
    print("nothing left to type out; run `look` again")
    return 0


def cmd_settle(a) -> int:
    book = Book(a.book)
    pages = parse_pages(a.pages)
    book.need(pages)
    rec = book.record()
    for p in pages:
        rec["settled"][str(p)] = {"key": key(book.shown(p)), "as": a.verdict}
    take_back(book, rec, pages, "type")
    book.save(rec)
    print(f"{'good' if a.verdict == 'good' else 'left as they are, in doubt'}: {show(pages)}")
    return 0


# --- commands ----------------------------------------------------------------------------------

def cmd_pages(a) -> int:
    book = Book(a.book)
    if book.is_epub:
        print("no pages to check (EPUB)")
        return 0
    pdf, work = book.pdf(), book.work
    with pymupdf.open(pdf) as doc:
        if a.pages:
            pages = parse_pages(a.pages)
        else:
            seed = a.seed if a.seed is not None else random.randrange(10 ** 6)
            pages = choose(book, doc, seed)
            print(f"seed {seed}")
        rec = book.record()
        if not a.pages:
            pages = [p for p in pages if p not in rec["held"]]
        book.need(pages)
        if not a.pdf_only:
            refuse_held(rec, pages)
        if pages[-1] > doc.page_count:
            raise Stop(f"{pdf} has {doc.page_count} pages, the text has {len(book.spans)}")
        if (not a.pdf_only and rec["images"] + len(pages) > IMAGE_LIMIT
                and not (a.user_agreed or rec["agreed"])):
            raise Stop(
                f"{rec['images']} page images of this book were already written; {len(pages)} more would "
                f"pass the limit of {IMAGE_LIMIT}. Ask the user first and state the cost: about "
                f"{len(pages) * TOKENS_PER_PAGE:,} input tokens to look at them, and about "
                f"{len(pages) * TOKENS_TYPED:,} output tokens more to type them out. With a yes, run this "
                f"again with --user-agreed. · 這本要看超過 {IMAGE_LIMIT} 頁，請先告訴使用者花費並取得同意。", 3)
        clear_files(work)   # the folders stay: they are filled again right away
        (work / "pdf").mkdir(parents=True, exist_ok=True)
        with pymupdf.open() as part:
            for p in pages:   # final=False: what the pages share is stored once, not once per page
                part.insert_pdf(doc, from_page=p - 1, to_page=p - 1, final=p == pages[-1])
            part.save(work / "pdf" / f"{book.name}_pages.pdf")
        if not a.pdf_only:
            for p in pages:
                image = picture(doc[p - 1])
                image.save(work / f"page_{p:04d}.png")
                for i, box in enumerate(cut(doc[p - 1], line_height(image)), 1):
                    picture(doc[p - 1], box).save(work / f"part_{p:04d}_{i}.png")
                write(work / f"page_{p:04d}.txt", one_newline(book.page(p)).strip() + "\n")
            rec["images"] += len(pages)
            book.save(rec)
    print(f"{len(pages)} pages: {', '.join(map(str, pages))}")
    print(f"in {work}")
    return 0


def cmd_record(a) -> int:
    book = Book(a.book)
    looked, bad = parse_pages(a.looked), parse_pages(a.bad)
    book.need(looked)
    rec = book.record()
    redone, lost = {int(p) for p in rec["redone"]}, set(rec["given_up"])
    if set(bad) - lost:
        raise Stop(f"still bad: {show(set(bad) - lost)}. Replace them, or give them up when no route helps")
    wrong = Progress(book, rec).to_redo
    if wrong:
        raise Stop(f"`look` found errors on {show(wrong)}. Redo them, or settle them")
    looked = set(looked) | set(rec["looked"])
    due = min(PARTS + ODD, len(book.spans)) - len(looked | redone | lost)
    if due > 0:
        raise Stop(f"{len(looked)} pages looked at; {due} more are needed (see `pages`)")
    due = min(RELOOK, len(redone)) - len(redone & looked)
    if due > 0:
        raise Stop(f"replaced pages have to be looked at again: {due} more of {show(redone - looked)}")
    rec.update(checked=book.sha, looked=sorted(looked), images=0,
               images_checked=rec["images"] or rec["images_checked"])
    book.save(rec)
    clear_work(book.work)
    return status_of(book)


def status_of(book: Book) -> int:
    if book.is_epub:
        print("no pages to check (EPUB)")
        return 0
    if not book.is_checked():
        print("unchecked")
        return 1
    r = book.record()
    lost, doubt = r["given_up"], Progress(book, r).doubt
    how = {}
    for p, h in r["redone"].items():
        how.setdefault(h, []).append(int(p))
    print("checked" + (f", {len(lost)} pages unreadable" if lost else "")
          + (f", {len(doubt)} pages in doubt" if doubt else "")
          + (f", {len(r['held'])} pages not sent and not compared" if r["held"] else ""))
    print(f"pages: {len(book.spans)} | looked at: {len(r['looked'])} ({show(r['looked'])})")
    print("redone: " + ("; ".join(f"{show(ps)} with {h}" for h, ps in how.items()) or "none")
          + f" | unreadable: {show(lost)}")
    for p, why in doubt.items():
        print(f"in doubt: page {p}: {why}")
    if r["held"]:
        print(f"not sent, nobody compared them: {show(r['held'])}")
    if white_paper(r):
        print(f"taken for blank paper, not sent, nobody compared them: {show(white_paper(r))}")
    print(f"page images written for looking: {r['images_checked']}")
    return 0


def cmd_status(a) -> int:
    if a.book:
        return status_of(Book(a.book))
    names = [d.name for d in sorted(OUTPUT_DIR.iterdir())
             if (d / "full_text.md").is_file()] if OUTPUT_DIR.is_dir() else []
    todo = unchecked(OUTPUT_DIR, names)
    print("\n".join(todo + [f"unchecked: {len(todo)} of {len(names)} books"]))
    return 1 if todo else 0


def cmd_replace(a) -> int:
    book = Book(a.book)
    pages = parse_pages(a.pages)
    book.need(pages)
    pdf = book.pdf()
    try:
        src = one_newline(Path(a.source).read_bytes().decode("utf-8-sig"))
    except (OSError, UnicodeDecodeError) as e:
        raise Stop(f"cannot read {a.source}: {e}")
    spans = split_pages(src)
    if not spans and len(pages) == 1:
        spans = {1: (0, len(src))}
    if len(spans) != len(pages):
        raise Stop(f"{a.source} holds {len(spans)} pages (`<!-- page N -->` lines), --pages names {len(pages)}")
    if list(spans) not in (list(range(1, len(pages) + 1)), pages):
        raise Stop(f"{a.source} is numbered {show(spans)}; expected 1-{len(pages)} or {show(pages)}")
    put(book, {p: src[s:e] for p, (s, e) in zip(pages, spans.values())}, a.how, pdf)
    return 0


def cmd_give_up(a) -> int:
    book = Book(a.book)
    pages = parse_pages(a.pages)
    book.need(pages)
    pdf = book.pdf()
    rec = book.record()
    was_checked = rec["checked"] == book.sha
    rec["given_up"] = sorted(set(rec["given_up"]) | set(pages))
    for p in pages:
        rec["redone"].pop(str(p), None)
    take_back(book, rec, pages, "type")
    book.rewrite({p: LOST.format(p) for p in pages}, rec, was_checked, pdf)
    print(f"given up: {show(pages)}")
    return 0


# --- the reminder printed by convert.py and post_convert.py ------------------------------------

def unchecked(root: Path, names) -> list[str]:
    """Those of `names` (book folders under `root`) whose current text nobody looked at."""
    out = []
    for name in names:
        md = Path(root) / name / "full_text.md"
        if not md.is_file():
            continue
        raw = md.read_bytes()
        if b"<!-- page " not in raw:      # EPUB: no pages to look at
            continue
        try:
            checked = json.loads((md.parent / RECORD).read_text(encoding="utf-8")).get("checked")
        except (OSError, ValueError, AttributeError):
            checked = None
        if checked != hashlib.sha256(raw).hexdigest():
            out.append(name)
    return out


def remind(names) -> None:
    """One line; nothing about whether the text is good or bad, because nobody knows yet."""
    names = list(names)
    if names:
        more = f" (+{len(names) - 10})" if len(names) > 10 else ""
        print(f"還沒檢查文字和頁面是否相符 · Not checked against the pages: {', '.join(names[:10])}{more}"
              f" — 對 AI 說「檢查這本書」 · ask your AI agent to check it")


def main():
    for _stream in (sys.stdout, sys.stderr):
        if getattr(_stream, "errors", None) == "strict" and hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description="Put pages of a converted book next to their text, "
                                             "record the result, replace single pages")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def command(name, fn, text, book=True):
        p = sub.add_parser(name, help=text)
        p.add_argument("book", nargs=None if book else "?", help="book folder name under OUTPUT_DIR")
        p.set_defaults(fn=fn)
        return p

    p = command("look", cmd_look, "every page once: the cost first, then folders for a cheap model")
    p.add_argument("--kind", choices=("book", "other"), help="book: published, not searched for patient data; other: "
                   "slides, a handout, an own scan, a file from a hospital (default: found out, and searched when in doubt)")
    p.add_argument("--hold", metavar="LIST", help="pages the user does not want sent")
    p.add_argument("--no-patient-data", action="store_true",
                   help="the user looked at the pages named by the check: they hold no patient data")
    p.add_argument("--user-agreed", action="store_true", help="the user agreed to send the pages at the stated cost")
    p.add_argument("--batches", type=int, default=6, metavar="N", help="folders to have waiting (default 6)")
    p = command("retype", cmd_retype, "folders of page images for a model to type out, and its results into the text")
    p.add_argument("--pages", metavar="LIST", help="default: the pages `look` found wrong")
    p.add_argument("--batches", type=int, default=3, metavar="N", help="folders to have waiting (default 3)")
    p.add_argument("--how", default="typed from the page image by an AI model", help="what produces the new text")
    p = command("settle", cmd_settle, "somebody compared these pages: their text is good, or stays in doubt")
    p.add_argument("--pages", metavar="LIST", required=True)
    p.add_argument("--as", dest="verdict", choices=("good", "doubt"), required=True)
    p = command("pages", cmd_pages, "write page images, their texts and a PDF of just these pages")
    p.add_argument("--pages", metavar="LIST", help="e.g. 3,10-12 (default: 20 chosen pages)")
    p.add_argument("--seed", type=int, help="repeat an earlier random choice")
    p.add_argument("--pdf-only", action="store_true", help="only the PDF, for a local OCR engine")
    p.add_argument("--user-agreed", action="store_true",
                   help=f"the user agreed to the cost of going over {IMAGE_LIMIT} page images")
    p = command("record", cmd_record, "store what was looked at; the book then counts as checked")
    p.add_argument("--looked", metavar="LIST", required=True, help="pages compared with their image")
    p.add_argument("--bad", metavar="LIST", required=True,
                   help="pages that are bad in the text as it is now, or none")
    command("status", cmd_status, "checked / unchecked (no book: list the unchecked ones)", book=False)
    p = command("replace", cmd_replace, "put new text in place of single pages")
    p.add_argument("--pages", metavar="LIST", required=True)
    p.add_argument("--from", dest="source", metavar="FILE", required=True,
                   help="markdown with one `<!-- page N -->` line before each page")
    p.add_argument("--how", required=True, help="what produced the new text")
    p = command("give-up", cmd_give_up, "empty pages that cannot be read and say so in the text")
    p.add_argument("--pages", metavar="LIST", required=True)
    a = ap.parse_args()
    try:
        sys.exit(a.fn(a))
    except Stop as e:
        print(f"[STOP] {e}")
        sys.exit(e.code)
    except PermissionError as e:
        print(f"[STOP] cannot change {e.filename2 or e.filename}: another program may have it open. Close it and "
              f"run the same command again. · 檔案可能正被別的程式開著，關掉後再跑一次同一個指令。")
        sys.exit(2)


if __name__ == "__main__":
    main()
