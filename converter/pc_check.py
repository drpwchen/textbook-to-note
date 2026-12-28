"""
Can this computer read a scanned book itself, and how long would it take?

Usage:
    python pc_check.py [--pages N]        what this computer can do; N = pages of the book, for the time
    python pc_check.py --try <file.pdf>   read 3 pages of this book with the installed OCR engine and
                                          work out the time for all of it from that

Nothing is sent anywhere. The first form uses only what is on the computer and takes about a second; its times
come from other computers and are a rough guide. The second needs SURYA_VENV_PY and SURYA_ADAPTER.

Exit code: 0 done, 2 not done (the reason is printed).
"""

import sys
if sys.version_info < (3, 10):  # before anything that needs 3.10 is evaluated
    sys.stderr.write("textbook-to-note needs Python 3.10 or newer (this is %d.%d.%d)\n"
                     % sys.version_info[:3])
    sys.exit(2)

import argparse
import ctypes
import math
import os
import platform
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

GPU_VRAM_GB, GPU_RAM_GB, GPU_DISK_GB = 7.5, 15, 30   # an "8 GB" card and "16 GB" of memory report a little less
CPU_RAM_GB, CPU_THREADS, CPU_DISK_GB = 7.5, 4, 2
MINUTES_PER_PAGE = {"gpu": (1 / 8.9, 1 / 5), "cpu-text": (4.2 / 60, 5.9 / 60)}   # docs/ocr-ladder.md
BATCH = 20            # pages per start of the engine (T2N_OCR_BATCH_PAGES)

WAYS = {
    "gpu": "The graphics card can do it: PaddleOCR-VL 1.8, text and tables (docs/surya-adapter.md). "
           "· 顯示卡跑得動，文字和表格都可以。",
    "cpu-text": "The processor can do it: RapidOCR, lines of text only; tables come out as loose lines "
                "(docs/surya-adapter.md). · 用處理器跑得動，但只有文字，表格會散掉。",
    "online": "This computer is too small for it. Online is the way that is left. · 這台電腦跑不動，只能走線上。",
}


def out(*cmd) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, timeout=10).stdout.decode("utf-8", "replace").strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def ram_gb() -> float:
    try:
        if sys.platform == "win32":
            class Memory(ctypes.Structure):
                _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                    (x, ctypes.c_ulonglong) for x in "total free page_total page_free virt_total virt_free ext".split()]
            m = Memory()
            m.size = ctypes.sizeof(Memory)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.total / 2 ** 30
        if sys.platform == "darwin":
            return int(out("sysctl", "-n", "hw.memsize") or 0) / 2 ** 30
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30
    except (OSError, ValueError, AttributeError):
        return 0.0


def graphics_card() -> tuple[str | None, float]:
    best = (None, 0.0)
    for line in out("nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits").splitlines():
        name, _, mb = line.rpartition(", ")
        if name and mb.strip().isdigit() and int(mb) / 1024 > best[1]:
            best = (name, int(mb) / 1024)
    return best


def way(vram: float, ram: float, disk: float, threads: int) -> str:
    if vram >= GPU_VRAM_GB and ram >= GPU_RAM_GB and disk >= GPU_DISK_GB:
        return "gpu"
    if ram >= CPU_RAM_GB and threads >= CPU_THREADS and disk >= CPU_DISK_GB:
        return "cpu-text"
    return "online"


def spell(minutes: float) -> str:
    return f"{max(1, round(minutes))} minutes" if minutes < 90 else f"{minutes / 60:.1f} hours"


def cmd_look(pages: int | None) -> int:
    from shared.config import SURYA_ADAPTER, SURYA_VENV_PY
    card, vram = graphics_card()
    ram, disk, threads = ram_gb(), shutil.disk_usage(HERE).free / 2 ** 30, os.cpu_count() or 1
    w = way(vram, ram, disk, threads)
    print(f"{platform.system()} {platform.machine()}, {threads} threads, {ram:.0f} GB memory, {disk:.0f} GB free disk, "
          f"graphics card: {f'{card} ({vram:.0f} GB)' if card else 'no NVIDIA card found'}")
    print(f"way: {w}")
    print(WAYS[w])
    if w == "online":
        return 0
    if sys.platform == "darwin":
        print("time: never measured on a Mac; install the engine, then run --try. · Mac 沒量過，請用 --try 實跑。")
    elif pages:
        a, b = (pages * m for m in MINUTES_PER_PAGE[w])
        print(f"time: {pages} pages take about {spell(a)} to {spell(b)} on the computers it was measured on "
              f"({'an 8 GB card with vLLM; about 5 times longer without vLLM' if w == 'gpu' else 'a desktop with 12 threads; an old laptop needs several times that'})"
              f". Run --try for this computer and this book.")
    ready = SURYA_VENV_PY and SURYA_ADAPTER and SURYA_VENV_PY.exists() and SURYA_ADAPTER.exists()
    print(f"OCR engine: {f'set up ({SURYA_ADAPTER.name})' if ready else 'not installed yet'}")
    return 0


def cmd_try(pdf: Path) -> int:
    import convert
    import ocr_pages
    import pymupdf
    if missing := convert.surya_unavailable_reason():
        print(f"[STOP] no OCR engine to try: {missing}")
        return 2
    try:
        doc = pymupdf.open(pdf)
    except (OSError, RuntimeError) as e:
        print(f"[STOP] cannot open {pdf}: {e}")
        return 2
    with doc, tempfile.TemporaryDirectory() as tmp:
        n = doc.page_count
        chosen = sorted({n // 4, n // 2, 3 * n // 4})
        images = []
        for i in chosen:
            images.append(str(Path(tmp) / f"p{i:04d}.png"))
            ocr_pages.render(doc[i], 300).save(images[-1])
        took = []
        for part in ([images[0]], images):   # one page alone shows how much of the time is the start
            t = time.monotonic()
            _, code, err = convert._run_ocr_adapter(part, 1800)
            took.append(time.monotonic() - t)
            if code:
                print(f"[STOP] the OCR engine failed with exit code {code}: {err.strip()[-300:]}")
                return 2
    per_page = max(took[1] - took[0], 0) / (len(images) - 1) if len(images) > 1 else took[0]
    start = max(took[0] - per_page, 0)
    batch = ocr_pages.batch_pages(BATCH)
    total = (n * per_page + math.ceil(n / batch) * start) / 60
    print(f"pages {', '.join(str(i + 1) for i in chosen)} read: {per_page:.1f} s a page, {start:.0f} s for each start of the engine")
    print(f"time: all {n} pages take about {spell(total)} on this computer")
    return 0


def main():
    for _stream in (sys.stdout, sys.stderr):
        if getattr(_stream, "errors", None) == "strict" and hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description="Can this computer do the text recognition itself?")
    ap.add_argument("--pages", type=int, metavar="N", help="pages of the book, for an estimate of the time")
    ap.add_argument("--try", dest="pdf", metavar="PDF", help="read 3 pages of this PDF and measure")
    a = ap.parse_args()
    try:
        sys.exit(cmd_try(Path(a.pdf)) if a.pdf else cmd_look(a.pages))
    except subprocess.TimeoutExpired:
        print("[STOP] the OCR engine did not finish 3 pages in 30 minutes")
        sys.exit(2)


if __name__ == "__main__":
    main()
