# textbook-to-note

[![CI](https://github.com/drpwchen/textbook-to-note/actions/workflows/ci.yml/badge.svg)](https://github.com/drpwchen/textbook-to-note/actions/workflows/ci.yml)

Turn your own PDF textbooks into an AI-searchable knowledge base and structured, fully-cited notes — figures included. Programs on your computer do the converting; an AI does what needs eyes and judgment: comparing the pages with their text, for about US$1 per 600 pages, and synthesizing a note you can actually learn from.

**[繁體中文說明，含沒寫過程式也能照做的步驟 → README.zh-TW.md](README.zh-TW.md#第一次用從零到第一份筆記)**

**Which of these are you?**

| What you have | Your way in |
|---|---|
| A Windows or Mac computer and a paid Claude plan (Pro or higher) | **[From nothing to your first note](#first-time-from-nothing-to-your-first-note)**. No programming needed: paste and follow, about 30 minutes. |
| Only a phone or tablet, a free Claude account, or a computer you may not install things on | You cannot finish the installation steps. Take the **no-install route** below this table; it needs a browser and a Google account. |
| ChatGPT, Gemini or another subscription, but no paid Claude plan | The steps are written for Claude Code and have not been tried with another AI, so we cannot promise that they work. Start with the **no-install route**. |
| You are at home in a terminal | [5-minute quickstart](examples/quickstart.md), or [install as a Claude Code plugin](#install-as-a-claude-code-plugin). |

**No-install route (Gemini Notebook, formerly NotebookLM)**

1. Open [notebook.google.com](https://notebook.google.com/) in a browser, sign in with a personal Google account (a school or hospital may have switched it off for theirs) and create a new notebook.
2. Upload a PDF as a source. For a first try, use [this sample chapter](https://github.com/drpwchen/textbook-to-note/raw/main/examples/sample/OpenStax_Anatomy-and-Physiology-Ch1_1e_2013.pdf) (the link downloads it to your Downloads folder; on a phone, look in the Files app).
3. When the book shows up in the list of sources (on a computer, on the left), paste all of this into the chat box and press Enter or the send button:

   ```text
   From the OpenStax chapter, write a note on homeostasis: first the main point in one sentence, then one part on negative feedback and one on positive feedback, with a source for every point. End with three questions to test me, without the answers.
   ```

4. Click a source number in the note to jump to the original text and check it. For your own book, change the book, the topic and the parts.

How it differs from this tool: **no printed page numbers**, and nobody checks whether the text inside the PDF is what is printed. The whole book is uploaded to Google; do not use files with patient data. One file can have up to 200 MB or 500,000 words. We did this in a desktop browser with a paid Google account and the Chinese version of the text above, and had a note in about a minute; phones and free accounts are untested and may look or behave differently.

> 🧋 Saved you some time? [Buy me a drink](https://drpwchen.com/en/support/).

## First time: from nothing to your first note

No programming needed. Once it is installed, one sentence to Claude ("make this book readable for you and put it into the library") converts a book and checks it. You practise on the bundled sample chapter (OpenStax *Anatomy and Physiology*, ch. 1, openly licensed) and get a note with page numbers and figures, then do the same with your own book. Allow about 30 minutes, most of it downloads.

### Before you start

| | |
|---|---|
| **Computer** | Windows 10/11 or a Mac (Apple silicon or Intel). Phones and tablets do not work. No graphics card needed. 1 GB of free disk. |
| **Downloads** | Python, Claude Code, this tool (about 4 MB) and its packages (about 120 MB, 310 MB installed). |
| **Cost** | The tool is free. Checking a book and writing notes use Claude Code, which needs a paid Claude plan (Pro or higher); a free account does not work; ChatGPT and other subscriptions are untested. For a 600-page book, having every page compared comes to about US$1 at API list prices (December 2026), typing out 3 in 10 pages again to about US$5, a whole scan to about US$18; more for pages with much text. On a plan you pay nothing extra; it uses part of the weekly limit, for Pro an **estimated** 1–4% for comparing and 11–20% for typing out a whole book. Claude tells you the numbers for your book and asks once before it starts. |
| **What leaves your computer** | Converting runs on your computer. Then Claude asks. For slides, handouts, scans you made yourself and files from a hospital, a check for patient data comes before that, also on your computer; a published book does not need it. **If you agree, the image and the text of every page are sent to Anthropic**, once for comparing and again for pages that have to be redone; you can name pages to leave out. If you say no, no page is sent for checking, and the book is marked as not checked. What Claude reads for a note or a question is sent too, whatever you chose. If nothing at all may leave the computer, do not use Claude for the book; run [the commands yourself](#fallback-the-commands-without-claude), which send nothing from your book. The tool also asks GitHub at most once a day whether a new version exists, with none of your data. |
| **Do not put in** | Patient records, reports, or anything that identifies a patient. The check for patient data, meant for slides, handouts and own scans, always misses some (handwriting, faces, names without a label); it does not make such a file safe to send. |
| **Which books work** | Best: PDFs whose text you can select with the mouse. The text inside old scans is often wrong; comparing the pages shows it, and those pages are redone. When every page is only a picture, it gives you a choice of ways. Password-protected PDFs do not work. |

### 1. Install Python

Go to [python.org/downloads](https://www.python.org/downloads/), press the download button, open the file and accept the defaults.

### 2. Download this tool

1. [Download the ZIP](https://github.com/drpwchen/textbook-to-note/archive/refs/heads/main.zip) and unpack it in your Downloads folder (Windows: right-click the ZIP → "Extract All"; Mac: double-click it), not in a folder that OneDrive or iCloud syncs.
2. Open the unpacked folder until you see `README.md` and `requirements.txt` (Windows may show just `README` and `requirements`). This is the "tool folder" below.
3. Open a terminal (a window for typing commands) in the tool folder:
   - **Windows 11**: right-click an empty spot in the folder → "Open in Terminal". **Windows 10**: click the address bar of File Explorer, type `powershell`, press Enter.
   - **Mac**: open the Terminal app, type `cd` and a space, drag the tool folder into the window, press Enter.

Whenever you use the tool, start by opening a terminal in the tool folder.

### 3. Install the packages (once, about 1–5 minutes depending on your connection)

Paste one line at a time (`Ctrl+V` on Windows, `Cmd+V` on a Mac), press Enter and wait for it to finish. It has finished when the line you can type in, as at the start, is back at the bottom (it ends in `>` on Windows, `%` on a Mac). A lot of scrolling text is normal.

**Windows**

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

**Mac**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

`Successfully installed` means it worked. Ignore `[notice] A new release of pip` after it.

### 4. Install Claude Code and put a book into the library with one sentence (about 5–10 minutes)

Install Claude Code once. Paste one line and wait for `Installation complete!` (nothing moves while it installs), then **close the terminal and open a new one in the tool folder**:

- **Windows**: `irm https://claude.ai/install.ps1 | iex`
- **Mac**: `curl -fsSL https://claude.ai/install.sh | bash`

Type `claude` and press Enter. The first time, it opens the browser for you to log in; use the Claude account with the paid plan. Back in the terminal it asks whether you trust this folder; choose "Yes". Then paste this and press Enter, to practise on the bundled sample chapter:

```text
Make the PDF in examples/sample readable for you and put it into the library
```

Claude asks before it runs a command or writes a file; read it and choose "Yes". It then does all of this by itself:

1. Sees what kind of file it is. A published book like this one goes straight on. Slides, handouts, your own scans and files from a hospital are first searched for patient data on your computer, and it names the pages to look at. Nothing has been sent yet.
2. Converts the PDF to text.
3. **Asks you once**: is it urgent, may the pages be sent, and what it costs. If it is not urgent it also tells you what your own computer could do and how long that takes.
4. Has every page compared with its image. Text can look normal and still not be what is printed; only the image shows it.
5. Redoes only the pages that are wrong and compares them again. Pages that cannot be saved are emptied and say so, so that no garbage gets into the library.
6. Puts the book into the library (`corpus` in the tool folder) and tells you how many pages it has, which were redone, which are in doubt, what was sent to Anthropic, and how to ask the book a question.

A look finds most errors, not all of them: in our test 38 of 42 wrong pages. Check doses and thresholds against the PDF.

### 5. Have Claude write the first note (about 5–10 minutes)

In the same window, paste all of this and press Enter (it may still ask whether it may run a command; choose "Yes" again):

```text
The tool is already installed; do not reinstall it. Follow workflows/note-writing.md and write a note on homeostasis, without stopping to ask me.
- Use only the textbook content in corpus/. Give every point its book, chapter and printed page number (convert with page_labels in _manifest.json); leave out anything the book does not say.
- Include Figure 1.10 and Figure 1.11: extract them with figures/figure_remap.py extract, the PDF is in examples/sample/, use the Python inside .venv. Open each image and check it against its caption before you use it.
- Save it as notes/homeostasis.md with the images in notes/images/, plus a copy I can open in a browser as notes/homeostasis.html.
- Then check every point against the source text, and tell me where the files are and which points I should check in the PDF myself.
```

When it is done, double-click `homeostasis.html` in the `notes` folder (if two files are both shown as `homeostasis`, take the one with the browser icon).

AI can still be wrong. Always check doses, thresholds and contraindications against the PDF; that is what the page numbers are for.

### 6. Use your own books

1. Create a folder named `books` in the tool folder and put your PDFs in it.
2. Open a terminal in the tool folder, type `claude`, and say this with your file name:

   ```text
   Make books/[file name].pdf readable for you and put it into the library
   ```

   When every page is only a picture and no text recognition is installed, it lets you choose: a copy whose text can be selected, recognition on your own computer (it checks what your computer can do and says how long), or online (it says what that costs).
3. Then ask it questions about the book, or paste this for a note, replacing what is in [brackets]:

   ```text
   The tool is already installed; do not reinstall it. Follow workflows/note-writing.md and write a note on [topic], without stopping to ask me.
   - Use only corpus/[the book's folder]/. Give every point its book, chapter and page number; leave out anything the book does not say.
   - Convert page numbers to the printed ones with page_labels in _manifest.json. If page_labels is empty, open the PDF with the pymupdf inside .venv and read the number printed on that page; if there is none, write "PDF page N". Do not guess.
   - Choose the 1 to 3 figures that help most: extract them with figures/figure_remap.py extract, the PDF is in books/, use the Python inside .venv. Open each image and check it against its caption before you use it.
   - Save it as notes/[name].md with the images in notes/images/, plus a copy I can open in a browser as notes/[name].html.
   - Then check every point against the source text, and tell me where the files are and which points I should check in the PDF myself.
   ```

### Fallback: the commands, without Claude

The conversion is the same as in step 4, but nobody has looked at the pages, so it ends with a line saying "Not checked against the pages". The book works all the same; to have it checked later, tell Claude "check this book".

These commands send nothing from your book to anyone. As soon as you have Claude check the book, write a note from it or answer a question about it, what Claude reads is sent to Anthropic.

#### The sample chapter (about 10 seconds)

**Windows**

```powershell
.venv\Scripts\python converter/convert.py --batch-dir examples/sample --glossary-pairs
.venv\Scripts\python converter/convert.py --resplit output --out corpus --pdf-root examples/sample --split-config examples/sample/_split_config.json
```

**Mac**

```bash
.venv/bin/python converter/convert.py --batch-dir examples/sample --glossary-pairs
.venv/bin/python converter/convert.py --resplit output --out corpus --pdf-root examples/sample --split-config examples/sample/_split_config.json
```

The first command's output must contain `Converted: 1`, the second's `{'valid': 1}`. Words like `Failed`, `Errors` or `BLOCKED` followed by 0 mean nothing is wrong. A `corpus` folder appears, with one text file per section.

#### Your own books

Put the PDFs in `books` and run these two lines. For a book over 200 pages the tool first says about how long it will take. A book converted earlier shows `skipped`: nothing to redo, not an error.

**Windows**

```powershell
.venv\Scripts\python converter/convert.py --batch-dir books --glossary-pairs
.venv\Scripts\python converter/convert.py --resplit output --out corpus --pdf-root books
```

**Mac**

```bash
.venv/bin/python converter/convert.py --batch-dir books --glossary-pairs
.venv/bin/python converter/convert.py --resplit output --out corpus --pdf-root books
```

### When you are stuck

| You see | Do this |
|---|---|
| `py` or `python3` not found | Python is missing, or the terminal was open while you installed it. Open a new terminal; if that fails, repeat step 1. |
| A Mac dialog about "command line developer tools" | Press Cancel, finish step 1, open a new terminal. |
| `needs Python 3.10 or newer` | Your Python is too old. Do step 1, delete the `.venv` folder, repeat step 3. |
| `CouldNotAutoLoadModule`, `No such file or directory`, or `requirements.txt` not found | The terminal is not in the tool folder. See step 2, point 3. |
| `invalid` in the output | The chapters of this book were not split exactly, but all the text is there. Go on, and check the chapter names yourself. |
| Claude reports citations as `UNVERIFIABLE` | The small tool that checks chapter references does not recognise the book's name. It does not mean they are wrong; check the page numbers against the PDF. |
| `An Application Control policy has blocked this file` | See [this section](examples/quickstart.md#windows-an-application-control-policy-has-blocked-this-file). |
| `claude` not found: Windows says `The term 'claude' is not recognized`, a Mac `command not found: claude` | Close all terminal windows and open a new one in the tool folder. If that fails, follow "`claude` not found" below the table. |
| Anything else | Type `claude` in the tool folder, paste the whole message and ask it to fix the problem. |

**`claude` not found**: usually it is installed, but the computer does not know where to look. The installer may only mention this and leave the setting to you. You do it once.

Windows, one line at a time in the terminal:

1. See whether it is there:

   ```powershell
   Test-Path "$env:USERPROFILE\.local\bin\claude.exe"
   ```

   `False` means that the installation did not work: repeat it as in step 4. With `True`, go on.
2. Add its place to the list where the computer looks. Paste the two lines one after the other; the second can take half a minute. They print nothing when they work; you are done when the line you can type in is back:

   ```powershell
   $currentPath = [Environment]::GetEnvironmentVariable('PATH', 'User')
   [Environment]::SetEnvironmentVariable('PATH', ("$currentPath;$env:USERPROFILE\.local\bin" -replace ';+', ';').TrimStart(';'), 'User')
   ```

3. Close all terminal windows, open a new one in the tool folder and type `claude`.

Mac, one line at a time in the Terminal app, then type `claude` (taken from the official page, not tried on a Mac by us):

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

If it still fails, see [Claude Code's troubleshooting](https://code.claude.com/docs/en/troubleshoot-install).

## Why I built this

I've loved taking notes since med school, and over the years I've built up thousands of them — but I can no longer keep every one at the same quality by hand. In an age of information overload, trustworthy high-quality sources become the precious thing, and textbooks are among the best; yet my specialty alone has 40+ designated reference books, with a single concept scattered across chapters in many of them. Reading them all cover to cover just isn't realistic. LLMs are great at long context, but you can't dump hundreds of books on one at once — so the real unlock is pairing good search and a database with teaching the AI my own note-making process, so it produces grounded, structured notes I only have to absorb.

![A note template on the left, the note the pipeline produced from it on the right](docs/assets/template-vs-note.png)

*Left: one of the templates in [`templates/`](templates/). Right: a real note in my vault, written against it — every claim traceable, every section where I expect it.*

## Which path are you on?

Not everyone wants the whole pipeline, and the parts stack in one direction — each profile
below is the one above it plus one more thing. Pick the smallest one that solves your
problem; you can move up later without redoing anything.

| Profile | What you get | What you set up |
|---|---|---|
| **A · Converter only** | Your PDFs/EPUBs as clean, greppable markdown with page markers, tables, and figure-reference markers. Search with `grep`. | `pip install -r requirements.txt`, then `converter/convert.py`. Nothing else — no GPU, no ollama, no index. |
| **B · A + the note workflow** | An AI writes structured, per-claim-cited notes from that corpus, with figures extracted through a QC gate. | A, plus the two skills in [`skills/`](skills/) and [`workflows/note-writing.md`](workflows/note-writing.md). |
| **C · B + semantic search** | Cross-book retrieval by meaning rather than keyword — worth it once "which book was that in?" stops being obvious. | B, plus the companion repo [ask-your-library](https://github.com/drpwchen/ask-your-library) and a local embedding model. Then three commands: `convert.py` → `convert.py --resplit <output> --out <corpus>` → `corpus.py add <corpus>` (run in ask-your-library). |

**This repo ships no indexer and calls none.** It produces a corpus folder; making that folder
searchable is an opt-in step done by ask-your-library with one command, `server/corpus.py add
<corpus>`. `--resplit` is what turns converted output into such a corpus (a per-book
`_manifest.json` and a root `corpus.json`, format
[`t2n-corpus/1`](https://github.com/drpwchen/ask-your-library/blob/main/docs/corpus-format.md)).
Profiles A and B need no RAG at all — no index, no embedding model, no ask-your-library. Profile A
is a fully supported end state, not a degraded one — for a few dozen books, grep over the
converted markdown is genuinely enough.

If you're having an AI set this up, tell it which profile you want; [`AGENTS.md`](AGENTS.md)
asks this first and then skips the steps your profile doesn't need.

## Why this is hard (and why naive approaches fail)

Feeding a raw PDF to a frontier model seems simple until you hit the real problems:

- **Cost & latency** — a 600-page book is 1-2M tokens. Re-reading it for every question is untenable.
- **Silent data loss** — scanned pages and broken font encodings produce garbage that the model quietly skips. You never learn your note is missing half the chapter.
- **Scrambled text** — most textbooks are two-column. Default PDF text extraction interleaves the columns, and a naive "is this garbled?" check *passes* the shuffled output because the characters themselves are fine.
- **Figures vanish** — the anatomy diagram, the classification table, the treatment algorithm: often the most valuable part of a chapter, and text extraction drops all of it.
- **Ungrounded output** — an AI writing notes from memory hallucinates. Every claim needs to trace back to a source.

This pipeline treats each of those as a distinct engineering problem with a deliberate solution, organized as five stages.

## Philosophy

- **Local-first, token-frugal** — the expensive AI is reserved for checking pages and for synthesis; extracting the text is left to programs on your computer wherever they can do it.
- **Deterministic gates over AI vibes** — every figure crop and OCR page passes rule-based QC before an AI is allowed to judge it, and thresholds are *never* tuned just to make a failing case pass.
- **Citations or it didn't happen** — every claim traces to book + chapter; AI-inferred additions are flagged.

## The five stages

### 1 · Convert — PDF/EPUB → clean markdown

PyMuPDF text extraction at ~130 ms/page. Converting costs no tokens; having the pages compared afterwards does (see [Cost](#cost)). Two non-obvious pieces:

- **A text layer counts once somebody has looked** — a native text layer can *lie*: old OCR that misread the page, a font with a wrong character table, text shifted by one page, all made of perfectly normal characters. The program makes two cheap checks (next to no text on the first 5 pages; mostly unusual characters on sampled pages) to decide whether to start with OCR, and passing them proves nothing. So, with your yes, a cheap model then compares every page with its image, and only wrong pages are done again (`converter/page_check.py look`). A book nobody looked at is named as not checked.
- **Column-aware reading order** — line-level column clustering reconstructs true reading order on two-column layouts, with an exact-fallback path so single-column pages are byte-identical to the trivial extraction. (`T2N_COLUMN_SORT=0` to disable.)
- **Signs of publisher symbol fonts are kept** — some books draw `<`, `≥`, `±` or `−` with a font that has no Unicode table, and the sign silently vanished: "< 25 mmHg" became "25 mmHg". The converter knows the glyph names of the common ones and says so when it meets one it does not know. (`T2N_SYMBOL_FONTS=0` restores the old output.)
- **Off-centre gutters are measured, not assumed** (0.9.0) — the column sort used to split every page at its centre. On BMJ-style pages, whose gutter sits at 0.59 of the width, every left-column line straddled the centre and the output alternated between the columns line by line (1,005 of 1,348 adjacent body-line pairs in one paper). The converter now measures the real gutter from the column-width lines; when the centre split would misfile lines across it, the page gets plain extraction (its `T2N_COLUMN_SORT=0` text) instead. (`T2N_COLUMN_GUTTER_CHECK=0` restores the old output.)
- **Chapter files start at their heading line** (0.9.0) — a bookmark used to cut at the top of its page, so the previous chapter's last sentence landed in the next chapter's file. A split now cuts at the line that carries the chapter title (a `Chapter 5` / `PART II` label right above it goes along); the text above stays in the previous file. On the author's 285-book corpus 142 books get text moved between adjacent files. (`T2N_SPLIT_AT_HEADING=0` restores the old output.)
- **A batch ends with a triage that checks reading order** (0.9.0) — `--batch-dir` writes `OUTPUT_DIR/batch_manifest.json` and a `batch_triage.json` for the books it converted. Besides OCR, table and split verdicts, the triage measures each two-column page's reading order from the PDF's own geometry and marks a book `REVIEW` when any page reads interleaved — the one defect every other check passes. Report only. (`T2N_BATCH_TRIAGE=0` skips it.)
- **No empty chapter files from same-page bookmarks** — a Part bookmark and its first chapter usually point at the same page, which used to leave a 0-byte `chNN_*.md` for the Part. Bookmarks that land on the same page now collapse into one chapter file; surviving files keep their names and bytes, so `chNN` numbering has gaps. Measured on 37 real books: 1,220 empty files → 1 (an out-of-order bookmark, deliberately left as is). (`T2N_SPLIT_SAME_PAGE_MERGE=0` restores the old output.)
- **Re-conversion clears its own old chapter files** — `--batch-dir` used to write a re-converted book's new chapter files over the old ones by name only, so any chapter the new split no longer produces stayed on disk and kept being indexed. After `full_text.md` is rewritten, the book's previous split files (`chNN*.md`, `pages_NNNN-NNNN.md`, only directly in that book's folder) are deleted first; a failed conversion leaves them in place, and the run log names every removed file. Measured on 39 real books: a re-conversion would have left 1,214 stale files behind, all of them without text. (`T2N_CLEAR_STALE_CHAPTERS=0` to disable.)
- **Re-split an existing corpus without re-converting** — `convert.py --resplit <corpus> --out <new dir> --pdf-root <dir>` re-splits every book's `full_text.md` by its PDF outline into a *new* directory (the source corpus and the PDFs are never written; it refuses an `--out` that overlaps either). Each book gets a `_manifest.json` — every file's PDF page range, the **real chapter number taken from the title** (not the bookmark's position), its kind (body / references / front / back), the PDF's printed page labels when it has them, and every outline entry — and is checked by a validator (no empty chapter, no page claimed by two files or skipped, chapter numbers increasing without gaps, each chapter's first pages match its title, chapter count equals the outline's). Books whose outline is broken are fixed by a per-book entry in `_split_config.json` (which outline level is the chapter, a title regex, a page offset, locating chapters by title in the text, …; every entry needs a `reason`), never by code. On the author's corpus (several hundred books): 0-byte chapter files 5,046 → 0, every book passes the validator, and a hand check of 100 random chapters found the chapter number right in 99; the miss was a book whose outline, merged from per-chapter PDFs, numbered every chapter +7 without failing any check — fixed by its config entry. `python converter/split_manifest.py --validate <dir>` re-runs the checks. `post_convert.py` holds a book that fails them alone under `_held/` (out of search; every other book is still indexed) with a `_fix_request.md` an AI agent can work from ([docs/corpus-maintenance.md](docs/corpus-maintenance.md#when-a-resplit-book-fails-validation)). Optional: `T2N_SPLIT_DEEP_HEADINGS=1` also writes outline entries below the split level into the chapter files as `##` / `###` headings (default off).
- **Table pass, gated** — `pdfplumber`'s table detection is the slowest part of conversion. We gate it behind a cheap `fitz` pre-check (ruling-line signature incl. three-line tables, plus multilingual "Table"/表 keywords), so table-sparse books convert **~3.4× faster** without missing tables. (`T2N_TABLE_GATE=0` to disable.)
- **Cross-page table merge** — textbook tables often run past a page break. Opt in with `T2N_TABLE_MERGE=1` to stitch a table that ends near a page bottom to a geometrically-matching table at the top of the next page (same column count / x-edges, no intervening heading), deduping a repeated header row and leaving a `<!-- table continues from page N -->` trace comment. Same exact-fallback discipline: default OFF ⇒ byte-identical output.
- **Page-frame pseudo-table rejection** — a page's decoration (a content frame plus the rule under the running header) gives `pdfplumber` enough intersecting edges to "find" a table covering the whole page body, with 1 column and every word on the page dumped into a single cell. That output is worse than a missing table: a real multi-column table arrives with its columns interleaved line by line, carrying its caption and every value, so it reads as clean citable data while the row↔column binding is destroyed. Candidates of one column whose largest cell exceeds 500 characters, or whose bbox alone covers half the page, are dropped and replaced by a `<!-- ⚠️ page-frame pseudo-table rejected on page N -->` comment — the page's own prose already carries the text. Measured at **9.9% of extracted tables across more than a hundred books**; on a hand-read sample of 34 pages from 10 books, 28 were genuine defects and the 6 legitimate boxed lists lost nothing (100% of their tokens are present in the page prose). Default **ON** — this corrects wrong output; `T2N_TABLE_FRAME_REJECT=0` restores the old behaviour.
- **Out-of-band review queue for misbinding** — the QC gate catches *structural* damage, but it cannot see a **misbinding**: a value merged into the **wrong row** of an otherwise clean grid (a corticosteroid dose fused into the next drug's row on a table's continuation page, a lab value's interpretation on the wrong condition). Nothing is structurally off, so the gate passes it — and it reads as clean, citable data. There's no safe automatic fix (the right value-to-row assignment is exactly what's in doubt), so instead of guessing we **flag the high-risk subset for a second opinion**: continuation-page tables (where orphan-row fusion lives) and dosage/threshold tables (`mg`, `mL`, `mg/kg`, `IU`, dose ranges — a wrong value here is the worst output the tool can produce). Each gets a `<!-- ⚠️ table needs out-of-band review … verify against PDF page N -->` marker and a queue entry; the second opinion is a bring-your-own-model pass (fast text model first, vision as escalation). In testing, ~**1 in 6** continuation×dose tables carried a high-severity misbinding versus ~0 in a random table sample — the danger concentrates exactly where both triggers meet. Opt in with `T2N_REVIEW_QUEUE=1` (default OFF; recommended ON for clinical corpora). Details, the failure mode, and a hazard-primed verifier prompt: [`docs/table-review.md`](docs/table-review.md).
- **Spanned category-header collapse** — dense drug×attribute grids (rehab pharmacology references are the worst case) carry section headers like "Corticosteroids: Used to reduce inflammation." that the extractor broadcasts across *every* column, producing a phantom full-width data row that shifts the alignment of the real rows. A genuine data row never repeats one sentence-length string across all its columns, so the signature is unambiguous: any row whose ≥3 non-empty cells are the identical ≥15-char string is re-cast as a single header cell. Structural only — it never moves a value between rows, so it cannot create a misbinding. Measured on one book: **130 of 232 tables (56%)** carry the pattern. Default **ON** — corrects wrong output; `T2N_TABLE_HEADER_COLLAPSE=0` restores byte-identical output.
- **Whole-book table-failure warning** — table loss is bimodal: a book either extracts tables fine or silently loses every one. If `pdfplumber` parses 0 pages while `fitz` opens the file, or a book yields 0 tables despite ≥10 table captions, the conversion report and the markdown itself get a loud warning instead of nothing at all. Detection only — extraction is unchanged. Fires on 22 of 34 zero-table books in our corpus and on none of the books that extract tables. **Partial loss is caught too**: a book that recovers some tables but fewer than `BOOK_PARTIAL_TABLE_RATIO` (0.20) per caption is warned about as well — measured over 171 converted books the median tables:captions ratio is 0.99 and 42 books sit below 0.20, including large references the zero-rule never flagged. (`T2N_BOOK_TABLE_CHECK=0` to disable.)
- **Book-level table-reliability banner** — some books are just hostile to table extraction: when a large fraction of a book's tables trip a structural QC flag, the individual `⚠️` markers don't convey that the *whole book*'s tables are unreliable. The QC gate sees structure, not value-on-wrong-row misbinding, so a high flag rate is a proxy for "don't trust any table here without the PDF". The trigger is **content loss**, not any QC flag: measured across a 6-book pilot, any-flag rates cluster at 39-64% for every dense clinical book, so they separate nothing, while content-retention (text on the page that reached no cell) runs 40/27/17/12/2/0%. If ≥`BOOK_CONTENT_LOSS_RATE` (25%) of a book's tables (given ≥10 of them) lost content, a `> [!caution]` banner is hung at the top of the markdown telling the downstream LLM to verify every table against the source PDF, and `reliability_flagged` / `content_loss_rate` / `flag_rate` land in the per-book stats. Detection only.

Scanned and font-broken books fall through an **OCR ladder** — Surya → PaddleOCR-VL → local vision model. Typing pages out online is a separate way that you choose, with its price next to the time your computer needs. The automatic routing of `--batch-dir` is **per book**: a PDF that trips one of the two cheap checks goes to OCR as a whole, and the tool never mixes engines inside a book on its own. When only some pages are bad, `page_check.py replace` or `retype` changes those and leaves every other page byte for byte as it was. Computers without a graphics card can use RapidOCR (about 5 seconds a page). A **reference OCR adapter ships** (`converter/surya_adapter.py`, targeting Surya 0.22.x) behind a documented interface, so a different engine can take that rung without touching the converter — see [`docs/surya-adapter.md`](docs/surya-adapter.md), which also carries the server memory caps you want set *before* your first run. See [`docs/ocr-ladder.md`](docs/ocr-ladder.md) for the ladder itself, including a **hardware-tier model-selection table** (no-GPU / Apple Silicon / NVIDIA 8GB / 16GB+) so you pick an engine and ollama model that actually fit your VRAM instead of OOMing mid-book.

### 2 · Chunk — into semantically searchable units

A table of contents is too coarse (one topic spans many chapters); manual tags don't scale and can't be granular enough. The answer is **semantic embedding**. But chunking is a design decision, not a fixed window: split too small and you lose context, too large and you dilute meaning. We chunk **by heading structure** and carry each chunk's parent-section context, so every retrieved unit is a self-contained concept with its provenance attached.

### 3 · Retrieve — find the right book among dozens

Cross-book search runs on the same engine as its sibling project [**ask-your-library**](https://github.com/drpwchen/ask-your-library) — local LanceDB + `qwen3-embedding:0.6b` embeddings (its default for textbook corpora). The search itself sends nothing; the passages Claude reads from the results are sent to Anthropic. On top of plain similarity we add **source weighting**: boost your most-trusted references (exam-designated texts, official society textbooks) and down-weight by edition age, so on any topic the AI reaches for the source *you* trust first.

### 4 · Write — a note-writing algorithm, not a prompt

Note quality comes from the workflow, not the model:

- **Blind draft first** — the AI researches the topic fully from the textbook corpus *before* looking at any existing note, so an old note's structure and content can't bias the new draft. Merge comes last.
- **Template-driven extraction** — each topic type has a fixed template. This is load-bearing: it tells the AI exactly what to hunt for in the source, and it means every note has the same predictable shape so *you* read faster. Sections like a leading Summary and a Management-algorithm block exist specifically to aid comprehension, not just to hold data. The exact templates used daily are included under [`templates/`](templates/), in both the original 繁體中文 and an English translation.
- **Cite or it didn't happen** — every claim carries book + chapter; anything the AI adds from its own knowledge is explicitly flagged as inferred.
- **Non-destructive merge** — replacing an existing note is gated on your vault being under version control; otherwise it writes a draft beside the original. It will not silently overwrite your hand-written notes.

See [`workflows/note-writing.md`](workflows/note-writing.md).

### 5 · Extract figures — the hard one

Every book lays figures out differently, so there's no single crop rule. We use a **general geometric-matching method** (a caption owns the nearest assignable raster) behind a **deterministic QC gate**: two checks — whitespace-fill and text-bleed — both pure computation, so the same crop always gets the same verdict. No model participates in QC: a check that asks a model gave the same crop a pass on one run and a fail on the next (issue #16), so model-backed checks were removed from the chain outright, and the extraction path needs no local vision model at all. The gate hard-fails rather than guessing, so a wrong page yields a refusal, not a wrong figure. Whether a QC-passed crop is *worth embedding* is a separate judgment, made by a frontier-tier model that reads every crop before any embed (see the workflow's classification step).

A crop that passes the gate then meets a second, separate question: *is this a figure at all?* A **deterministic junk pre-gate** (`figures/pregate.py`) kills chapter-title banners and blank crops on page metadata alone — no model, no per-book tuning — and tells the caller to skip that figure rather than retry it. Its calibration requirement is zero false kills on good figures, because a killed figure has no second chance; measured 0 on both of its evaluation sets.

When a specific book extracts wrong, you fix *that book's* logic once, and every later extraction from it is correct. This stage has been through many iterations and is still **experimental** — it doesn't yet handle every book, and improvement PRs are very welcome. See [`figures/CALIBRATION.md`](figures/CALIBRATION.md).

### Bonus · Pluggable evidence enrichment

The note workflow has optional hook points to enrich a draft from external sources — a clinical-evidence API, a regulations/coverage database, a literature search. They live outside this repo to bound its scope; the workflow doc marks exactly where they slot in so you can wire in your own domain's sources.

The clinical-evidence hook I use daily is published separately as [**openevidence-tools**](https://github.com/drpwchen/openevidence-tools) — an OpenEvidence ask tool paired with a verifier that checks the returned citations. It takes [htlin222/openevidence-mcp](https://github.com/htlin222/openevidence-mcp) as its reference and inspiration; it is not a fork. **Always run the verify step** — cited sources can be wrong.

## Designed to be deployed by an AI

You're probably here to have *your* AI set this up — that's the intended path:

> Point Claude Code (or any capable coding agent) at this repo and say:
> **"Read AGENTS.md and set this up for me."**

[`AGENTS.md`](AGENTS.md) is written for the agent: dependency install, configuration, converting a first book, installing the two Claude Code skills, running the note workflow, plus token guardrails so a naive agent doesn't burn a million tokens reading a whole book into context.

## Install as a Claude Code plugin

The two skills also ship as a Claude Code plugin, and this repo is its own marketplace. In Claude Code:

```
/plugin marketplace add drpwchen/textbook-to-note
/plugin install textbook-to-note@drpwchen
```

The skills load as `/textbook-to-note:textbook-to-md` and `/textbook-to-note:figure-remap` and point at the plugin's own copy of the scripts, so there is no `{REPO}` placeholder to replace. The plugin installs no Python packages: the skills run `python`, which needs the converter's dependencies (`pip install -r requirements.txt` from a clone). Semantic search is not part of the plugin — it is the optional ask-your-library step of the [quickstart](examples/quickstart.md#5--optional-semantic-search-with-ask-your-library-23-min).

Use the GitHub form above. A local-path marketplace (`/plugin marketplace add <folder>`) copies the whole folder into Claude Code's plugin cache — including `.venv/`, `output/` and `corpus/` if you have run the converter there (312 MB in one test) — so to try the plugin from disk, point it at a clean `git clone`, not your working copy.

## Repo layout

```
converter/    PDF/EPUB → markdown (convert.py), looking at pages and repairing them (page_check.py),
              patient data and computer checks (patient_check.py, pc_check.py)
figures/      figure extraction + deterministic QC gate + junk pre-gate (figure_remap.py entrypoint)
citations/    chapter-reference lint — proves every "Author Ch.N" points at a real chapter
skills/       drop-in Claude Code skill definitions (textbook-to-md, figure-remap)
workflows/    the note-writing algorithm (adapt to your own note system)
docs/         architecture, OCR ladder + hardware tiers, OCR adapter contract
examples/     quickstart, a sample chapter to convert (OpenStax, CC BY 4.0), a sample output note
shared/       env-driven configuration (config.py)
```

## Requirements

- Python 3.10+ in a virtual environment: `python3 -m venv .venv` (Windows: `py -m venv .venv`), activate it, then `pip install -r requirements.txt` (or `pip install -e .` for the `t2n-convert` / `t2n-post-convert` commands). Homebrew's Python and current Debian/Ubuntu refuse a system-wide `pip install` (PEP 668); the step-by-step version is in [`examples/quickstart.md`](examples/quickstart.md)
- **CPU-only is a first-class path** for born-digital PDFs (the common case) — no GPU needed
- Optional, for scanned books (OCR ladder) and semantic search: an NVIDIA GPU or Apple Silicon + [Surya OCR](https://github.com/VikParuchuri/surya), [ollama](https://ollama.com) with a small vision model and `qwen3-embedding:0.6b` for embeddings — all run locally and send nothing themselves. The images and text that Claude opens afterwards, to check a book or to answer from it, are sent to Anthropic. Figure extraction and its QC gate need none of this (pure computation since 0.7.1). See the hardware-tier table in [`docs/ocr-ladder.md`](docs/ocr-ladder.md).
- Intel Macs install with the same commands; see [Intel Mac](examples/quickstart.md#intel-mac) (not yet tried on a real one). On Windows, if Smart App Control blocks Python (the one `uv` downloads is unsigned), install it from [python.org](https://www.python.org/downloads/windows/): [details](examples/quickstart.md#windows-an-application-control-policy-has-blocked-this-file)
- CI runs the test suite on Windows, macOS and Linux with Python 3.10 and 3.12, and the quickstart from a fresh checkout on all three plus an Intel Mac runner; one Windows job runs it with a cp1252 console (no UTF-8 mode). Windows-specific gotchas are handled in code (cp950 subprocess decoding, atomic-ish path ops)

## Updating

The converter tells you itself: at the end of a run it prints one line when a newer release is
on GitHub — `textbook-to-note 有新版 X（你現在是 Y），對 AI 說『幫我更新轉檔工具』 · New version X (you have Y): ask your AI agent to update textbook-to-note`. The check is
plain Python in the tool (`shared/update_check.py`): at most once a day (the time is cached in
`~/.cache/textbook-to-note/`), one unauthenticated request to GitHub's public releases API with a
3-second timeout, nothing about you or your books sent, no GitHub account needed. When the API
is rate-limited (60 requests an hour per IP — a classroom behind one address runs out), it reads
the version from `pyproject.toml` on the `main` branch instead, once. Offline, it stays silent.
`T2N_UPDATE_CHECK=0` turns it off completely (output is then byte-identical to a build without
it).

To update, tell your AI agent "幫我更新轉檔工具" / "update the converter": [`AGENTS.md` § Updating](AGENTS.md#updating)
tells it to pull, reinstall the dependencies and summarise the `CHANGELOG.md` entries since your
version. By hand, with the venv active: `git pull --ff-only`, then `pip install -r requirements.txt`,
then read `CHANGELOG.md`. Downloaded the ZIP instead of cloning? There is nothing to pull:
your agent unpacks the new version into a fresh folder and moves your `books/`, `output/`,
`corpus/`, `cache/` and `.env` over (same section of `AGENTS.md`) — or switches you to a
`git clone` so later updates are one command. What a version number promises: [`docs/versioning.md`](docs/versioning.md).

## Cost

The converter is free and runs locally; it spends no LLM tokens. What costs money is the work of the AI: comparing a book with its pages, writing notes (stage 4) and answering questions. That runs inside whatever AI coding agent you already use (for example a Claude Code subscription) and is metered by that agent, not by this repo. For 600 pages, at the API list prices of December 2026: every page compared by Claude Haiku about US$1, 3 in 10 pages typed out by Claude Sonnet about US$5, every page about US$18; pages with much text cost more. The share of a subscription's weekly limit is an estimate, Anthropic publishes none; the table is in [`docs/ocr-ladder.md`](docs/ocr-ladder.md#what-it-costs). OCR and semantic search use local models, so they cost electricity and disk, not API fees.

## Limitations

- Figure extraction (stage 5) is still experimental and does not handle every book; it refuses rather than guesses when its QC gate fails.
- Comparing every page finds most errors, not all: in a test on real pages, 38 of 42 wrong pages and 75 of 81 lost or turned signs and directions. About one sound page in four is called wrong and redone for nothing. Labels inside figures and flowcharts are not read by any route.
- The check for patient data is for slides, handouts, own scans and files from a hospital, not for published books. It looks for chart and ID numbers, birth dates, name fields and phone numbers in the text. It misses handwriting, faces and stories, and is no clearance.
- Automatic OCR routing is per book, not per page; single pages are repaired afterwards.
- The QC gate sees table structure, not a value placed on the wrong row. High-risk tables are flagged for review (opt-in), not fixed automatically; verify dosages and thresholds against the PDF.
- Converted text quality depends on the PDF. Scanned or font-broken books need OCR: with a graphics card or Apple Silicon for tables and difficult scans, on the processor (RapidOCR) for plain text.
- It ships no textbook content and no indexer; semantic search needs ask-your-library.
- PyMuPDF, a required dependency, is AGPL-3.0 (see the license note below).

## Bring your own books

This tool ships **no textbook content** apart from one openly licensed sample chapter for the [quickstart](examples/quickstart.md) ([attribution](examples/sample/ATTRIBUTION.md)). It operates on PDFs you already own — purchased ebooks, institutional-access downloads, open-licensed texts ([OpenStax](https://openstax.org)), or scans of your own paper books where your local law permits. Respect your books' licenses.

## Related

- [**ask-your-library**](https://github.com/drpwchen/ask-your-library) (formerly *vault-search*) — the local semantic-search engine stage 3 builds on.
- [**openevidence-tools**](https://github.com/drpwchen/openevidence-tools) — the OpenEvidence ask + verify pair that plugs into the Bonus stage.
- [**note-supplement**](https://github.com/drpwchen/note-supplement) — the other direction: merges new source material into notes you *already* wrote, with conflict detection and tier-gated writes.

## License

MIT © Po-Wei Chen ([drpwchen](https://github.com/drpwchen))

### A note on dependency licenses

This project's own code is MIT. Two dependencies carry stronger terms you should be aware of if
you redistribute or offer this as a network service:

- **PyMuPDF** (`fitz`), a required dependency, is **AGPL-3.0** (or a commercial license from
  Artifex). It is the core PDF reader and is not optional. If you build a closed-source product
  or a hosted service on top of this tool, evaluate that obligation for yourself.
- **Docling**, the optional table engine (`T2N_DOCLING=1`), is MIT end-to-end (`docling`,
  `docling-core`, `docling-ibm-models`, `docling-parse`). It is **not** installed by default and
  is not in `requirements.txt`; it runs in its own virtual environment and is reached by
  subprocess, so it is a pluggable tool rather than a linked dependency.

This is disclosure, not legal advice — licenses change, so verify against the versions you
actually install.

---

## 🌱 Start here if you're new to AI agents ／ AI agent 新手起點

This tool is one piece of my personal AI workflow. If you want to learn how to use AI agents like Claude Code from zero (no programming background needed), I wrote a beginner series (in Traditional Chinese):

這個工具是我個人 AI 工作流的一部分。想從零開始學怎麼用 Claude Code 這類 AI agent（不需要程式背景），可以從我的入門系列開始：

1. [從零開始：安裝、看懂 GitHub、跑起你的第一個工具](https://drpwchen.com/posts/getting-started/)
2. [怎麼跟 AI agent 講話：心法、元技能與規則檔](https://drpwchen.com/posts/talking-to-agents/)
3. [自動化流程不是設計出來的，是長出來的](https://drpwchen.com/posts/growing-your-workflow/)

Full map of my tools and posts ／ 所有工具與文章的全貌 → [drpwchen.com/map](https://drpwchen.com/map/)

## Support 支持

覺得這個工具有幫助嗎？歡迎[請我喝飲料](https://drpwchen.com/support/) 🧋
If this tool helped you, you can [buy me a drink](https://drpwchen.com/en/support/).
