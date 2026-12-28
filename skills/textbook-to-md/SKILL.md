---
name: textbook-to-md
description: >
  Convert PDF/EPUB textbooks to searchable markdown files for an AI agent's own reference.
  Use this skill whenever: (1) the user asks to convert a textbook/PDF chapter to markdown,
  (2) you need to search textbook content and no markdown version exists yet,
  (3) batch-converting a set of reference books into a knowledge base,
  (4) the user wants a book put into the library or checked: "把這本書轉成你能讀的，收進書庫",
  "檢查這本書", "make this book readable for you".
  Conversion is local and costs no tokens. Before any page is sent: the cost, one question; slides, handouts and own scans are checked for patient data first.
---

# Textbook-to-Markdown Converter

> This skill calls scripts in your clone of the textbook-to-note repo. At
> install time, replace `{REPO}` below with the absolute path of the clone.
> **Installed as a Claude Code plugin?** Then `{REPO}` is `${CLAUDE_PLUGIN_ROOT}` —
> Claude Code fills in that path when the skill loads. If the previous line shows a
> `$`-placeholder instead of a path, the skill was copied by hand: use the clone's path.

## One sentence: a PDF into the library

The user gives a PDF and says "把這本書轉成你能讀的，收進書庫", or something like it. The job is done when

1. the book is in `CORPUS_DIR` and its text is what is printed on the pages,
2. `page_check.py status <book>` prints `checked`, and
3. the user has the report below.

A conversion that ends with `[OK]` proves none of this: a PDF can carry a text layer that has nothing to do
with its pages, and only somebody who sees both can tell. Use the Python in `{REPO}/.venv` and run
from `{REPO}`; `python shared/config.py` prints the folders. `<book>` is the folder name under `OUTPUT_DIR`.

**Ask only about these**, otherwise go on without stopping: pages that may hold patient data (never for a published book), whether it is urgent, which
way to take, permission to install an OCR engine, and the cost of sending pages. Put what you can into one message.

**Until the user has agreed in step 3, open no page image and read none of the book's text.**

### The way there

1. **What is it?**
   - **A published book**: go on with step 2. It holds no patient's personal data, so there is nothing to check and nothing to ask. It is one when
     the user says so, or when the file name plainly names a published title (author, title, edition, publisher). Say `--kind book` in step 3.
   - **Slides, a handout, a scan somebody made, a file from a hospital, or you cannot tell**: check it for patient data, on this computer.
     `python converter/patient_check.py "<the PDF>"` prints page numbers and kinds, never the text. A file with an ISBN and an imprint in front is taken
     for a published book there, too, and not searched; `--kind other` searches it all the same.
   - Pages are named, or could not be checked: tell the user the numbers and the path of `look_yourself.html`. They open it; you do
     not. They choose: leave these pages out, leave the whole file, or "I looked, there is nothing".
   - Such a scan has no text to check. With an OCR engine set up and time to wait, let it read the scan first (it sends nothing), then run the
     check again with `--text <its full_text.md>`.
   - It always misses some (handwriting, faces, names without a label, cases told in sentences). Say so, and never say that a
     file is free of patient data. From a hospital system, or the user is not sure: do not send it.
2. **Convert**, unless `OUTPUT_DIR/<book>/full_text.md` is already there:
   `python converter/convert.py "<the PDF>" --glossary-pairs`. "Almost no text was found" means a scan. A PDF whose text can be
   selected is free and best: ask whether the user can get one.
3. **Ask how to go on.** First: is it urgent?
   - **Urgent**: online. `python converter/page_check.py look <book>` sends nothing and prints the cost of this book; pass it on. Add `--kind book` for a
     published book, `--kind other` for anything you checked in step 1; it is remembered.
   - **Not urgent**: run `python converter/pc_check.py --pages <N>` as well and put both next to each other: this computer (hours,
     free, tables or not) and online (US$, estimated share of the weekly limit). For example: "600 pages. Your computer: about 2
     hours, free. Online: about US$18 for typing out every page, by estimate 11-20% of a week on Pro." When they choose this computer and an engine is
     installed, `python converter/pc_check.py --try "<the PDF>"` reads 3 pages and gives the real time. Always do that on a Mac.
   - Either way, the look in step 4 sends every page. Working on this computer only means that the redoing stays here.
   - The weekly shares are estimates; say so.
   - **They do not want pages sent**: skip step 4, put the book into the library unchecked, and begin the report with it: nobody has compared the
     text with the pages.
4. **Page look.** `python converter/page_check.py look <book> --user-agreed`, with `--hold LIST` for the pages to leave out, or
   `--no-patient-data` when the user looked at the named pages and says that there is nothing. It writes folders of about 5 ordinary
   pages: fewer with much text on a page, up to 7 with little. A page whose print would be too small, such as a spread or a large sheet, is alone in its folder,
   with enlarged parts next to it.
   Give each folder to its own subagent on a cheap model that sees images (Claude Code: `model: haiku`), 3 to 6 at a time, with this and nothing else:
   "Read `<folder>/PROMPT.md` and do what it says." Then run `look <book>` again, until it stops handing out folders. Do not put
   folders together: ten pages at once and the same model misses a third of the wrong ones. No subagents? Do the folders
   yourself, one page after the other, and say that it costs more.
   The text of a held page is still in the book, and a later search would send it. Offer to empty it: `page_check.py give-up <book> --pages LIST`.
5. **Redo only the pages it calls wrong.** With an OCR engine on this computer: see the tools below. Without one, or when it is urgent:
   `python converter/page_check.py retype <book>` writes folders of up to 10 page images; give each to a subagent on a careful model (Claude
   Code: `model: sonnet`; Haiku left out a whole column once and wrote a page of text for a blank one), then run `retype <book>` again, which puts the text in.
   Then `look <book>` once more: it hands out the redone pages only.
   - `look at page N yourself`: the new text is much shorter than the old, or stands on a page without print. Compare it with the image.
   - Pages wrong a second time are listed as in doubt. Try another tool, or compare them yourself and store the result: `page_check.py settle <book> --pages LIST --as
     good`, or `--as doubt` when it stays open. About one sound page in five is called wrong; `good` is a normal answer.
   - A page that no tool can read: `page_check.py give-up <book> --pages LIST` empties it and says so in the text, so that no search finds garbage. If that would be
     the whole book, do not put it into the library.
   - **A good page** has all running text, in reading order, no number differs, and at most 1 word (Chinese: 1 character) in 100 is wrong. Pictures, their inner
     labels and page decoration do not count. Do not lower this to get done.
6. `python converter/page_check.py status <book>` says `checked`. **Library**: `python converter/convert.py --resplit <OUTPUT_DIR> --out <CORPUS_DIR> --pdf-root <folder of the
   PDF> --book <book>`. Add `--force` when the book is already in there and its text changed, and
   `--split-config FILE` when a `_split_config.json` lies next to the PDF. `invalid` means that the chapter
   names or borders are not certain while the text is complete: fix it with a split config if the cause is plain
   (`docs/corpus-maintenance.md`), otherwise say so in the report. With `VAULT_SEARCH_DIR` set, run
   `python converter/post_convert.py --index` instead.
7. **Report** in the user's language, short:
   - how many pages the book has, how many were looked at, which were redone and with what
   - pages in doubt, unreadable, left out or taken for blank paper (very faint print can look blank: name them, the user has a look), or that there are none; if the old text layer was not used, say so
   - what was sent to Anthropic (or your provider): image and text of the looked-at pages, and all text you read; and what it cost by the printed estimate
   - that a look finds most errors, not all: check doses and thresholds against the PDF. Labels inside figures and flowcharts are not read by any route
   - one example of how to ask this book a question

**You cannot look at images here** (a rule or hook on this computer forbids it, or your model cannot see)? Do not work around it.
With the user's yes, read the texts of the 20 pages that `pages <book>` picks instead (not the whole book): garbage, empty pages and codes show there too. Put the book into the
library unchecked, and begin the report with it: nobody has compared the text with the pages, and what the user would have to allow for that.

**The user wants less than every page**: `page_check.py pages <book>` picks 20, you compare them, `page_check.py record <book> --looked LIST --bad none`
stores it. When one is bad, look at more until you can name the first and the last bad one. It can miss scattered errors; say so.

### Tools for redoing pages

Which one helps depends on the book; try, look, compare.

- **A local OCR engine**, when `SURYA_VENV_PY` and `SURYA_ADAPTER` are set.
  It sends nothing while it recognises; the look afterwards does.
  `page_check.py pages <book> --pages LIST --pdf-only` writes `OUTPUT_DIR/_page_check/<book>/pdf/<book>_pages.pdf`;
  then, with the environment variable `OUTPUT_DIR` set to a new empty folder for this one command,
  `convert.py --batch-dir <that pdf folder> --force-surya` writes `<book>_pages/full_text.md` there.
  `python converter/page_check.py replace <book> --pages 13-23 --from new.md --how "engine"` puts them in: `new.md`
  has one `<!-- page N -->` line before each page, counted from 1 or with the listed numbers. All other pages stay
  byte for byte as they were; the chapters are split again.
- **Another engine** behind the same two variables: `docs/surya-adapter.md` lists three, one of them for
  computers without a graphics card.
- **The converter's own switches**, for text that is right but out of order: `T2N_COLUMN_SORT=0`,
  `T2N_COLUMN_GUTTER_CHECK=0`, for OCR `T2N_OCR_GUTTER=1`. Convert into another folder and take only the bad pages.
- **Online**: `retype`, see step 5. Any pages: `retype <book> --pages LIST`.
- **A better PDF** of the same book from the user.

### A scan, or a book whose text layer is useless throughout

Do not install anything before the user said yes. In step 3 the choice is between:

1. **A PDF whose text can be selected**, if the user can get one. Free, best quality.
2. **This computer.** `pc_check.py` says which way fits. Without a graphics card: RapidOCR, about 320 MB, about 5 seconds a page on a
   desktop with 12 threads, several times that on an old laptop; it reads lines of text, tables come out as loose lines and the look will call them wrong.
   With an 8 GB NVIDIA card: PaddleOCR-VL 1.8, about 30 GB of disk, on Windows with WSL2 for the fast way. Install it as in `docs/surya-adapter.md`, then
   `convert.py --batch-dir <folder with only this PDF> --force --force-surya`, and go on with step 4.
3. **Online, every page typed out**: about US$3 per 100 ordinary pages at the Claude Sonnet API list price of December 2026; on a subscription it counts
   against the plan. Convert as in step 2 (it leaves empty pages) and start `look`: pages without text are not sent, they are listed as to redo at once. Go on with step 5.

### EPUB

Convert it (`convert.py book.epub`), skip steps 3–5 (`status` prints `no pages to check`), go on with step 6. The patient
check reads PDFs only: when it is not a published book, ask the user instead.

## Purpose

Convert PDF or EPUB textbooks into **searchable markdown** that the agent can
grep/read directly, eliminating the need for PDF-library extraction at every
query.

Output lives outside the note vault, at the path configured by
`OUTPUT_DIR` in `shared/config.py` (default `./output/`), and is
for the agent's consumption, not for the user's reading.

> **Figures are on-demand, not pre-extracted.** This skill produces markdown
> text only. Figures are extracted one at a time *when a note needs them*,
> via the `figure-remap` skill's entrypoint (QC-gated). Do not batch-extract
> a whole book's figures into a `figures/` folder — that approach does not
> scale and is unnecessary since the on-demand path already handles it. A
> legacy `figures/` folder may exist for books converted before this design;
> new conversions are markdown-only.

## When to use

- User explicitly asks to convert a textbook or chapter
- You need to search textbook content and want to avoid per-query PDF
  re-parsing overhead
- Building up a knowledge base from a personal library of reference books
- Before starting work on a new topic, convert the relevant chapters first

## Quick reference

```bash
# Single file
python {REPO}/converter/convert.py "path/to/chapter.pdf"

# Single file with custom output and label
python {REPO}/converter/convert.py "path/to/chapter.pdf" "output.md" --book-label "Author Title 2e — Ch32"

# Batch-dir: convert ALL PDFs in a directory tree (auto chapter split; source PDFs are never modified)
python {REPO}/converter/convert.py --batch-dir "path/to/your/textbook/folder"

# Force re-convert (ignore existing md)
python {REPO}/converter/convert.py --batch-dir "path/to/your/textbook/folder" --force

# Force OCR for ALL PDFs in batch-dir (bypass the text-extraction path entirely).
# Use when the text layer "looks" healthy but quality is actually bad (OCR-overlay
# scans, some digitized reprints) — auto-detection won't trigger because the text
# layer passes the shallow check.
python {REPO}/converter/convert.py --batch-dir DIR --force --force-surya

# EPUB → markdown (the 2nd arg is a FOLDER, not a .md file)
python {REPO}/converter/convert.py "path/to/book.epub" "<OUTPUT_DIR>/Author_Title_2e_2022"
```

Batch mode skips files whose markdown already exists and is newer than the
source PDF. Batch-dir mode saves progress to `batch_progress.json` — if
interrupted, re-running resumes where it stopped. `--batch-dir` also picks
up `.epub` files automatically.

### EPUB support
- Uses `pandoc` (`epub → gfm`). EPUBs are reflowable, so there are no
  `<!-- page N -->` markers; files carry a `<!-- SOURCE: epub -->` marker
  instead.
- If pandoc emits proper heading markup, that drives the chapter split. If
  the EPUB is CSS-styled with no semantic headings (common), headings are
  rebuilt from the TOC link table + body anchors before splitting.
- Output is a **folder** of `chNN_*.md` + `full_text.md` (same shape as a PDF
  book) — the single-file 2nd argument is the output **directory**, not a
  `.md` path.
- Requires `pandoc` on `PATH`. Figures are not extracted from EPUB (the
  on-demand figure flow is PDF-only).

### Batch-dir features
- Recursively finds all PDFs, auto-outputs to `<OUTPUT_DIR>/{PDF_stem}/`
  (`OUTPUT_DIR` from `shared/config.py`; default `./output`)
- Produces `full_text.md` (complete with `<!-- page N -->` markers) plus a
  chapter split
- Ends by naming the books whose text nobody has compared with the pages yet
- **Chapter-splitting priority**: PDF bookmarks → pattern detection →
  force-split (every 30 pages)
- **Sends a PDF to the local OCR engine** on two cheap signs: (1) fewer than 100
  characters on the first 5 pages together; (2) mostly unusual characters on 5
  sampled pages. Passing them does not mean that the text is right. Without an
  OCR engine such a book fails with an explanation. Output is
  `full_text.md` with page markers, and a chapter split is *attempted* on the
  OCR'd text too (numbered-heading patterns often survive OCR); it is
  best-effort and simply yields no chapters when heading detection fails

## Output structure

```
<OUTPUT_DIR>/                       ← default ./output (shared/config.py)
├── Author_Title_Edition_Year/
│   ├── ch01_Chapter_Title.md      ← conversion produces md only
│   ├── ch02_....md
│   ├── full_text.md
│   └── figures/                   ← LEGACY ONLY — not produced by conversion
└── Another_Book/                  ← single-file conversions use the same <book>/full_text.md layout
```

Figure-registry generation (`figure_registry.json`) is an optional external
hook, not a shipped script — set the `FIGURE_REGISTRY_SCRIPT` env var to a
generator script if you have one; if unset, `post_convert.py` skips that
step.

==Conversion writes `.md` files only.== A `figures/` subdirectory is legacy —
present only on books converted before the on-demand switch. New conversions
never create one; figures are pulled on demand by `figure-remap`.

## What the converter produces

Each markdown file contains:
- **Page markers**: `<!-- page X -->` at every page boundary, to map content
  back to the source PDF
- **Cleaned text**: control characters removed, broken/hyphenated words
  rejoined, grep-searchable
- **Tables**: extracted as markdown tables (a low content-cell threshold is
  used to avoid discarding real tables)
- **Figure/table reference markers**: when the text mentions a figure or
  table (`Fig. 32.1`, `Table 31.2`, etc.), an HTML comment
  `<!-- REF: Fig. 32.1 → see PDF page X -->` is inserted so the agent knows
  where to look in the original PDF

## Searching converted textbooks

Two search methods:

### 1. Keyword search (grep) — exact match, 0 tokens
```bash
grep -r "your search term" "$OUTPUT_DIR"      # default ./output
```

### 2. Semantic search (optional) — concept match
If the user has handed the corpus to ask-your-library (Profile C: `convert.py
--resplit` → ask-your-library's `corpus.py add` — see `docs/setup-details.md`
Step 5), a `textbook_search` tool becomes available for concept-level
queries that don't depend on exact wording.

### Search strategy
- **Known keyword** → grep first (fastest, exact)
- **Concept/topic exploration** → semantic search (finds related content
  even with different phrasing)
- **Both** → grep for precision, semantic search for coverage

## Post-conversion pipeline

After converting new books, run the post-pipeline:
```bash
# Full pipeline: verify quality + refresh index.md + refresh figure registry + ask-your-library hand-off
python {REPO}/converter/post_convert.py

# Or individual steps:
python {REPO}/converter/post_convert.py --verify   # check quality only
python {REPO}/converter/post_convert.py --resplit-only  # re-split new / re-converted books into CORPUS_DIR
python {REPO}/converter/post_convert.py --index    # that, then ask-your-library corpus.py add CORPUS_DIR
```

The pipeline does **not** extract figures — it only verifies page markers,
refreshes `index.md` + `figure_registry.json` from whatever figures already
exist, and (optionally) hands a `--resplit` corpus root to ask-your-library's
`corpus.py add`, which indexes and audits it. This repo never indexes
anything itself; with `VAULT_SEARCH_DIR` unset the hand-off prints the
command and `[skip]`. Figure extraction is never a batch post-step.

Missing page markers do not block indexing by design — EPUBs (reflowable)
and some vector-glyph PDFs legitimately lack `<!-- page N -->` and index with
page metadata = 0.

### Figures — do NOT batch-extract
No pre-extraction step. A whole-book batch figure dump is retired and should
not be run on new books. When a note needs a figure, `figure-remap` extracts
that single figure on demand with QC. See "Using figures in notes" below.

## Chapter splitting (batch mode)

### Chapter detection patterns (in priority order)
1. `Chapter N` / `CHAPTER N` — standard
2. `Part N` / `PART N` — with roman numerals (`Part III`)
3. `Section N` / `SECTION N` / `Unit N`
4. Numbered headings: `1 Introduction`, `23 Shoulder` (digit + title-case
   text)

### Running header deduplication
Many textbooks repeat `Chapter N Title` as a running header on every page.
Only count the **first occurrence** of each unique chapter number — track a
`seen_chapters` set and skip duplicates.

### Force-split rules
- No chapter breaks detected AND >200 pages → split every 30 pages
  (`pages_0001-0030.md`)
- Single output file >500K words → re-split (likely missed chapter breaks)

### Output naming
- Folder name = PDF filename without `.pdf` (use an
  `Author_Title_Edition_Year` convention)
- Chapter files: `ch01_Chapter_Title.md`, `ch00_Front_Matter.md`
- Forced splits: `pages_0001-0030.md`

## Citing

Always cite with year when referencing converted content:
`(Author 2e, 2021)`, not just `(Author)`.

## Using figures in notes (on-demand)

When writing or supplementing a note that needs a figure (anatomy,
classification, imaging, algorithm), extract **that one figure on demand** —
never batch-dump a book. The markdown's
`<!-- REF: Fig. 5.1 → see PDF page 42 -->` markers tell you which figure
exists and what PDF page it's on; hand that to the gate.

### On-demand workflow — single entry point
Call the `figure-remap` skill's **public entrypoint** (`figure_remap.py
extract` — not the internal gate script). The entrypoint runs deterministic
geometric matching by default and returns a stable contract:

```bash
python {REPO}/figures/figure_remap.py extract \
  --book "{Book}" \
  --fig-id "5-1" \
  --caption "<caption text from the REF marker / md>" \
  --out "path/to/your/vault/attachments/Fig_5-1_{BookShort}.jpeg" \
  --pdf "<source PDF path>" \
  --page {1-indexed PDF page from the REF marker}
```

Contract: `{status: pass|fail|escalate, match_quality: exact|uncertain|failed,
hard_fail, file, fig_id, reason, qc_degraded, qc_skipped}` — those eight keys
exactly (`figures/figure_remap.py` `CONTRACT_KEYS`; the validator raises on any
extra or missing key, so branching on the engine's internal `match_method` is
not just discouraged, it is impossible).
`status:fail` (exit 1) is a deterministic miss — a correct refusal, not a
wrong crop; fix `--page`, escalate to vision, or leave a `<!-- TODO -->`.
Read the real caption to confirm the figure depicts what you intend.

On `pass` (exit 0), embed the `--out` path (`result.file`) in the note:
```markdown
![[Fig_5-1_{BookShort}.jpeg|400]]
*Fig 5.1 — description (Author 2e, p.42)*
```

When writing a fresh note via the note-writing workflow (see
`workflows/note-writing.md`), figure harvest is Phase 3.5 — don't call the
gate manually there, the workflow does it. The manual call above is for
ad-hoc figure needs outside that workflow. Full fallback ladder + per-book
calibration: see the `figure-remap` skill.

### When to include figures
- **Always**: anatomy diagrams, classification systems, algorithm
  flowcharts, key reference images
- **Skip**: decorative images, author photos, generic stock photos
- **Ask the user** if unsure whether a figure adds value

### Figure registry
`figure_registry.json` (produced by the post-conversion pipeline) records
each book's figure status. A status of "not extracted" or "lazy-only" is
the **expected normal state** — it does not mean a batch extraction has to
run first; the on-demand gate handles extraction from the PDF regardless.

### Naming convention for note attachments
`{FigID}_{BookShort}.{ext}` — e.g. `Fig_5-1_AuthorName.jpeg`,
`Fig_32-1_AuthorName.jpeg`. Avoids filename collisions across books in your
attachments folder.

## Updating the converter

If a run ends with `textbook-to-note 有新版 …，對 AI 說『幫我更新轉檔工具』 · New version … (you have …): ask your AI agent to update textbook-to-note`, or the user asks to update,
follow `AGENTS.md` § Updating (git pull — or, for a ZIP download, a fresh folder with the user's data moved over — reinstall dependencies, summarise `CHANGELOG.md` since the
installed version). The notice is printed by the converter itself; do not go looking for releases
yourself.

## Known limitations

- **Image-based tables** (scanned/embedded as pictures): the table extractor
  can't read these. They show up as mostly-empty tables and get filtered
  out. Check the original PDF at the page number shown in `<!-- page X -->`.
- **Merged cells**: the table extractor sometimes splits or duplicates
  merged cells. Still readable, but may have redundant columns.
- **CJK OCR**: text extraction works well for CJK text in native (born-
  digital) PDFs. For scanned CJK PDFs, fall back to the sanctioned OCR
  ladder — see `docs/ocr-ladder.md`.
- **`dump_all` figures**: books where caption detection failed get
  page-based filenames (`page_0042.jpeg`) without captions. Still usable,
  but you must identify content by reading the image.
- **Windows subprocess OCR encoding**: any OCR engine run as a subprocess
  must read stdout in bytes mode and decode explicitly as UTF-8 with error
  replacement — do not rely on the platform's default text-mode decoding.

## Conversion for other PDFs

The script accepts any PDF, not just your priority set. For ad-hoc
conversions:

```bash
python {REPO}/converter/convert.py "path/to/any.pdf" "path/to/output.md" --book-label "Book Name — Chapter"
```

If no output path is specified, output goes to `OUTPUT_DIR/<pdf name>/full_text.md` — the same layout `--batch-dir` uses, so a later batch run skips it as already converted.
