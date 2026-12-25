"""test_ocr_pages.py — the opt-in checks of the OCR path (converter/ocr_pages.py), one test per
Scenario of the four requirements. No GPU and no engine: a generated script stands in for the adapter.

  python converter/test_ocr_pages.py   -> exit 0 all pass · exit 1 any FAIL
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import convert as cv  # noqa: E402
import ocr_pages as op  # noqa: E402

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


tmp = Path(tempfile.mkdtemp(prefix="t2n_ocrpages_"))
FLAGS = ("T2N_OCR_PAGE_GUARD", "T2N_OCR_FIGURE_NOTES", "T2N_OCR_RESUME", "T2N_OCR_BATCH_PAGES")
for f in FLAGS:
    os.environ.pop(f, None)
os.environ.update(T2N_GPU_LEASE_DIR=str(tmp / "no-gpu-lease"), T2N_OCR_EMPTY_PAGE_MAX="1.0",
                  T2N_OCR_MIN_CHARS_PER_PAGE="0", FAKE_DIR=str(tmp))

# The fake engine answers from texts.json, logs which pages each call got, and dies after
# FAKE_DIE_AFTER pages when that is set.
FAKE = tmp / "fake.py"
FAKE.write_text(r'''
import json, os, sys
d = os.environ["FAKE_DIR"]
spec = json.load(open(os.path.join(d, "texts.json"), encoding="utf-8"))
names = [os.path.basename(p) for p in sys.argv[1:]]
open(os.path.join(d, "calls.txt"), "a").write(" ".join(names) + "\n")
die = int(os.environ.get("FAKE_DIE_AFTER") or 0)
for n, name in enumerate(names):
    if die and n == die:
        print("simulated crash", file=sys.stderr); sys.exit(1)
    p = spec.get(name, {"text": "page " + name})
    o = {"fixture": name, "blocks": [{"text": p["text"], "bbox": [0, 0, 612, 792]}] if p["text"] else []}
    if "figures" in p: o["figures"] = p["figures"]
    sys.stdout.buffer.write((json.dumps(o, ensure_ascii=False) + "\n").encode("utf-8")); sys.stdout.flush()
''', encoding="utf-8")
cv.SURYA_VENV_PY, cv.SURYA_ADAPTER = Path(sys.executable), FAKE


def make_pdf(name, kinds):
    d = fitz.open()
    for k in kinds:
        p = d.new_page(width=612, height=792)
        if k in ("dark", "photo"):
            p.draw_rect(p.rect, fill=(.1, .1, .2) if k == "dark" else (.93, .9, .84), color=None)
        if k == "ghost" or k == "photo":     # show-through: large pale marks
            for y in range(100, 700, 20):
                p.insert_text((80, y), "show-through show-through", fontsize=16, color=(.75, .74, .72))
        if k == "print":
            p.insert_text((80, 100), "One printed line of text.", fontsize=11)
        if k == "dark":
            p.insert_text((80, 100), "White on dark.", fontsize=14, color=(1, 1, 1))
        if k == "red":
            p.insert_text((80, 100), "For my parents", fontsize=11, color=(.9, .45, .1))
    out = tmp / name
    d.save(str(out))
    d.close()
    return out


def run(pdf, texts, out="o", **env):
    (tmp / "texts.json").write_text(json.dumps(texts, ensure_ascii=False), encoding="utf-8")
    (tmp / "calls.txt").write_text("")
    for f in (*FLAGS, "FAKE_DIE_AFTER"):
        os.environ.pop(f, None)
    os.environ.update(env)
    folder = tmp / out
    stats = err = None
    try:
        stats = cv.surya_ocr_pdf(str(pdf), str(folder / "full_text.md"), dpi=72)
    except RuntimeError as e:
        err = e
    md = (folder / "full_text.md").read_text(encoding="utf-8") if (folder / "full_text.md").exists() else ""
    rep = folder / op.REPORT
    return dict(stats=stats, err=err, md=md, folder=folder,
                pages=[x.split("\n", 1)[1].strip("\n") for x in md.split("<!-- page ")[1:]],
                calls=(tmp / "calls.txt").read_text().split("\n")[:-1],
                report=json.loads(rep.read_text(encoding="utf-8")) if rep.exists() else None)


INVENTED = "醫師對陳介夫式的出發人將以陞職，" + "須於本一書" * 600
REAL = " ".join(f"Word{i} carries text number {i * 7}." for i in range(40))
LOOP = "確認科學更於用數"
G = {"T2N_OCR_PAGE_GUARD": "1"}

# ── 1. page guard ───────────────────────────────────────────────────────────
pdf = make_pdf("guard.pdf", ["ghost", "photo", "print", "print", "dark", "red", "ghost"])
texts = {"p0001.png": {"text": INVENTED}, "p0002.png": {"text": "Short invented line"},
         "p0003.png": {"text": REAL + "\n" + LOOP * 12 + "\ntail"},
         "p0004.png": {"text": INVENTED}, "p0005.png": {"text": "White on dark."},
         "p0006.png": {"text": "For my parents"}, "p0007.png": {"text": ""}}
r = run(pdf, texts, "guard", **G)
P = r["pages"]
check("blank page with show-through: text withheld, comment in its place",
      P[0] == "<!-- ⚠️ OCR: page 1 withheld (blank page); see the PDF -->", P[0][:120])
check("the same on tinted paper, for text that does not repeat", "withheld (blank page)" in P[1] and "invented" not in P[1], P[1][:120])
check("the withheld text is in the report",
      r["report"]["guard"][0]["engine_text"] == INVENTED and r["report"]["guard"][0]["page"] == 1)
check("repeated passage in a real page: cut to one copy, the rest kept",
      P[2].startswith("<!-- ⚠️ OCR: page 3 repeated itself") and REAL in P[2] and P[2].count(LOOP) == 1 and P[2].endswith("tail"), P[2][-200:])
check("page that is mostly repetition: withheld", "page 4 withheld (repeated text)" in P[3], P[3][:120])
check("white on dark is not blank", P[4] == "White on dark.", P[4])
check("a short coloured dedication is not blank", P[5] == "For my parents", P[5])
check("blank page the engine left empty: no comment", P[6] == "", P[6])
check("withheld pages count as empty", r["stats"]["empty_pages"] == 4, str(r["stats"]))

table = ("| Muscle | R | L |\n" + "| Deltoid | ++++ | ++++ |\n| Biceps | N/A | N/A |\n" * 2 + "Total " + ". " * 60 + "12\n"
         + "M F " * 6 + "\n" + "N/A | " * 30 + "\n| Reflexes" + " | Normal or decreased" * 7 + " |\n"
         + "Expected outcome\n" * 9)
one = make_pdf("one.pdf", ["print"])
r = run(one, {"p0001.png": {"text": table}}, "table", **G)
r0 = run(one, {"p0001.png": {"text": table}}, "table0")
check("plus signs, N/A, dotted leaders, equal neighbouring cells and lines: untouched", r["md"] == r0["md"] and r["report"]["guard"] == [], r["md"][:300])

check("a cell repeated 40 times is the engine, not a table", len(op.find_repeats("| 0.5 mg daily " * 40)) == 1)

r = run(pdf, texts, "off")
check("no flag: the engine's text is written as it came, no report",
      P[2] != r["pages"][2] and r["pages"][0] == INVENTED and r["report"] is None and not (r["folder"] / op.RESUME).exists())

# ── 2. figure notes ─────────────────────────────────────────────────────────
big, small = [100, 100, 400, 420], [10, 10, 30, 30]
two = make_pdf("two.pdf", ["print", "print", "ghost"])
ft = {"p0001.png": {"text": "A", "figures": [big, small]}, "p0002.png": {"text": "B", "figures": [small]},
      "p0003.png": {"text": INVENTED, "figures": [big]}}
r = run(two, ft, "fig", T2N_OCR_FIGURE_NOTES="1", **G)
check("page with a figure: comment at its end, page listed",
      r["pages"][0] == "A\n" + op.figure_note(1) and r["report"]["unread_figures"] == [{"page": 1, "figures": 1}], str(r["pages"]))
check("ornament only: no comment", r["pages"][1] == "B")
check("withheld page: no figure note", "figure" not in r["pages"][2], r["pages"][2])
r = run(two, ft, "fig0")
check("figure notes off: no comment", r["pages"][0] == "A")

# ── 3. resume ───────────────────────────────────────────────────────────────
five = make_pdf("five.pdf", ["print", "ghost", "print", "print", "print"])
t5 = {"p0002.png": {"text": INVENTED}, "p0003.png": {"text": "C", "figures": [big]}}
R = {"T2N_OCR_RESUME": "1", "T2N_OCR_FIGURE_NOTES": "1", **G}
whole = run(five, t5, "whole", **R)
r1 = run(five, t5, "crash", FAKE_DIE_AFTER="3", **R)
check("a crash still fails the book and writes no full_text.md", r1["err"] is not None and r1["md"] == "")
r2 = run(five, t5, "crash", **R)
check("the next run reads only the missing pages", r2["calls"] == ["p0004.png p0005.png"], str(r2["calls"]))
check("and gives the same book and report", r2["md"] == whole["md"] and r2["report"] == whole["report"])
check("the resume file is gone afterwards", not (r2["folder"] / op.RESUME).exists())

run(five, t5, "torn", FAKE_DIE_AFTER="3", **R)
f = tmp / "torn" / op.RESUME
f.write_bytes(f.read_bytes()[:-20])            # the machine went down while page 3 was being written
r = run(five, t5, "torn", **R)
check("half-written last line: that page is read again", r["calls"] == ["p0003.png p0004.png p0005.png"] and r["md"] == whole["md"], str(r["calls"]))

run(five, t5, "other", FAKE_DIE_AFTER="3", **R)
shutil.copy(tmp / "other" / op.RESUME, tmp / "other" / "keep")
other = make_pdf("other.pdf", ["print", "print", "print", "print", "dark"])
r = run(other, t5, "other", **R)
check("another PDF: everything is read again", r["calls"][0].count("png") == 5, str(r["calls"]))
shutil.copy(tmp / "other" / "keep", tmp / "other" / op.RESUME)
FAKE.write_text(FAKE.read_text(encoding="utf-8") + "\n# changed\n", encoding="utf-8")
r = run(five, t5, "other", **R)
check("another adapter: everything is read again", r["calls"][0].count("png") == 5, str(r["calls"]))

# ── 4. pages per call ───────────────────────────────────────────────────────
many = make_pdf("many.pdf", ["print"] * 45)
a = run(many, {}, "b20")
b = run(many, {}, "b100", T2N_OCR_BATCH_PAGES="100")
c = run(many, {}, "bad", T2N_OCR_BATCH_PAGES="lots")
check("default: 20 pages per call", [x.count("png") for x in a["calls"]] == [20, 20, 5])
check("T2N_OCR_BATCH_PAGES=100: one call, same book", len(b["calls"]) == 1 and a["md"] == b["md"])
check("a value that is no number means the default", len(c["calls"]) == 3)

# ── 5. enormous pages ───────────────────────────────────────────────────────
d = fitz.open()
for size in ((612, 792), (7000, 5500)):
    q = d.new_page(width=size[0], height=size[1])
    q.insert_text((size[0] / 8, size[1] / 2), "printed words", fontsize=size[1] / 20)
d.save(tmp / "huge.pdf")
a, z = op.render(d[0], 300), op.render(d[1], 300)
check("ordinary page: same image as before", a.samples == d[0].get_pixmap(dpi=300).samples)
check("7,000 points wide: 5,000 pixels", (z.width, z.height) in {(5000, 3929), (5000, 3928)}, f"{z.width}x{z.height}")
d.close()
r = run(tmp / "huge.pdf", {}, "huge", T2N_OCR_PAGE_GUARD="1")
check("the book with the huge page converts", r["md"].count("<!-- page ") == 2, r["md"][:200])

# ── the GPU lease ───────────────────────────────────────────────────────────
names = []
real_ctx = cv._gpu_lease_ctx
cv._gpu_lease_ctx = lambda name, **kw: names.append(name) or real_ctx(name, **kw)
run(one, {}, "lease")
cv._gpu_lease_ctx = real_ctx
check("the lease name is this process's own", names == [f"t2n_surya-{os.getpid()}"], str(names))

shutil.rmtree(tmp, ignore_errors=True)
for n, ok, det in results:
    print(f"[{'PASS' if ok else 'FAIL'}] {n}" + (f"\n        {det}" if not ok and det else ""))
bad = sum(not ok for _, ok, _ in results)
print(f"\n{len(results) - bad}/{len(results)} passed")
sys.exit(1 if bad else 0)
