"""test_column_gutter_check.py — the off-centre gutter check on the text-layer column sort
(openspec change column-sort-offcentre-gutter, T2N_COLUMN_GUTTER_CHECK, default on).

Pure geometry is checked on `(x0, y0, x1, y1, text)` tuples; the end-to-end checks build PDFs
with fitz, where the content stream order is the order of the insert_text() calls.

  python converter/test_column_gutter_check.py   → exit 0 all pass · exit 1 any FAIL
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import convert as cv  # noqa: E402

results = []
W, H = 595.0, 794.0


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


def with_env(env: dict, fn):
    saved = {k: os.environ.pop(k, None) for k in ("T2N_COLUMN_SORT", "T2N_COLUMN_GUTTER_CHECK")}
    os.environ.update(env)
    try:
        return fn()
    finally:
        for k in ("T2N_COLUMN_SORT", "T2N_COLUMN_GUTTER_CHECK"):
            os.environ.pop(k, None)
            if saved[k] is not None:
                os.environ[k] = saved[k]


def column(x0, x1, y0, n, tag, step=11.3):
    return [(x0, y0 + i * step, x1, y0 + i * step + 11.0, f"{tag}{i}") for i in range(n)]


# --- geometry on tuples ------------------------------------------------------------------
bmj = column(141.7, 347.5, 340, 20, "L") + column(357.5, 563.2, 340, 20, "R")
g = cv.find_text_gutter(bmj, W)
check("off-centre: gutter between the columns", g is not None and 347.5 <= g <= 357.5, g)
check("off-centre: centre split misfiles", cv.centre_split_misfiles(bmj, W))

sym = column(50, 290, 100, 20, "L") + column(305, 545, 100, 20, "R")
g = cv.find_text_gutter(sym, W)
check("symmetric: gutter within 0.02 of the width of 297.5",
      g is not None and abs(g - 297.5) <= 0.02 * W, g)
check("symmetric: check does not fire", not cv.centre_split_misfiles(sym, W))

single = column(80, 80 + 0.70 * W, 100, 30, "S")
check("single column: no gutter", cv.find_text_gutter(single, W) is None)
check("single column: check does not fire", not cv.centre_split_misfiles(single, W))

# lines misfiled by the centre split but with nothing beside them (CDC mTBI p5 shape)
apart = column(36, 339, 110, 10, "A") + column(406, 575, 550, 6, "B")
check("nothing beside: gutter found", cv.find_text_gutter(apart, W) is not None)
check("nothing beside: check does not fire", not cv.centre_split_misfiles(apart, W))

row = bmj + [(300, 330, 471, 339, "table row")]
g = cv.find_text_gutter(row, W)
check("one crossing row: gutter still between the columns",
      g is not None and 347.5 <= g <= 357.5, g)
check("one crossing row: check fires", cv.centre_split_misfiles(row, W))

few = column(141.7, 347.5, 340, 4, "L") + column(357.5, 563.2, 340, 4, "R")
check("fewer than 5 lines a side: no gutter", cv.find_text_gutter(few, W) is None)


# --- end to end through render_page_text ------------------------------------------------
def fill(width, fontsize=9, seed="reading order"):
    """Text whose rendered width is just under `width` (helv)."""
    words, out = (seed + " column text line ").split(), ""
    i = 0
    while True:
        nxt = (out + " " + words[i % len(words)]).strip()
        if fitz.get_text_length(nxt, fontname="helv", fontsize=fontsize) > width:
            return out
        out, i = nxt, i + 1


def two_col_page(doc, lx, rx, colw, n=20, y0=120):
    page = doc.new_page(width=W, height=H)
    # short running header / footer in the left margin (BMJ: "RESEARCH", "the bmj | ..."): they
    # give the centre split its two left-side items, so it accepts the page
    page.insert_text((37, 40), "RESEARCH", fontname="helv", fontsize=9)
    page.insert_text((37, 775), "the bmj | footer", fontname="helv", fontsize=9)
    for side, x in (("L", lx), ("R", rx)):         # column-major stream (left, then right)
        for i in range(n):
            page.insert_text((x, y0 + i * 12), f"{side}{i:02d} " + fill(colw - 20),
                             fontname="helv", fontsize=9)
    return page


def text_of(page, env):
    return with_env(env, lambda: cv.render_page_text(page, page.number + 1)[0])


def order_ok(text):
    ls = [t[:3] for t in text.split("\n") if t[:1] in "LR" and t[1:3].isdigit()]
    return ls == [f"L{i:02d}" for i in range(20)] + [f"R{i:02d}" for i in range(20)], ls[:6]


doc = fitz.open()
p_off = two_col_page(doc, 141.7, 357.5, 206)
geo = [l for b in p_off.get_text("dict")["blocks"] for l in b.get("lines", [])]
check("e2e setup: left lines end before 352.5",
      max(l["bbox"][2] for l in geo if l["bbox"][0] < 300) < 352.5)
t_new = text_of(p_off, {})
t_off = text_of(p_off, {"T2N_COLUMN_SORT": "0"})
t_unchecked = text_of(p_off, {"T2N_COLUMN_GUTTER_CHECK": "0"})
check("off-centre: text equals the T2N_COLUMN_SORT=0 text", t_new == t_off)
ok, head = order_ok(t_new)
check("off-centre: every left line before every right line", ok, head)
ok_old, head_old = order_ok(t_unchecked)
check("off-centre, check off: the old interleave is still reproduced (kill switch)",
      not ok_old and head_old[:2] == ["L00", "R00"], head_old)
check("kill switch: equals column_order_boxes() at the centre",
      t_unchecked == with_env({"T2N_COLUMN_GUTTER_CHECK": "0"},
                              lambda: cv.annotate_fig_refs(cv.clean_text(
                                  cv.column_sorted_text(p_off).strip()), 1)[0]))

p_sym = two_col_page(doc, 50, 305, 240)
s_new, s_unchecked = text_of(p_sym, {}), text_of(p_sym, {"T2N_COLUMN_GUTTER_CHECK": "0"})
check("symmetric e2e: byte-identical with the check on and off", s_new == s_unchecked)
check("symmetric e2e: still column-sorted", order_ok(s_new)[0])

check("T2N_COLUMN_SORT=0 also skips the check (None)",
      with_env({"T2N_COLUMN_SORT": "0"}, lambda: cv.column_sorted_text(p_off)) is None)

# no line dropped or duplicated on the declined page (raw text, before clean_text())
p_off = doc[0]  # page handles go stale after doc.new_page()
raw_sorted = with_env({"T2N_COLUMN_GUTTER_CHECK": "0"}, lambda: cv.column_sorted_text(p_off))
check("declined page: same multiset of lines as the sorted text",
      sorted(t.strip() for t in raw_sorted.split("\n") if t.strip())
      == sorted(t.strip() for t in p_off.get_text().split("\n") if t.strip()))

fails = [r for r in results if not r[1]]
for name, ok, detail in results:
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  → {detail}"))
print(f"{len(results) - len(fails)}/{len(results)} pass")
sys.exit(1 if fails else 0)
