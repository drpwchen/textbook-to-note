"""test_paddleocr_vl_adapter.py — regression guard for converter/paddleocr_vl_adapter.py.

No GPU, no PaddleOCR install, no model. A stub `paddleocr` package (a tiny generated module put
first on PYTHONPATH) stands in for the engine, so this checks the adapter's own job: HTML ->
corpus text, the one-line-per-image contract, bbox = the full image, and exit codes. The last
check drives it through `convert.surya_ocr_pdf` exactly the way a real run does.

  python converter/test_paddleocr_vl_adapter.py   -> exit 0 all pass · exit 1 any FAIL
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import paddleocr_vl_adapter as pa  # noqa: E402

results = []


def check(name, cond, detail=""):
    results.append((name, "PASS" if cond else "FAIL", detail))


# ── pure text cleaning ──────────────────────────────────────────────────────
RAW = ('<div style="text-align: center;"><img src="imgs/x.jpg" alt="Image" width="38%" /></div>\n\n'
       '<div style="text-align: center;">圖 16-1 人—環境—職能模式。</div>\n\n'
       '髖關節與腱鞘<br>癲癇 ![a](b.png)\n'
       '<table><tr><th>劑量</th><td>5 mg</td></tr><tr><td>a</td><td>b</td></tr></table>')
out = pa.clean_markdown(RAW)
check("img markers dropped (html and markdown)", "img" not in out and "b.png" not in out, out)
check("CJK text preserved", all(w in out for w in ("髖關節", "腱鞘", "癲癇", "圖 16-1")), out)
check("<br> becomes a line break", "髖關節與腱鞘\n癲癇" in out, out)
check("table rows become pipe-separated lines", "劑量 | 5 mg\na | b" in out, out)
check("empty / None input -> empty string", pa.clean_markdown("") == "" and pa.clean_markdown(None) == "")
check("malformed markup never raises", isinstance(pa.clean_markdown("<div><td>x</div></p><"), str))

# ── the adapter as a subprocess, engine stubbed ─────────────────────────────
tmp = Path(tempfile.mkdtemp(prefix="t2n_paddle_"))
stub = tmp / "stub" / "paddleocr"
stub.mkdir(parents=True)
(stub / "__init__.py").write_text(r'''
import os
class _Res:
    def __init__(self, t): self.markdown = {"markdown_texts": t}
class PaddleOCRVL:
    def __init__(self, **kw):
        open(os.environ["STUB_KW"], "w").write(repr(sorted(kw.items())))
    def predict(self, path):
        mode = os.environ.get("STUB_MODE", "good")
        if mode == "two":
            return [_Res("a"), _Res("b")]
        if mode == "blank":
            return [_Res("<div><img src='x.jpg'/></div>")]
        return [_Res("髖關節 " + os.path.basename(path))]
''', encoding="utf-8")


def png(name, w, h):
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, w, h), False)
    pix.set_rect(pix.irect, (255, 255, 255))
    p = tmp / name
    pix.save(str(p))
    return str(p)


imgs = [png("p0001.png", 300, 400), png("p0002.png", 300, 400)]


def run(mode, extra_env=None, images=imgs):
    env = {**os.environ, "PYTHONPATH": str(tmp / "stub"), "STUB_MODE": mode,
           "STUB_KW": str(tmp / "kw.txt")}
    env.pop("PADDLEOCR_VL_SERVER_URL", None)
    env.update(extra_env or {})
    return subprocess.run([sys.executable, str(HERE / "paddleocr_vl_adapter.py")] + images,
                          capture_output=True, env=env, timeout=120)


r = run("good")
lines = [json.loads(x) for x in r.stdout.decode("utf-8").splitlines() if x.strip()]
check("good: exit 0, one JSON line per image, in order",
      r.returncode == 0 and [x["fixture"] for x in lines] == ["p0001.png", "p0002.png"],
      r.stderr.decode("utf-8", "replace")[-300:])
check("good: block text is the cleaned page", lines[0]["blocks"][0]["text"] == "髖關節 p0001.png")
check("good: bbox is the full image in pixels", lines[0]["blocks"][0]["bbox"] == [0, 0, 300, 400])
check("good: stdout is JSON Lines only", len(r.stdout.decode("utf-8").splitlines()) == 2)
kw = (tmp / "kw.txt").read_text()
check("no server env: in-process engine, version pinned to v1.8",
      "'pipeline_version', 'v1.8'" in kw and "vl_rec_backend" not in kw, kw)

r = run("good", {"PADDLEOCR_VL_SERVER_URL": "http://127.0.0.1:8118/v1"})
kw = (tmp / "kw.txt").read_text()
check("server env: vLLM backend and URL passed through",
      "'vl_rec_backend', 'vllm-server'" in kw and "http://127.0.0.1:8118/v1" in kw, kw)

r = run("blank")
lines = [json.loads(x) for x in r.stdout.decode("utf-8").splitlines() if x.strip()]
check("figure-only page: still one line, blocks == [] (silence means a dropped page)",
      r.returncode == 0 and len(lines) == 2 and lines[0]["blocks"] == [])

r = run("two")
check("engine returning != 1 result per image: exit non-zero, no guessed alignment",
      r.returncode != 0 and b"refusing to guess" in r.stderr)
check("no arguments: usage + exit 2",
      subprocess.run([sys.executable, str(HERE / "paddleocr_vl_adapter.py")],
                     capture_output=True).returncode == 2)

# ── through the real caller ─────────────────────────────────────────────────
import convert as cv  # noqa: E402

os.environ["T2N_GPU_LEASE_DIR"] = str(tmp / "no-gpu-lease")
os.environ["T2N_OCR_EMPTY_PAGE_MAX"] = "1.0"
os.environ["T2N_OCR_MIN_CHARS_PER_PAGE"] = "0"
pdf = tmp / "book.pdf"
d = fitz.open()
for _ in range(3):
    d.new_page(width=612, height=792)
d.save(str(pdf))
d.close()
old = (cv.SURYA_VENV_PY, cv.SURYA_ADAPTER)
old_pp = os.environ.get("PYTHONPATH")
os.environ["PYTHONPATH"] = str(tmp / "stub")
os.environ["STUB_MODE"] = "good"
os.environ["STUB_KW"] = str(tmp / "kw2.txt")
cv.SURYA_VENV_PY, cv.SURYA_ADAPTER = Path(sys.executable), HERE / "paddleocr_vl_adapter.py"
try:
    stats = cv.surya_ocr_pdf(str(pdf), str(tmp / "out.md"), dpi=72)
    md = (tmp / "out.md").read_text(encoding="utf-8")
    check("via surya_ocr_pdf: 3 pages, each carries its own text under its own marker",
          stats["pages"] == 3 and stats["missing_lines"] == 0 and stats["parse_failures"] == 0
          and all(f"<!-- page {i} -->\n髖關節 p000{i}.png" in md for i in (1, 2, 3)), md[:300])
finally:
    cv.SURYA_VENV_PY, cv.SURYA_ADAPTER = old
    if old_pp is None:
        os.environ.pop("PYTHONPATH", None)
    else:
        os.environ["PYTHONPATH"] = old_pp

bad = [r for r in results if r[1] == "FAIL"]
for n, s, det in results:
    print(f"[{s}] {n}" + (f"\n        {det}" if s == "FAIL" and det else ""))
print(f"\n{len(results) - len(bad)}/{len(results)} passed")
sys.exit(1 if bad else 0)
