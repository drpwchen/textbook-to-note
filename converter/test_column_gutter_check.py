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


# --- three columns (openspec change column-sort-three-columns) ----------------------------
W3 = 603.0


def three_cols(nm=20):
    return (column(54, 194, 120, 20, "L") + column(223, 363, 120, nm, "M")
            + column(398, 538, 120, 20, "R"))


def fires(items, x0=0.0):
    ordered = cv.column_order_boxes(items, W3, x0) or items
    return cv.centre_split_misfiles_three(items, ordered, W3, x0)


g = cv.find_three_columns(three_cols(), W3)
check("three columns: each line in its own column",
      g is not None and ["".join(sorted({c[4][0] for c in col})) for col in g] == ["L", "M", "R"]
      and [len(col) for col in g] == [20, 20, 20])
check("three columns: the one-gutter check does not see them",
      not cv.centre_split_misfiles(three_cols(), W3))
check("three columns: check fires", fires(three_cols()))
check("three columns: page_x0 is honoured",
      fires([(a + 100, b, c + 100, d, t) for a, b, c, d, t in three_cols()], 100.0))
check("4 lines in the middle column: not three columns",
      cv.find_three_columns(three_cols(nm=4), W3) is None)
check("5 lines in the middle column: three columns",
      cv.find_three_columns(three_cols(nm=5), W3) is not None)
check("two columns: not three columns", cv.find_three_columns_in_part(sym, W) is None)
check("single column: not three columns", cv.find_three_columns_in_part(single, W) is None)
stacked = (column(54, 194, 100, 6, "L") + column(223, 363, 300, 6, "M")
           + column(398, 538, 500, 6, "R"))
check("middle lines with nothing beside them: check does not fire",
      cv.find_three_columns(stacked, W3) is not None and not fires(stacked))
rowwise = [c for row in zip(column(54, 194, 120, 20, "L"), column(223, 363, 120, 20, "M"),
                            column(398, 538, 120, 20, "R")) for c in row]
check("stream as interleaved as the sort: check does not fire (page keeps today's text)",
      cv.find_three_columns(rowwise, W3) is not None and not fires(rowwise))
# a three-column table (row by row) above two-column prose
cells = [(x, 20 + r * 40 + k * 8, x + 150, 28 + r * 40 + k * 8, "cell")
         for r in range(4) for x in (54, 223, 398) for k in range(3)]
pl, pr = column(54, 290, 300, 20, "L"), column(310, 546, 300, 20, "R")
check("table above prose, stream left column first: check fires", fires(cells + pl + pr))
check("table above prose, stream right column first: check does not fire",
      not fires(cells + pr + pl))


def block_order(items):
    out = cv.three_column_block_in_stream_order(items, items, cv.column_order_boxes(items, W3), W3)
    return out and [t[4] for t in out]


tags = [t[4] for t in pl + pr]
check("right column first: table in stream order, then the prose left to right",
      block_order(cells + pr + pl) == ["cell"] * len(cells) + tags
      and [id(c) for c in cv.three_column_block_in_stream_order(
          cells + pr + pl, cells + pr + pl, cv.column_order_boxes(cells + pr + pl, W3), W3)][:36]
      == [id(c) for c in cells])
refs = [(a, b + 600, c, d + 600, t) for a, b, c, d, t in cells]
check("right column first, block below: prose left to right, then the block",
      block_order(refs + pr + pl) == tags + ["cell"] * len(cells))
check("left column first: no block reordering", block_order(cells + pl + pr) is None)
check("plain two columns, right first: no block reordering", block_order(pr + pl) is None)
# a table whose cells sit across both gutters, above the three columns
table = [(x, 20 + i * 8, x + 150, 28 + i * 8, "cell") for i in range(10) for x in (130, 300)]
check("table across the gutters: whole page is not three columns",
      cv.find_three_columns(table + three_cols(), W3) is None)
check("table across the gutters: found below the table, check fires",
      cv.find_three_columns_in_part(table + three_cols(), W3) is not None
      and fires(table + three_cols()))

doc3 = fitz.open()
p3 = doc3.new_page(width=W3, height=783)
for side, x in (("L", 54), ("M", 223), ("R", 398)):    # column-major stream
    for i in range(20):
        p3.insert_text((x, 120 + i * 12), f"{side}{i:02d} " + fill(140), fontname="helv",
                       fontsize=9)


def tags3(text):
    return [t[:3] for t in text.split("\n") if t[:1] in "LMR" and t[1:3].isdigit()]


t3 = text_of(p3, {})
want3 = [f"{s}{i:02d}" for s in "LMR" for i in range(20)]
check("three columns e2e: left, then middle, then right", tags3(t3) == want3, tags3(t3)[:6])
check("three columns e2e: equals the T2N_COLUMN_SORT=0 text",
      t3 == text_of(p3, {"T2N_COLUMN_SORT": "0"}))
old3 = tags3(text_of(p3, {"T2N_COLUMN_GUTTER_CHECK": "0"}))
check("three columns e2e, check off: the old interleave is reproduced (kill switch)",
      sorted(old3) == sorted(want3) and [t[0] for t in old3[:6]] != ["L"] * 6, old3[:6])

fails = [r for r in results if not r[1]]
for name, ok, detail in results:
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  → {detail}"))
print(f"{len(results) - len(fails)}/{len(results)} pass")
sys.exit(1 if fails else 0)
