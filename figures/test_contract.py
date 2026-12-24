"""test_contract.py — regression guard for the figure-remap contract.

Run after ANY edit to figure_qc_gate.py or figure_remap.py. Asserts the
policy-locked invariants:

  1. fig_id dash normalization is variant-agnostic.
  2. The public entrypoint returns ONLY the contract keys (no engine leakage).
  3. strict (default) HARD-FAILs on a far-off page — never a silent wrong raster.
  4. strict (default) returns match_quality 'exact' on a correct deterministic match.
  5. strict auto-sweeps ±1 neighbor pages — off-by-one input still passes.
  6. The internal gate CLI is guarded (workflow cannot bypass via the script CLI).

The PDF-dependent checks (2-5) need a real digital-native textbook PDF with at
least one figure whose caption you know, plus its exact page number and
fig_id. Point T2N_TEST_PDF at that PDF and set T2N_TEST_FIG_ID / T2N_TEST_PAGE
/ T2N_TEST_CAPTION / T2N_TEST_BOOK to match; if T2N_TEST_PDF is unset, those
checks SKIP (not fail) so the suite is runnable with no fixture at all.

Minimum fixture requirements for the FULL suite (all of 2-5) to actually run
rather than partially skip:
  - the document must have a page at least FAR_OFF_MIN_DIST (3) pages away
    from T2N_TEST_PAGE in either direction (i.e. TEST_PAGE - 3 >= 1, or the
    document has >= TEST_PAGE + 3 pages) — check 3 (far-off hard_fail) SKIPs
    with a message if no such page exists (e.g. a document with < 4 pages
    total when TEST_PAGE is page 1).
  - T2N_TEST_FIG_ID's figure must sit on T2N_TEST_PAGE with an unambiguous,
    deterministically-matchable caption↔raster pair (checks 2, 4, 5 depend on
    this).

  python test_contract.py   → exit 0 all pass/skip · exit 1 any FAIL
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import figure_remap as fr  # noqa: E402
from figure_qc_gate import normalize_fig_id  # noqa: E402

TEST_PDF = os.environ.get("T2N_TEST_PDF")
TEST_BOOK = os.environ.get("T2N_TEST_BOOK", "test_book")
TEST_FIG_ID = os.environ.get("T2N_TEST_FIG_ID", "1.1")
TEST_PAGE = int(os.environ.get("T2N_TEST_PAGE", "1"))
TEST_CAPTION = os.environ.get("T2N_TEST_CAPTION", "")

OUT = HERE / "_test_contract_tmp.jpeg"
CONTRACT_KEYS = {"status", "match_quality", "hard_fail", "file", "fig_id",
                 "reason", "qc_degraded", "qc_skipped"}

# A far-off page must be at least this many pages from TEST_PAGE, else the
# extractor's ±1 neighbor sweep can land back on TEST_PAGE and flip the
# expected hard_fail into a pass (see check 3 below).
FAR_OFF_MIN_DIST = 3


def _far_off_page(pdf_path: str, base_page: int, min_dist: int = FAR_OFF_MIN_DIST) -> int | None:
    """Pick a page >= min_dist away from base_page (1-indexed), clamped to the
    document's actual page count. Returns None if the document is too short
    to place such a page in either direction."""
    import pymupdf as fitz
    doc = fitz.open(pdf_path)
    total = doc.page_count
    doc.close()
    candidate = base_page - min_dist
    if candidate >= 1:
        return candidate
    candidate = base_page + min_dist
    if candidate <= total:
        return candidate
    return None

results = []  # (name, "PASS"|"FAIL"|"SKIP", detail)


def check(name, cond, detail=""):
    results.append((name, "PASS" if cond else "FAIL", detail))


def skip(name, detail=""):
    results.append((name, "SKIP", detail))


# 1. dash normalization
check("normalize en/em/hyphen/dot → canonical",
      normalize_fig_id("64-5") == normalize_fig_id("64–5")
      == normalize_fig_id("64.5") == "64.5"
      and normalize_fig_id("30 — 44") == "30.44",
      "64-5 / 64–5 / 64.5 / 30 — 44")


# 1b. _validate rejects engine leakage + accepts a clean contract
def _raises(d):
    try:
        fr._validate(d)
        return False
    except RuntimeError:
        return True


_good = {"status": "pass", "match_quality": "exact", "hard_fail": False,
         "file": "x", "fig_id": "1.1", "reason": "",
         "qc_degraded": False, "qc_skipped": []}
check("_validate accepts clean contract", fr._validate(_good) == _good)
check("_validate rejects leaked match_method", _raises({**_good, "match_method": "raw_xref"}))
check("_validate rejects bad status", _raises({**_good, "status": "ok"}))


# 1c. multipanel caption detector (policy routing for composite figures)
check("multipanel detector: (A)(B)(C)(D)(E) caption → True",
      fr._detect_multipanel_caption(
          "Composite: (A) type 1, (B) type 2, (C) type 3, (D) type 4, (E) type 5"))
check("multipanel detector: panel A and panel B → True",
      fr._detect_multipanel_caption("Figure 4.2 panel A and panel B comparison"))
check("multipanel detector: single (A) reference → False (false-positive guard)",
      not fr._detect_multipanel_caption("A single panel showing (A) the anatomy"))
check("multipanel detector: no panel refs → False",
      not fr._detect_multipanel_caption(
          "A radiograph demonstrating the finding in a representative case"))
check("multipanel detector: empty caption → False",
      not fr._detect_multipanel_caption(""))

if TEST_PDF and Path(TEST_PDF).exists():
    # 2 + 4. correct page → pass, exact, contract-only keys
    r = fr.extract(book=TEST_BOOK, fig_id=TEST_FIG_ID,
                   caption=TEST_CAPTION, out=OUT, pdf=TEST_PDF, page=TEST_PAGE)
    check("entrypoint returns ONLY contract keys", set(r.keys()) == CONTRACT_KEYS,
          f"extra={set(r.keys())-CONTRACT_KEYS} missing={CONTRACT_KEYS-set(r.keys())}")
    check("no engine leakage (match_method/attempts/bbox absent)",
          not ({"match_method", "attempts", "bbox"} & set(r.keys())))
    check("correct page → status pass + match_quality exact",
          r.get("status") == "pass" and r.get("match_quality") == "exact",
          f"got status={r.get('status')} quality={r.get('match_quality')}")
    OUT.unlink(missing_ok=True)
    OUT.with_suffix(".geo.jpeg").unlink(missing_ok=True)

    # 3. far-off page → hard-fail (no silent wrong raster; sweep can't help).
    # Must be >= FAR_OFF_MIN_DIST pages away — the extractor auto-sweeps ±1
    # neighbor pages, so a page only a few pages off (on a short document)
    # could land inside that sweep and wrongly pass.
    far_page = _far_off_page(TEST_PDF, TEST_PAGE)
    if far_page is None:
        skip("far-off page → status fail + hard_fail true + no file",
             f"document too short to place a page >= {FAR_OFF_MIN_DIST} "
             f"pages from TEST_PAGE={TEST_PAGE} in either direction")
    else:
        r2 = fr.extract(book=TEST_BOOK, fig_id=TEST_FIG_ID, caption=TEST_CAPTION,
                        out=OUT, pdf=TEST_PDF, page=far_page)
        check("far-off page → status fail + hard_fail true + no file",
              r2.get("status") == "fail" and r2.get("hard_fail") is True
              and r2.get("file") is None,
              f"got status={r2.get('status')} hard_fail={r2.get('hard_fail')} file={r2.get('file')} far_page={far_page}")
        OUT.unlink(missing_ok=True)
        OUT.with_suffix(".geo.jpeg").unlink(missing_ok=True)

    # 5. neighbor sweep: off-by-one page should still pass (sweeps back to TEST_PAGE)
    r3 = fr.extract(book=TEST_BOOK, fig_id=TEST_FIG_ID, caption=TEST_CAPTION,
                    out=OUT, pdf=TEST_PDF, page=TEST_PAGE - 1 if TEST_PAGE > 1 else TEST_PAGE + 1)
    check("off-by-one page → neighbor sweep recovers (status pass)",
          r3.get("status") == "pass" and r3.get("match_quality") == "exact"
          and r3.get("file") is not None,
          f"got status={r3.get('status')} quality={r3.get('match_quality')} file={r3.get('file')}")
    OUT.unlink(missing_ok=True)
    OUT.with_suffix(".geo.jpeg").unlink(missing_ok=True)
else:
    for n in ("entrypoint returns ONLY contract keys", "no engine leakage",
              "correct page → status pass + match_quality exact",
              "far-off page → status fail + hard_fail true + no file",
              "off-by-one page → neighbor sweep recovers (status pass)"):
        skip(n, "T2N_TEST_PDF not set or file missing")

# CLI stdout is pure JSON, on the bundled sample (OpenStax A&P ch. 1, Fig 1.6 on PDF page 9):
# PyMuPDF's find_tables() prints "Consider using the pymupdf_layout package…" to stdout, which
# must end up on stderr, not in front of the JSON.
SAMPLE_PDF = HERE.parent / "examples" / "sample" / "OpenStax_Anatomy-and-Physiology-Ch1_1e_2013.pdf"
_cli_out = HERE / "_test_contract_cli.png"
proc = subprocess.run(
    [sys.executable, "-B", str(HERE / "figure_remap.py"), "extract", "--book", "sample",
     "--fig-id", "1.6", "--caption", "", "--out", str(_cli_out), "--pdf", str(SAMPLE_PDF),
     "--page", "9", "--source", "pdf"],
    capture_output=True, env={**os.environ, "T2N_UPDATE_CHECK": "0"}, timeout=300)
try:
    _cli_json = json.loads(proc.stdout.decode("utf-8"))
except ValueError as e:
    _cli_json = {"_error": f"{e}: {proc.stdout[:120]!r}"}
check("extract CLI: stdout is exactly one JSON object (library chatter goes to stderr)",
      isinstance(_cli_json, dict) and set(_cli_json) == CONTRACT_KEYS, _cli_json)
check("extract CLI on the bundled sample: Fig 1.6 p.9 → pass, exit 0",
      _cli_json.get("status") == "pass" and proc.returncode == 0,
      (proc.returncode, _cli_json.get("status"), proc.stderr[-200:]))
proc = subprocess.run(
    [sys.executable, "-B", str(HERE / "figure_remap.py"), "extract", "--book", "sample",
     "--fig-id", "1.6", "--caption", "", "--out", str(_cli_out), "--pdf", str(SAMPLE_PDF),
     "--page", "1", "--source", "pdf"],
    capture_output=True, env={**os.environ, "T2N_UPDATE_CHECK": "0"}, timeout=300)
try:
    _cli_json = json.loads(proc.stdout.decode("utf-8"))
except ValueError as e:
    _cli_json = {"_error": f"{e}: {proc.stdout[:120]!r}"}
check("extract CLI, far-off page: stdout still one JSON object, status fail, exit 1",
      isinstance(_cli_json, dict) and _cli_json.get("status") == "fail" and proc.returncode == 1,
      (proc.returncode, _cli_json))
# the extractor leaves <out>.fail.json next to a refused crop (checks 3 and above)
for _p in [*HERE.glob("_test_contract_cli*"), *HERE.glob("_test_contract_tmp*")]:
    _p.unlink(missing_ok=True)

# One picture beside a few paragraphs is a born-digital page, not a scan (openspec change
# figure-single-raster-pages). Before it, 1.15 and 1.18 came back as a paragraph of body text and
# 1.3 / 1.14 / 1.19 as a slice of the figure, all with status pass.
import tempfile  # noqa: E402
import pymupdf as _pm  # noqa: E402
import figure_qc_gate as _gg  # noqa: E402
import figure_scanned as _gs  # noqa: E402

_tmp = Path(tempfile.mkdtemp())
_gg.QC_LOG_PATH = _tmp / "qc_log.json"
_doc = _pm.open(SAMPLE_PDF)


def _holds(box, raster):
    return (box is not None and box[0] <= raster[0] + 1 and box[1] <= raster[1] + 1
            and box[2] >= raster[2] - 1 and box[3] >= raster[3] - 1)


for _fig, _page in (("1.3", 4), ("1.4", 6), ("1.5", 7), ("1.14", 20), ("1.15", 21), ("1.18", 24), ("1.19", 25)):
    _raster = max((i["bbox"] for i in _doc[_page - 1].get_image_info()),
                  key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
    _r = fr.extract(book="t", fig_id=_fig, caption="", out=_tmp / f"{_fig}.png",
                    pdf=str(SAMPLE_PDF), page=_page, source="pdf")
    _size = (0, 0)
    if _r["file"]:
        from PIL import Image as _I
        with _I.open(_r["file"]) as _im:
            _size = _im.size
    check(f"sample Fig {_fig}: the whole picture is in the crop",
          _r["status"] == "pass" and _gs._select_backend(_doc[_page - 1]).backend == "geometric"
          and _holds(_gg.geometric_match_bbox(str(SAMPLE_PDF), _page - 1, _fig), _raster)
          and _size[1] >= 2 * (_raster[3] - _raster[1]) - 2, (_r["status"], _r["reason"], _size))

_r = fr.extract(book="t", fig_id="1.11", caption="", out=_tmp / "1.11.png", pdf=str(SAMPLE_PDF), page=16, source="pdf")
_box = _gg.geometric_match_bbox(str(SAMPLE_PDF), 15, "1.11")
check("sample Fig 1.11: the QR code two paragraphs above is not part of the figure",
      _r["status"] == "pass" and _box[1] > 376 and _holds(_box, (164, 390, 448, 623)), (_r["reason"], _box))

_LONG = "This is a line of ordinary running text that is long enough to count as prose."


def _page_pdf(name, draw):
    d = _pm.open(); pg = d.new_page(width=612, height=792); draw(pg)
    f = _tmp / name; d.save(f); d.close(); return str(f)


def _pic(pg, rect):
    pm = _pm.Pixmap(_pm.csRGB, _pm.IRect(0, 0, 60, 60), False); pm.set_rect(pm.irect, (40, 90, 160))
    pg.insert_image(_pm.Rect(rect), pixmap=pm, keep_proportion=False)


def _scan(pg):          # page image with margins, its OCR text on top of it
    _pic(pg, (30, 40, 582, 752))
    pg.insert_text((60, 100), "\n".join([_LONG] * 6), fontsize=9, render_mode=3)
    pg.insert_text((60, 600), "Figure 2.1 A scanned figure", fontsize=9, render_mode=3)


def _no_picture(pg):    # caption and paragraphs only
    pg.insert_text((60, 100), "\n".join([_LONG] * 12), fontsize=11)
    pg.insert_text((60, 400), "Figure 2.1 A figure drawn elsewhere", fontsize=9)


def _panels(pg):        # two pictures, a one-line label between them, one caption
    _pic(pg, (150, 60, 450, 200)); pg.insert_text((250, 215), "(a) before", fontsize=9)
    _pic(pg, (150, 230, 450, 380)); pg.insert_text((150, 400), "Figure 2.1 Two panels", fontsize=9)
    pg.insert_text((60, 450), "\n".join([_LONG] * 6), fontsize=11)


def _header(pg):        # running header close above the picture
    pg.insert_text((400, 34), "9.4 Synovial Joints 331", fontsize=8)
    _pic(pg, (150, 55, 350, 300)); pg.insert_text((150, 320), "Figure 2.1 A joint", fontsize=9)
    pg.insert_text((60, 400), "\n".join([_LONG] * 6), fontsize=11)


_f = _page_pdf("header.pdf", _header)
_box = _gg.geometric_match_bbox(_f, 0, "2.1")
check("the running header above a picture is not part of the figure",
      _holds(_box, (150, 55, 350, 300)) and _box[1] >= 36 and _box[2] < 400, _box)
_f = _page_pdf("scan.pdf", _scan)
check("a page image under its OCR text keeps the scanned-page backend",
      _gs._select_backend(_pm.open(_f)[0]).backend == "caption_anchor")
_f = _page_pdf("nopic.pdf", _no_picture)
_r = fr.extract(book="t", fig_id="2.1", caption="", out=_tmp / "n.png", pdf=_f, page=1, source="pdf")
check("a caption without a picture is refused, body text is never the figure",
      _r["status"] == "fail" and _r["file"] is None and "text_bleed" in _r["reason"], _r)
_f = _page_pdf("panels.pdf", _panels)
check("panels with a short label between them stay together",
      _holds(_gg.geometric_match_bbox(_f, 0, "2.1"), (150, 60, 450, 380)),
      _gg.geometric_match_bbox(_f, 0, "2.1"))


def _vector(pg, top):   # a flow diagram drawn with paths: no raster
    pg.draw_rect(_pm.Rect(80, top, 530, top + 260), color=(.1, .3, .5), fill=(.8, .86, .92))
    for i in range(4):
        box = _pm.Rect(95 + i % 2 * 225, top + 15 + i // 2 * 125, 297 + i % 2 * 225, top + 125 + i // 2 * 125)
        pg.draw_rect(box, color=(0, 0, 0), fill=(.25, .45, .65))
        pg.insert_text((box.x0 + 6, box.y0 + 18), f"Step {i + 1}", fontsize=10, color=(1, 1, 1))


def _photo_below(pg):   # vector figure, caption, body paragraph, unrelated photo
    _vector(pg, 70); pg.insert_text((80, 350), "Figure 2.1 A flow diagram", fontsize=9)
    pg.insert_text((60, 390), "\n".join([_LONG] * 8), fontsize=11); _pic(pg, (60, 560, 190, 690))


def _photo_above(pg):   # unrelated photo, body paragraph, vector figure, caption
    _pic(pg, (60, 50, 190, 180)); pg.insert_text((60, 195), "\n".join([_LONG] * 5), fontsize=11)
    _vector(pg, 300); pg.insert_text((80, 580), "Figure 2.1 A flow diagram", fontsize=9)


def _two_columns(pg):   # paragraph beside, not between, a picture and its caption
    _pic(pg, (40, 80, 290, 280)); pg.insert_text((40, 420), "Figure 2.1 A picture", fontsize=9)
    pg.insert_text((320, 300), "\n".join([_LONG[:40]] * 6), fontsize=11)


def _panels_prose(pg):  # two equal panels, a three-line description between them, one caption
    _pic(pg, (130, 60, 480, 220)); pg.insert_text((130, 236), "\n".join([_LONG] * 3), fontsize=8)
    _pic(pg, (130, 290, 480, 450)); pg.insert_text((130, 470), "Figure 2.1 Two panels", fontsize=9)
    pg.insert_text((60, 600), "\n".join([_LONG] * 6), fontsize=11)


_f = _page_pdf("panels_prose.pdf", _panels_prose)
_r = fr.extract(book="t", fig_id="2.1", caption="", out=_tmp / "pp.png", pdf=_f, page=1, source="pdf")
check("half of a two-part figure with a description between the parts is not returned",
      _r["status"] == "fail" and _r["file"] is None, _r)
def _panels_strips(pg):  # two equal panels, the farther one stored as four strips
    for _k in range(4):
        _pic(pg, (130, 60 + _k * 40, 480, 100 + _k * 40))
    pg.insert_text((130, 236), "\n".join([_LONG] * 3), fontsize=8)
    _pic(pg, (130, 290, 480, 450)); pg.insert_text((130, 470), "Figure 2.1 Two panels", fontsize=9)
    pg.insert_text((60, 600), "\n".join([_LONG] * 6), fontsize=11)


def _panel_and_four(pg):  # one panel beyond the description, as large as each of the four kept
    _pic(pg, (130, 110, 300, 220)); pg.insert_text((130, 236), "\n".join([_LONG] * 3), fontsize=8)
    for _r4 in ((130, 290, 300, 400), (310, 290, 480, 400), (130, 420, 300, 530), (310, 420, 480, 530)):
        _pic(pg, _r4)
    pg.insert_text((130, 590), "Figure 2.1 Five panels", fontsize=9)


for _draw, _name, _what in (
        (_panels_strips, "panels_strips", "half of a two-part figure is not returned when the other half is stored in strips"),
        (_panel_and_four, "panel_and_four", "a panel as large as each of the four kept is not silently left out")):
    _f = _page_pdf(f"{_name}.pdf", _draw)
    _r = fr.extract(book="t", fig_id="2.1", caption="", out=_tmp / f"{_name}.png", pdf=_f, page=1, source="pdf")
    check(_what, _r["status"] == "fail" and _r["file"] is None, _r)
for _draw, _what in ((_photo_below, "below"), (_photo_above, "above")):
    _f = _page_pdf(f"vector_{_what}.pdf", _draw)
    _r = fr.extract(book="t", fig_id="2.1", caption="", out=_tmp / f"v{_what}.png", pdf=_f, page=1, source="pdf")
    check(f"a photo behind a paragraph {_what} a vector figure is not returned as that figure",
          _r["status"] == "fail" and _r["file"] is None, _r)
_f = _page_pdf("columns.pdf", _two_columns)
_box = _gg.geometric_match_bbox(_f, 0, "2.1")
check("a paragraph in the other column does not separate a picture from its caption",
      _box is not None and _holds(_box, (40, 80, 290, 280)), _box)
_doc.close()
import shutil as _sh  # noqa: E402
_sh.rmtree(_tmp, ignore_errors=True)

# internal gate CLI is guarded
proc = subprocess.run(
    [sys.executable, str(HERE / "figure_qc_gate.py"), "gate",
     "--book", "x", "--fig-id", "1.1", "--caption", "c", "--out", str(OUT)],
    capture_output=True, text=True,
    env={**os.environ, "FIGURE_REMAP_ALLOW_GATE": ""},
)
check("internal gate CLI guarded (exit 2 + redirect msg)",
      proc.returncode == 2 and "figure_remap.py extract" in proc.stderr,
      f"rc={proc.returncode} stderr={proc.stderr[:80]!r}")

# ─── junk pre-gate (pregate.py) ───
# Pure-unit: no fixture PDF needed, so these run everywhere including CI.
import pregate  # noqa: E402

_BANNER = {"fy0": 0.0, "fy1": 0.20, "w_frac": 0.99, "h_frac": 0.20,
           "table_cover_max": 0.0, "char_density": 4.0, "image_cover": 0.0,
           "n_drawings": 6, "px_std": 62.0}
_VECTOR_FIG = {**_BANNER, "n_drawings": 90}          # real vector figure up top
_MIDPAGE = {**_BANNER, "fy0": 0.30, "fy1": 0.70}     # same shape, mid-page
_NARROW = {**_BANNER, "w_frac": 0.55}                # half-width crop
_BLANK = {**_VECTOR_FIG, "px_std": 1.2}

check("pregate kills chapter-banner geometry",
      pregate.verdict(_BANNER) == ("kill", "banner"),
      f"got {pregate.verdict(_BANNER)}")
check("pregate spares a real vector figure at the top of a page",
      pregate.verdict(_VECTOR_FIG) == ("pass", None),
      f"got {pregate.verdict(_VECTOR_FIG)}")
check("pregate spares a mid-page crop of banner proportions",
      pregate.verdict(_MIDPAGE) == ("pass", None),
      f"got {pregate.verdict(_MIDPAGE)}")
check("pregate spares a narrow crop at the top of a page",
      pregate.verdict(_NARROW) == ("pass", None),
      f"got {pregate.verdict(_NARROW)}")
check("pregate kills a blank crop regardless of geometry",
      pregate.verdict(_BLANK) == ("kill", "blank"),
      f"got {pregate.verdict(_BLANK)}")
check("pregate abstains on a crop with no pixel data (px_std None)",
      pregate.verdict({**_VECTOR_FIG, "px_std": None}) == ("pass", None),
      f"got {pregate.verdict({**_VECTOR_FIG, 'px_std': None})}")

# Fail-open: a junk filter must never become a source of missing figures.
_RAW_OK = {"pass": True, "file": str(OUT),
           "attempts": [{"src": "geometric_match", "pass": True, "bbox": [0, 0, 10, 10]}]}
check("pregate abstains without pdf/page context",
      fr._pregate_kill(None, 3, _RAW_OK) is None and fr._pregate_kill("x.pdf", None, _RAW_OK) is None)
check("pregate abstains when the winning attempt carries no bbox",
      fr._pregate_kill("x.pdf", 3, {"pass": True, "attempts": [{"src": "caption_anchor", "pass": True}]}) is None)
check("pregate fails open on an unreadable PDF (no kill)",
      fr._pregate_kill(str(HERE / "does_not_exist.pdf"), 3, _RAW_OK) is None)

# Contract shape on a kill: fail + hard_fail false + skip-don't-retry reason.
_orig_gate, _orig_log, _orig_kill = fr._impl.gate, fr._impl.log_qc, fr._pregate_kill
try:
    OUT.write_bytes(b"crop")
    fr._impl.gate = lambda **kw: {
        "pass": True, "file": str(OUT), "match_method": "geometric_match",
        "fig_id_normalized": "1.1", "qc_degraded": False, "qc_skipped": [],
        "attempts": [{"src": "geometric_match", "pass": True, "bbox": [0, 0, 10, 10]}]}
    fr._impl.log_qc = lambda *a, **k: None
    fr._pregate_kill = lambda *a, **k: "banner"
    rk = fr.extract(book="test_book", fig_id="1.1", caption="Figure 1.1 x",
                    out=OUT, pdf="x.pdf", page=1)
    check("pregate kill → fail, hard_fail false, no file, skip-not-retry reason",
          rk.get("status") == "fail" and rk.get("hard_fail") is False
          and rk.get("file") is None and rk.get("reason", "").startswith("pregate=banner")
          and "do not retry" in rk.get("reason", ""),
          f"got {rk}")
    check("pregate kill returns ONLY contract keys",
          set(rk) == CONTRACT_KEYS, f"got {sorted(set(rk) ^ CONTRACT_KEYS)}")
    check("pregate kill removes the crop file",
          not OUT.exists(), "crop left on disk")
    fr._pregate_kill = lambda *a, **k: None
    rp = fr.extract(book="test_book", fig_id="1.1", caption="Figure 1.1 x",
                    out=OUT, pdf="x.pdf", page=1)
    check("pregate pass leaves the normal pass contract untouched",
          rp.get("status") == "pass" and rp.get("match_quality") == "exact",
          f"got {rp}")
finally:
    fr._impl.gate, fr._impl.log_qc, fr._pregate_kill = _orig_gate, _orig_log, _orig_kill
    OUT.unlink(missing_ok=True)

# ─── the QC chain is model-free (issue #16) ───
# A model-backed check gave the same crop different verdicts on repeat runs,
# so run_local_qc must neither gate on a vision call nor make one at all.
# Hermetic — every check is stubbed, no model and no PDF needed.
import figure_qc_gate as _qg  # noqa: E402

_o = (_qg.qc_whitespace_borders, _qg.qc_text_bleed,
      _qg.qc_text_contamination, _qg.qc_caption_match)


def _boom(name):
    def _f(*a, **k):
        raise AssertionError(f"run_local_qc called the vision helper {name}")
    return _f


try:
    _qg.qc_whitespace_borders = lambda img: (True, "fill=0.99")
    _qg.qc_text_bleed = lambda pdf, page, bbox: (True, "prose_chars=0 label_chars=0")
    _qg.qc_text_contamination = _boom("qc_text_contamination")
    _qg.qc_caption_match = _boom("qc_caption_match")
    ok, reasons = _qg.run_local_qc(Path("nonexistent.png"), "Figure 1.1 x",
                                   "x.pdf", 0, (0, 0, 10, 10))
    check("run_local_qc never calls a vision helper, even with a caption",
          ok is True, f"got ok={ok} reasons={reasons}")
    check("the reasons list carries exactly the two computed checks",
          [r.split(":", 1)[0] for r in reasons] == ["whitespace", "text_bleed"],
          f"got {reasons}")

    _qg.qc_text_bleed = lambda pdf, page, bbox: (False, "text_bleed prose_chars=99>=50")
    ok2, reasons2 = _qg.run_local_qc(Path("nonexistent.png"), "Figure 1.1 x",
                                     "x.pdf", 0, (0, 0, 10, 10))
    check("a computed check still blocks", ok2 is False, f"got ok={ok2}")
finally:
    (_qg.qc_whitespace_borders, _qg.qc_text_bleed,
     _qg.qc_text_contamination, _qg.qc_caption_match) = _o

check("a clean two-check pass is not a degraded gate",
      _qg.qc_degradation(["whitespace:fill=0.99",
                          "text_bleed:prose_chars=0"]) == (False, []))
check("a skipped computed check still degrades the gate",
      _qg.qc_degradation(["whitespace:skip:pillow_or_numpy_missing"]) == (True, ["whitespace"]))

# ─── legacy vision helpers keep greedy decoding (issue #16) ───
# The non-strict fallback ladder may still call these helpers (the strict
# default never does); when they run, they must ask for greedy, seeded
# decoding so a bbox suggestion does not drift between runs. Hermetic —
# the transport is stubbed, so no model and no GPU are needed.
import figure_qc_gate as _g  # noqa: E402

_sent: list[dict] = []
_g_alive, _g_post = _g._ollama_alive, _g._ollama_post
try:
    _g._ollama_alive = lambda timeout=2: True
    def _capture(path, payload, timeout=300):
        _sent.append(payload)
        return {"response": ""}
    _g._ollama_post = _capture

    probe_img = HERE / "_test_vision_probe.png"
    made_img = False
    try:
        from PIL import Image
        Image.new("RGB", (40, 40), "white").save(probe_img)
        made_img = True
    except Exception as e:
        skip("vision decoding pinned to greedy", f"pillow unavailable: {e}")

    if made_img:
        _g.qc_text_contamination(probe_img)
        _g.qc_caption_match(probe_img, "Figure 1.1 A caption")
        probe_pdf = HERE / "_test_vision_probe.pdf"
        try:
            import pymupdf as fitz
            d = fitz.open()
            d.new_page()
            d.save(str(probe_pdf))
            d.close()
            _g.ollama_suggest_bbox(str(probe_pdf), 0, "Figure 1.1 A caption")
        except Exception:
            pass
        finally:
            probe_pdf.unlink(missing_ok=True)
        probe_img.unlink(missing_ok=True)

        opts = [pl.get("options", {}) for pl in _sent]
        check("every vision call sends decoding options",
              len(opts) >= 2 and all(opts), f"{len(opts)} calls, options={opts}")
        check("vision decoding pinned to greedy (temperature 0, top_k 1, fixed seed)",
              all(o.get("temperature") == 0 and o.get("top_k") == 1
                  and isinstance(o.get("seed"), int) for o in opts),
              f"got {opts}")
finally:
    _g._ollama_alive, _g._ollama_post = _g_alive, _g_post

# ─── report ───
fails = [r for r in results if r[1] == "FAIL"]
for name, status, detail in results:
    mark = {"PASS": "✓", "FAIL": "✗", "SKIP": "-"}[status]
    print(f"  {mark} [{status}] {name}" + (f"  ({detail})" if detail and status != 'PASS' else ""))
print(f"--- {sum(r[1]=='PASS' for r in results)} pass, "
      f"{len(fails)} fail, {sum(r[1]=='SKIP' for r in results)} skip ---")
sys.exit(1 if fails else 0)
