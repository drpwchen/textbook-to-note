"""
Page check: put pages of a converted book next to their text, record what was found, repair pages.

Conversion cannot tell whether a PDF's text layer says what is printed on the page. Somebody who
can see (an AI agent, or you) has to look. This script picks the pages, keeps the record and
replaces single pages; it never judges a page and never calls a model or the network.

Usage (<book> is a folder name under OUTPUT_DIR; page lists look like 3,10-12):
    python page_check.py pages <book> [--pages LIST] [--seed N] [--pdf-only] [--user-agreed]
    python page_check.py record <book> --looked LIST --bad none
    python page_check.py status [<book>]
    python page_check.py replace <book> --pages LIST --from pages.md --how "engine name"
    python page_check.py give-up <book> --pages LIST

`pages` writes OUTPUT_DIR/_page_check/<book>/page_NNNN.png + .txt and pdf/<book>_pages.pdf.
Without --pages it picks 20: one random page from each twelfth of the book, and the 8 pages
least like the rest of the same book. The record is OUTPUT_DIR/<book>/_page_check.json; it counts
only for the exact full_text.md it was made for.

Exit code: 0 done (`status`: checked), 1 `status`: unchecked, 2 not done (the reason is printed;
after "another program may have it open", run the same command again), 3 more than 60 page images for one book without --user-agreed.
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
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from shared.config import OUTPUT_DIR, PDF_ROOTS  # noqa: E402  (also names missing packages)

import pymupdf  # noqa: E402

RECORD = "_page_check.json"
WORK_DIR = "_page_check"      # OUTPUT_DIR/_page_check/<book>/ : images and texts, regenerable
PARTS = 12                    # random pages: one from each of this many equal parts of the book
ODD = 8                       # further pages: the ones least like the rest of the book
ODD_SHORT = 3                 # at most this many of them with next to no text (under a tenth of the
                              # book's median page): blank and title pages are always unlike the rest
                              # and took 8 of 8 places in many of 50 real books
RELOOK = 12                   # replaced pages that must be looked at again (all, when fewer)
IMAGE_LIMIT = 60              # page images per book and check before the user has to agree
LONG_EDGE = 1100              # px
TOKENS_PER_PAGE = 2000        # to look at one page: image (1,240) plus its text (about 650)
TOKENS_TYPED = 1000           # to type one page out, output tokens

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
        fresh = {"text": self.sha, "checked": None, "looked": [], "bad": [], "redone": {},
                 "given_up": [], "images": r.get("images", 0), "images_checked": r.get("images_checked", 0)}
        return {**fresh, **r} if r.get("text") == self.sha else fresh

    def save(self, rec: dict) -> None:
        write(self.dir / RECORD, json.dumps(rec, ensure_ascii=False, indent=1))

    def is_checked(self) -> bool:
        return self.record()["checked"] == self.sha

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


def clear_files(work: Path) -> None:
    """Remove what `pages` wrote there earlier, and nothing an agent put next to it."""
    for f in [*work.glob("page_*.png"), *work.glob("page_*.txt"), *work.glob("pdf/*_pages.pdf")]:
        patiently(f.unlink)


def clear_work(work: Path) -> None:
    """The same, and the empty folders. What stays in use is left there: the next `pages` clears it."""
    try:
        clear_files(work)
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


def is_blank(page) -> bool:
    return not (page.get_text().strip() or page.get_images() or page.get_drawings())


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
        if texts[p] or p > doc.page_count or not is_blank(doc[p - 1]):
            first.append(p)
    rest = full + [p for p in short if p not in first]
    return sorted(chosen | set((first + rest)[:ODD]))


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
        book.need(pages)
        if pages[-1] > doc.page_count:
            raise Stop(f"{pdf} has {doc.page_count} pages, the text has {len(book.spans)}")
        rec = book.record()
        if not a.pdf_only and rec["images"] + len(pages) > IMAGE_LIMIT and not a.user_agreed:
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
                rect = doc[p - 1].rect
                zoom = LONG_EDGE / max(rect.width, rect.height)
                doc[p - 1].get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)).save(work / f"page_{p:04d}.png")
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
    lost = r["given_up"]
    how = {}
    for p, h in r["redone"].items():
        how.setdefault(h, []).append(int(p))
    print("checked" + (f", {len(lost)} pages unreadable" if lost else ""))
    print(f"pages: {len(book.spans)} | looked at: {len(r['looked'])} ({show(r['looked'])})")
    print("redone: " + ("; ".join(f"{show(ps)} with {h}" for h, ps in how.items()) or "none")
          + f" | unreadable: {show(lost)}")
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
    how = re.sub(r"-{2,}|[<>\r\n]", " ", a.how).strip()
    new = {p: src[s:e].strip() for p, (s, e) in zip(pages, spans.values())}
    rec = book.record()
    rec["looked"] = sorted(set(rec["looked"]) - set(pages))
    rec["given_up"] = sorted(set(rec["given_up"]) - set(pages))
    rec["redone"].update({str(p): how for p in pages})
    book.rewrite({p: f"<!-- page {p} was read again: {how} -->\n{t}" for p, t in new.items()},
                 rec, False, pdf)
    print(f"replaced: {show(pages)}")
    empty = [p for p, t in new.items() if not t]
    if empty:
        print(f"empty in the new text: {show(empty)}")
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
