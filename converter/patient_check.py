"""
Patient data check: which pages of a PDF look as if they came from a patient's record?

For slides, handouts, scans you made yourself, files from a hospital, and files nobody can place: run it before any
page is shown to an AI. A published book holds no patient's personal data and does not need it. It runs on this
computer, sends nothing, and prints page numbers and the kind of thing found, never the text itself.

Usage:
    python patient_check.py <file.pdf> [--text full_text.md] [--kind other]

--text: page-marked text of the same PDF from a local OCR engine, for scans that hold no text of their own.
--kind other: search the file although it looks like a published book (an ISBN next to a copyright line in front).
Pages without any text cannot be checked; for them, and for the pages with a finding, a page of thumbnails is
written that the USER opens (OUTPUT_DIR/_patient_check/<name>/look_yourself.html). An agent must not open it.

It always misses some: handwriting, faces, names on a screenshot without a label, a case told in full
sentences. "Nothing found" is not a clearance.

Exit code: 0 nothing found on any page, 1 something found or some pages could not be checked, 2 not done.
"""

import sys
if sys.version_info < (3, 10):  # before anything that needs 3.10 is evaluated
    sys.stderr.write("textbook-to-note needs Python 3.10 or newer (this is %d.%d.%d)\n"
                     % sys.version_info[:3])
    sys.exit(2)

import argparse
import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from shared.config import OUTPUT_DIR  # noqa: E402

import pymupdf  # noqa: E402

THUMB_EDGE = 900      # px, large enough to recognise a form or a face
MISSES = ("This check always misses some: handwriting, faces, names without a label, cases told in full sentences. "
          "If the file comes from a hospital system, or you are not sure, do not send it. · "
          "自動檢查一定會漏（手寫、臉、沒有標題的名字、寫成故事的病例）。來自醫院系統或不確定的檔案，不要送出。")

# Looked for in text whose full-width forms are already plain ones. No \b: it does not hold between a Chinese
# character and a letter or digit.
KINDS = {
    "chart number": r"病歷(?:號|編號)|(?<![A-Za-z])MRN(?![A-Za-z])|Medical Record (?:No|Num)|(?<![A-Za-z])Chart (?:No\b|Number)",
    "ID number": r"身[分份]證(?:字號|號|統一編號)|健保卡號|(?<![A-Za-z0-9])[A-Z][1289A-D]\d{8}(?!\d)",
    "date of birth": r"出生(?:日期|年月日)|生日\s*:|(?<![A-Za-z])DOB(?![A-Za-z])|Date of Birth|Birth ?date\s*:",
    "name field": r"姓名\s*:|(?:病人|患者|個案)\s*:\s*[\u4e00-\u9fff]{2,4}(?![\u4e00-\u9fff])|(?:Patient|Pt)(?:'s)? ?Name\s*:?",
    "phone number": r"(?<!\d)09\d{2}[- ]?\d{3}[- ]?\d{3}(?!\d)|(?:聯絡|住家|病人|家屬)?(?:電話|手機)\s*:\s*[\d(+]",
}
KINDS = {k: re.compile(v, re.I if k not in ("ID number",) else 0) for k, v in KINDS.items()}


ISBN = re.compile(r"ISBN(?:-1[03])?\s*(?:\([^)]{1,20}\))?\s*:?\s*\d[\d \-–]{8,16}[\dX]", re.I)
IMPRINT = re.compile(r"©|\(c\) ?(?:19|20)\d\d|copyright|all rights reserved|library of congress|版權|著作權|出版|發行", re.I)
BOOK_PAGES = 100      # a shorter file is asked about: a handout can quote the imprint of a book
NOT_A_BOOK = " (--kind other searches it all the same, for example when other papers were put into the file)"


def published(doc) -> str | None:
    """Why this file is plainly a published book, or None. Slides, scans and short files never are: a scan can hold
    papers that somebody laid between the pages. The user's word counts for more than this."""
    if doc.page_count < BOOK_PAGES:
        return None
    some = [doc[doc.page_count * k // 12] for k in range(12)]
    if sum(p.rect.width > p.rect.height for p in some) > 3 or sum(is_scan(p) for p in some) > 3:
        return None
    for n in range(12):
        text = unicodedata.normalize("NFKC", doc[n].get_text())
        if ISBN.search(text) and IMPRINT.search(text):
            return f"ISBN and imprint on page {n + 1}"
    return None


def is_scan(page) -> bool:
    return any(pymupdf.Rect(i["bbox"]).get_area() > 0.8 * page.rect.get_area() for i in page.get_image_info())


def kinds_in(text: str) -> list[str]:
    text = unicodedata.normalize("NFKC", text)
    return [k for k, rx in KINDS.items() if rx.search(text)]


def is_blank(page) -> bool:
    return not (page.get_text().strip() or page.get_images() or page.get_drawings())


def check(doc, texts=None) -> tuple[dict[int, list[str]], list[int]]:
    """({page: kinds found}, pages that could not be checked). `texts`: further text by page number."""
    found, unread = {}, []
    for n, page in enumerate(doc, 1):
        text = page.get_text() + "\n" + (texts or {}).get(n, "")
        if kinds := kinds_in(text):
            found[n] = kinds
        elif len(re.sub(r"\s", "", text)) < 20 and not is_blank(page):
            unread.append(n)
    return found, unread


def thumbnails(doc, pages, folder: Path, name: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for f in folder.glob("page_*.jpg"):
        f.unlink()
    rows = []
    for n in pages:
        rect = doc[n - 1].rect
        zoom = THUMB_EDGE / max(rect.width, rect.height)
        pix = doc[n - 1].get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        (folder / f"page_{n:04d}.jpg").write_bytes(pix.tobytes("jpeg"))
        rows.append(f'<figure><img loading="lazy" src="page_{n:04d}.jpg" alt=""><figcaption>{n}</figcaption></figure>')
    out = folder / "look_yourself.html"
    out.write_text(
        '<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><title>請自己看 · Look yourself</title>'
        "<style>body{font:16px sans-serif;margin:24px}figure{display:inline-block;margin:8px;width:30%;min-width:280px}"
        "img{width:100%;border:1px solid #888}figcaption{text-align:center}</style>"
        f"<h1>{html.escape(name)}</h1><p>這些頁有沒有病人的資料？把有的頁碼告訴 AI，不要叫 AI 打開這一頁。<br>"
        "Does any of these pages show patient data? Tell your AI agent the page numbers; do not let it open this file.</p>"
        + "".join(rows), encoding="utf-8")
    return out


def report(found: dict[int, list[str]], unread: list[int], show) -> str:
    lines = [f"page {n}: looks like {', '.join(k)}" for n, k in sorted(found.items())]
    if unread:
        lines.append(f"not checked, no text on them: {show(unread)}")
    return "\n".join(lines or ["nothing found"])


def main():
    for _stream in (sys.stdout, sys.stderr):
        if getattr(_stream, "errors", None) == "strict" and hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description="Which pages of a PDF look like patient data? Runs locally, "
                                             "prints page numbers only")
    ap.add_argument("pdf")
    ap.add_argument("--text", metavar="FILE", help="page-marked text of the same PDF from a local OCR engine")
    ap.add_argument("--kind", choices=("other",), help="search it although it looks like a published book")
    a = ap.parse_args()
    from page_check import show, split_pages
    pdf = Path(a.pdf)
    try:
        texts = {}
        if a.text:
            t = Path(a.text).read_text(encoding="utf-8-sig")
            texts = {n: t[s:e] for n, (s, e) in split_pages(t).items()}
        with pymupdf.open(pdf) as doc:
            if not doc.is_pdf or doc.needs_pass:
                raise ValueError("not a PDF that can be read without a password")
            why = None if a.kind else published(doc)
            if why:
                print(f"a published book ({why}): not searched for patient data{NOT_A_BOOK}")
                sys.exit(0)
            found, unread = check(doc, texts)
            print(f"{doc.page_count} pages, checked on this computer, nothing was sent")
            print(report(found, unread, show))
            if found or unread:
                where = thumbnails(doc, sorted({*found, *unread}), OUTPUT_DIR / "_patient_check" / pdf.stem, pdf.name)
                print(f"for the user to open, not for an agent: {where}")
    except (OSError, ValueError, RuntimeError) as e:
        print(f"[STOP] cannot check {pdf}: {e}")
        sys.exit(2)
    print(MISSES)
    sys.exit(1 if found or unread else 0)


if __name__ == "__main__":
    main()
