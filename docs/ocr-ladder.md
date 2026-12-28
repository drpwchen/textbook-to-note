# OCR Ladder

Principle: programs on your computer extract the text; a model that sees the page checks it; only pages that are
wrong are done again. Who does them again, this computer or an online model, is the user's choice, made with the time and the
price in front of them. Everything a model looks at or types out is sent to its provider, whichever engine produced the text.

## The order for one book

1. **Only for slides, handouts, own scans, files from a hospital, or when nobody can tell**: `converter/patient_check.py` names pages that look like patient data. Runs on the computer; nothing has been sent yet. It always misses some. A published book holds none and skips this step.
2. **Convert** with the text layer of the PDF. Free, sends nothing.
3. **Urgent?** Yes: online, price first. No: `converter/pc_check.py` says what this computer can do, and both ways are put next to each other.
4. **Look**: with the user's yes a cheap model compares every page with its image (`page_check.py look`).
5. **Redo only the wrong pages**: a local engine, or an online model types them out (`page_check.py retype`). Then they are looked at once more.

The steps for an agent are in "One sentence: a PDF into the library" of [`skills/textbook-to-md/SKILL.md`](../skills/textbook-to-md/SKILL.md).

### What a look finds

Measured on 28 December 2026 with real pages of medical books in English and Chinese: as extracted, as repaired, and with one planted error each. Claude Haiku 5.5,
folders made by the rule below (most of these pages have little text, so 7 to a folder), one answer per page, the instruction of `converter/page_prompts.py` with every page:

| | found |
|---|---|
| pages with real errors, called wrong | 38 of 42 |
| of these, pages with many errors | 21 of 22 |
| a sign or a direction lost or turned, pointed at | 75 of 81 |
| a table fallen apart into loose lines, called wrong | 36 of 37 |
| sound pages called wrong | 8 of 30 (some of them had an error the test did not know) |

- Always 5 to a folder, the same pages gave 39 of 42, 22 of 22, 75 of 81, 35 of 36 and 7 of 30: no difference that this many pages can show.
- **Keep the folders small.** Ten pages handed over at once with one answer at the end: 26 of 42 wrong pages, 17 of 37 tables.
- **Keep the images large.** At 1,100 px a lost "not" was found on 16 of 24 pages, at full size (long edge up to 2,576 px) on 21.
- The same page looked at twice can get two answers. It is a strong filter, not a guarantee.
- Measured through the API with an agent's order of steps. Slides, handwriting and other models were not tested.

**How many pages go into a folder** depends on the pages (`next_batch` in `converter/page_check.py`):

| page | to look at | to type out |
|---|---|---|
| ordinary (about 4,300 letters or 1,070 Chinese characters) | 5 | 10 |
| little text, small book with large type | up to 7 | 10 |
| two columns of small type | 2-4 | 5-7 |
| print lower than 16 px on the image of the whole page: a spread, a large sheet | alone, with 2 to 9 enlarged parts | the same |

What counts is the height of the print on the image, not the size of the sheet: a large sheet with large type stays whole. Of 700 pages from medical books, 5 were cut,
and a folder held 4.4 pages on average. Pages with one planted error each, made from born-digital books:

| | wrong pages called wrong | the error pointed at | sound pages called wrong |
|---|---|---|---|
| two columns of small type | 29 of 31 | 27 of 31 | 7 of 17 |
| spread, with parts | 27 of 28 | 27 of 28 | 3 of 11 |
| spread, one image only | 26 of 28 | 26 of 28 | 2 of 11 |
| four pages on one sheet, with parts | 20 of 21 | 19 of 21 | 2 of 7 |
| four pages on one sheet, one image only | 20 of 21 | 19 of 21 | 4 of 7 |

On these clean pages (print 10 to 15 px high) the parts made no difference that can be shown. They stay as a precaution for blurred scans and smaller print, which were not tested.

Typing out 53 pages, 10 to a folder: Claude Sonnet 5.6 got 391 of 393 test items right, PaddleOCR-VL 1.8 on an 8 GB card 390. Haiku got 386, left out
a column once and wrote a text for a blank page, so it only looks. **No route reads the labels inside figures and flowcharts.** A test in the program names pages
whose new text is much shorter than the old, and text on pages without print.

### What it costs

API list prices of December 2026, US$, for ordinary pages. More text costs more, above all to type out; `look` prints the numbers for your book:

| | look at every page (Haiku) | type out 3 in 10 (Sonnet) | type out every page (Sonnet) |
|---|---|---|---|
| 60 pages | 0.10 | 0.53 | 1.76 |
| 300 pages | 0.50 | 2.65 | 8.82 |
| 600 pages | 1.00 | 5.29 | 17.63 |
| 1,000 pages | 1.67 | 8.82 | 29.39 |

On a subscription there is no bill; the work uses up part of the weekly limit. **The shares are an estimate.** Anthropic publishes no such numbers, and an agent that
reads many images in one conversation uses several times more than one that reads few:

| estimated share of a week | Pro | Max | Ultra |
|---|---|---|---|
| look at 600 pages | 0.6-3.8% | 0.1-0.8% | 0.1-0.4% |
| type out 600 pages | 11-20% | 2.1-4.0% | 1.1-2.0% |

### What this computer can do

`pc_check.py` decides by these numbers; `--try <pdf>` measures 3 pages of the book instead of guessing.

| computer | way | 600 pages take about |
|---|---|---|
| NVIDIA card with 8 GB, 16 GB of memory, 30 GB of free disk | PaddleOCR-VL 1.8 with vLLM, text and tables (Windows: needs WSL2) | 1-2 hours (5-8.9 pages a minute, measured) |
| the same without vLLM | the same engine | 8 hours (1.3 pages a minute, measured) |
| no card, desktop with 12 threads | RapidOCR, text only, **tables fall apart** | 42-59 minutes (measured) |
| no card, old laptop | the same | several times that (not measured) |
| Mac | RapidOCR or Surya | never measured: use `--try` |

## Choosing your hardware tier

The zero-setup `fitz`-only default (step 1 below) is the **right** starting
point for born-digital ebooks — most personal libraries are mostly
born-digital, and `fitz` alone handles them at essentially no cost. The rest
of the ladder (steps 2-5) is **opt-in**, only needed once you actually have
scanned books to process. Which of those opt-in steps are practical depends
on your hardware:

**Surya ≥ 0.20 changed what this table means.** OCR is no longer a pip-install
plus a PyTorch batch size; a single ~650M-parameter VLM does OCR, layout and
tables together, behind an OpenAI-compatible **inference server** — vllm on
NVIDIA (shipped as a Docker image), llama.cpp everywhere else. So the tier
question is now "which server can I stand up, and how big a KV cache does it
want", not "how large a batch fits". Setup commands, the interface contract and
the memory caps are in [`surya-adapter.md`](surya-adapter.md); this table is
only for sizing. The Embedding column was written for `bge-m3`; ask-your-library now
defaults to `qwen3-embedding:0.6b` for corpora, whose fit on these tiers has not been measured here.

| Tier | Text (born-digital) | OCR (scanned) | Vision QC model (ollama) | Embedding (semantic index) | Skip / caveats |
|---|---|---|---|---|---|
| No GPU (CPU-only) | fitz — full speed, this is your whole pipeline | RapidOCR (`converter/rapidocr_adapter.py`): 4–6 s/page measured, text lines only ([details](surya-adapter.md#alternative-adapter-rapidocr-no-graphics-card)). Surya on llama.cpp runs too but at ~100 s/page — a handful of pages, never a book. | Skip local vision QC → rely on deterministic QC only | bge-m3 on CPU OK for a small library, else grep-only | Tables of a scan come out as loose lines. |
| Apple Silicon 8 GB | fitz | llama.cpp Metal build (`brew install llama.cpp`). Cap `SURYA_INFERENCE_PARALLEL=1`; weights ~1.5 GB but the default KV cache is far larger | minicpm-v:8b Q4 is tight in 8 GB unified; prefer a smaller VLM (e.g. llava-phi3, moondream), and never concurrent with the OCR server | bge-m3 via ollama Metal | Avoid PaddleOCR-VL (poor Metal support) |
| Apple Silicon 16 GB+ | fitz | llama.cpp Metal, `SURYA_INFERENCE_PARALLEL=2-4` | minicpm-v:8b comfortable | bge-m3 | PaddleOCR still Mac-weak — leave it off |
| NVIDIA 8 GB | fitz | llama.cpp CUDA build with `-ngl 99`, `--parallel 2 --ctx-size 24576`. vllm technically fits but leaves nothing for anything else | minicpm-v:8b Q4 (~6 GB) — load sequentially, never concurrent with the OCR server | bge-m3 | Don't hold OCR + vision + embed resident at once. On Windows, vllm means WSL2 + Docker; use llama.cpp instead. |
| NVIDIA 16 GB+ | fitz | vllm via Docker + NVIDIA Container Toolkit — the intended production route | minicpm-v:8b at higher precision, or qwen2.5-vl:7b | bge-m3 (can stay resident) | Everything concurrent; reference tier |

Speed anchors to set expectations before committing a whole library to a
method: `fitz` text extraction runs ≫50 pages/s; a `pdfplumber` table pass runs
2-10 pages/s; a local VLM QC pass runs ~3-8 s/figure. For Surya 0.22
specifically, the one measured point we have is **CPU** (llama.cpp, no GPU
offload, one slot, a dense two-column synthetic page at 300 DPI):
**~0.01 pages/s — 100 s/page**: a 500-page book would take ~14 hours, which
is why the CPU-only row names RapidOCR instead. GPU throughput is
hardware-dependent and is not measured here; treat the pre-0.20 "1-4 pages/s"
figure as no longer applicable, since it described a different architecture.

**Image resolution.** Surya 0.22 wants images ≤ ~2048 px wide (96-192 DPI for
US Letter). `surya_ocr_pdf()` renders at 300 DPI (~2550 px), so the shipped
adapter downscales and maps bboxes back to original pixels. An adapter of your
own must do the same or the model sees inputs it was not tuned for.

## The ladder

| Priority | Method | Cost | Notes |
|---|---|---|---|
| 1 | `fitz` text extraction (or `markitdown`) | 0 | Default path for born-digital PDFs |
| 2 | Local OCR engine A (GPU, e.g. Surya) | 0 | Default OCR engine — CJK + Latin. Invoked as a subprocess through the adapter contract in [`surya-adapter.md`](surya-adapter.md), so any engine can take this rung. |
| 3 | Local OCR engine B (fallback, e.g. PaddleOCR-VL) | 0 | Used when engine A's output looks wrong; tends to run away on dense tables, so it's fallback-only, not default |
| 4 | Local vision model via a local inference server (e.g. ollama running a small vision model) | 0 (no hosted LLM tokens) | Weak but free; good for a rough bounding-box suggestion or a sanity check |
| online | A model types the page out from its image (`page_check.py retype`) | see "What it costs" | Not a rung of `--batch-dir`. Chosen by the user: at once when it is urgent, otherwise for the wrong pages when no engine above is set up or none of them helps |

`tesseract` is deliberately excluded from this ladder: for CJK text in
particular, its output quality was too poor to be usable, and every project
that tried it ended up needing a better engine anyway. Skip straight to a
modern OCR model (step 2).

## The table rung (orthogonal to the OCR ladder)

The ladder above is about *reading text off a page*. Extracting **table
structure** is a separate problem, and it bites even on born-digital pages the
OCR ladder never touches: `pdfplumber` finds tables by ruling lines, so it
silently drops borderless / shaded-row tables and collapses some multi-column
tables into one column (values survive but the row↔column binding is
destroyed — worse than a missing table, because it reads as clean data).

`T2N_DOCLING=1` (default **off**) adds [Docling](https://github.com/DS4SD/docling)
as an alternative table source. It is invoked **only on pages the existing
table gate already flags** — never the whole book — and only replaces
`pdfplumber` for a page when it actually returns a table; otherwise that page
falls back to `pdfplumber`, whose known collapse modes stay guarded by the
page-frame and page-furniture rules. **The fitz text stream is never handed to
Docling** — it reorders page content, so only its *tables* are used, never its
reading order.

Docling runs as a persistent worker in its own venv over a line-delimited JSON
protocol (model cold start ~4–12 s, reused across the whole batch), and its
tables pass through the same flag-only QC gate as everything else
(content-retention, ragged-row, empty-first-cell, run-together, multi-value,
single-column) plus an oracle-gated ligature repair (`T2N_LIGATURE_REPAIR`,
default on) that fixes glyph-drop corruption (`speciic` → `specific`) only when
the source page's own text layer confirms the correct spelling. It is MIT and
**not** in `requirements.txt` — install it separately and point
`DOCLING_VENV_PY` at its interpreter.

`DOCLING_DEVICE` picks the accelerator, and defaults to `auto`: CUDA if torch
sees it, else Apple-Silicon MPS, else CPU. Set it explicitly (`cuda` | `mps` |
`cpu`) only to override that probe — e.g. forcing `cpu` on a box whose GPU is
already saturated by an OCR run. The resolution happens inside the worker,
which is the only process with torch importable; the chosen device is printed
to stderr at worker startup.

A frontier model is still the way for figures and charts whose layout has to be understood, which no OCR engine does. That
is asked for one figure at a time, see the `figure-remap` skill.

## A text layer can lie

`fitz` (or any text-layer extractor) returns whatever the PDF stores. That can be text that has nothing to do
with the page: old OCR that misread everything, a font whose character table is wrong, a layer shifted by one
page. Twelve of fifteen such test books passed every automatic check of the converter. So:

- `--batch-dir` makes two cheap checks to choose the first route, for the whole book: fewer than 100
  characters on the first 5 pages together (`SCAN`), and less than half ordinary characters on 5 sampled pages
  (`FITZ-FAIL`). Either one sends the book to the OCR engine. **Passing both does not mean that the text is right.**
- Whether it is right is found out by looking at every page, image next to text (`page_check.py look`, see "The order for one book").
- Single pages change only through `page_check.py replace` and `retype`; the converter never mixes engines inside a book
  on its own.

## OCR output can fail silently too

The ladder's whole premise is that a step can succeed loudly and be wrong, so
the OCR rung gets the same treatment as the fitz rung. `surya_ocr_pdf()` counts
unparseable adapter output lines, images the adapter never answered for, and
pages that came back empty; after assembly it **raises** rather than writing a
markdown file if the empty-page ratio or the mean characters per page falls
outside `T2N_OCR_EMPTY_PAGE_MAX` (0.35) / `T2N_OCR_MIN_CHARS_PER_PAGE` (200).
The failure this exists to catch: a scanned book that once produced a 20 KB
`full_text.md` where ~1.6 MB was expected, and reported success in KB. Both
thresholds and their calibration are documented in
[`surya-adapter.md`](surya-adapter.md).

## Practical guidance

- Run OCR through an isolated Python environment per engine (these tools
  have finicky, sometimes conflicting dependency stacks — GPU driver
  bindings especially).
- On Windows, any OCR engine invoked as a subprocess should be read back in
  bytes mode and decoded explicitly as UTF-8 with error replacement — do not
  rely on the platform's default text-mode decoding, which can crash on
  legitimate UTF-8 subprocess output.
- Batch conversions should auto-route flagged pages to OCR rather than
  requiring a human to notice a bad conversion after the fact; single-file
  conversions can leave the decision to the caller.
