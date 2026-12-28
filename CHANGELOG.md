# Changelog

All notable changes to this project are documented here. The through-line since the initial
release has been **table fidelity** — a textbook's tables are where its densest, most citable
data lives, and also where PDF extraction fails most silently. Each entry below is a distinct
failure mode found by measuring real books, with a deliberate fix and a kill-switch.

The format is based on [Keep a Changelog](https://keepachangelog.com/). Up to 0.9.x this
project used loose semantic versioning; from 1.0.0 it follows Semantic Versioning strictly —
what is covered, and why a change to default output is a minor version, is in
[`docs/versioning.md`](docs/versioning.md).

## [1.2.0] — 2026-12-28 — Every page looked at, signs that vanished from the text, and the page a chapter opens on

**Existing corpora change** for two groups of books, neither visible when you read the text. Books whose
publisher uses symbol fonts: convert them again (with `--batch-dir`, add `--force`), re-run `--resplit --force`,
rebuild the search index; if you cannot tell whether a book is one of them, do this for it too. Books split
by heading patterns: re-run `--resplit --force`, rebuild the index. Without `--force`, `--resplit` skips every
book that is already in the library.

### Added
- **The page look: every page is compared with its image, and only wrong pages are done again.** Until now an agent looked at a
  sample of about 20 pages. `page_check.py look` first prints the cost and sends nothing before you agreed, then writes folders of
  about 5 pages for a cheap model; `retype` does the same with the wrong pages for a careful model, and `settle` stores what somebody decided who compared a
  page. On real pages Claude Haiku 5.5 called 38 of 42 wrong pages wrong and pointed at 75 of 81 lost or turned signs and directions, for
  about US$1 per 600 pages at list prices; Claude Sonnet 5.6 typed out 53 pages with 391 of 393 test items right. It is a strong filter, not a
  guarantee, and labels inside figures are not read. How it was measured, and what it costs: `docs/ocr-ladder.md`.
- **How many pages go together depends on the pages**: about 5 ordinary ones, 2 to 4 with two columns of small type, up to 7 with little text. A page whose print
  would be too small on one image, such as a spread or a large sheet, goes alone, with enlarged parts next to it. The printed cost counts the text of your book.
- **A check for patient data for slides, handouts, own scans and files from a hospital** (`converter/patient_check.py`): chart and ID numbers, birth dates, name fields, phone numbers. It runs on your
  computer and prints page numbers and the kind of thing found, never the text. A published book is not searched and nobody is asked about it: when the user says that it is one
  (`look --kind book`), or when a file of 100 pages or more that is neither slides nor a scan has an ISBN and an imprint in front. For anything else the skill runs the check
  first, and `look` runs it again before it hands out any page. Pages can be held back (`look --hold`). It always misses some and is no clearance.
- **What can this computer do?** `converter/pc_check.py` says whether the graphics card or the processor can do the text recognition and how long a book
  takes; `--try` measures it on 3 pages of your book.
- **New text for a page is tested**: `replace` and `retype` name pages that came back much shorter than before, and text on pages without print.
- **Opt-in checks for OCR engines that invent text**: `T2N_OCR_PAGE_GUARD=1` withholds text for a page without ink and
  cuts passages the engine repeats over and over; `T2N_OCR_FIGURE_NOTES=1` marks pages whose figures hold labels that
  were not read. A blank page with show-through had come back from PaddleOCR-VL 1.8 as 3,444 invented characters and
  counted as a good page. See `docs/surya-adapter.md`.
- **An interrupted OCR run continues where it stopped** with `T2N_OCR_RESUME=1`, and `T2N_OCR_BATCH_PAGES` sets how many
  pages one engine start reads (default 20).

### Changed
- **The order for one book**: patient data (not for a published book), convert, "is it urgent?", this computer or online with time and cost side by side, the page look, wrong pages again.
  Typing pages out online is now a choice with a price, no longer the last resort. The skill, `AGENTS.md`, `docs/ocr-ladder.md` and both READMEs say so,
  including what leaves your computer: with your yes, the image and text of every page.
- Page images of `page_check.py` are as large as a Claude model takes them in (long edge up to 2,576 px, about 2,200 for a book page, instead of 1,100), and the stated use is about 7,000 tokens a page
  instead of 2,000. A lost "not" was found on 21 of 24 pages instead of 16.

### Fixed
- **`<`, `>`, `≤`, `≥`, `±`, `−`, `×` and `=` no longer disappear from born-digital books.** Some publisher
  fonts name their glyphs privately and carry no Unicode table; the sign arrived as a control character and
  was cleaned away, so "PaCO2 < 25 mmHg" was filed as "PaCO2 25 mmHg" and "−2" as "2". The same fonts turned
  `=` into `¼`, `+` into `þ` and the prime of 5′ into the digit 0, and put `(cid:2)` into tables. The
  converter now completes the table in memory before it reads a page (`converter/symbol_fonts.py`); the PDF
  is not written. Default on, `T2N_SYMBOL_FONTS=0` restores the old output. On the author's library of about
  360 books and guidelines, 86 had such signs, about 38,900 of them on 5,339 pages.
- **The opening page of a chapter is cited correctly in books without a usable outline.** A split by heading
  pattern left the `<!-- page N -->` marker in the previous file, so the text up to the next marker was
  counted as page N+1, and a chapter shorter than a page had no page at all. Every file now starts with the
  marker of its page. `--resplit` adds it to old split files that it carries over (not to leftover files of more than 10,000 characters without any marker).
- **Two OCR conversions at the same time no longer share one GPU lease.** Both used the same lease name, so the second
  ran beside the first, and whichever finished first ended the other's lease.
- **A scan placed on an enormous page can be read by OCR.** A page of about 100 inches became an image of 670 million
  pixels, which no adapter could open, and the whole book failed. Pages above 179 million pixels are now rendered with
  5,000 pixels on the long edge; all others as before.

### Known limitations
- Only glyph names whose drawn shape was checked are translated. For any other private name the conversion
  prints one line with the name, and the text stays as before.
- Symbol fonts with two-byte codes and no Unicode table (met in a handful of books, mostly in figure labels) are not repaired.
- The Docling rung (`T2N_DOCLING=1`) reads the PDF itself and still misses these signs.

## [1.1.0] — 2026-12-25 — One sentence puts a book into the library, a path for people who have never programmed, and figures that are the right figure

**Existing corpora change** only for books with three-column pages (see "Fixed"): re-convert them,
re-run `--resplit`, rebuild the search index. Books already in a library are not checked again by themselves.
Figures already extracted into notes are not touched; those taken from pages with a single picture are worth
a look, see the first fix.

### Added
- **"把這本書轉成你能讀的，收進書庫"** ("make this book readable for you and put it into the library") does the
  whole job in Claude Code: convert, compare about 20 pages with their images, redo bad pages, file the book
  and report. The goal, what counts as a good page and the tools are in `skills/textbook-to-md/SKILL.md`. It
  asks only which way to take for a scan, before it installs an OCR engine, and before it looks at more than
  60 pages of a book. Where a rule forbids it to read page images, the book goes in unchecked and the report
  says so first.
- **`converter/page_check.py`** (`t2n-page-check`): `pages` writes page images next to their text, `record` and
  `status` keep what was looked at, `replace` changes single pages and leaves all others byte for byte as they
  were, `give-up` empties pages that cannot be read, so that a search does not find garbage. It
  judges nothing and stops no book. The 20 pages are one random page from each twelfth of the book and the 8
  least like the rest of it. Fifteen books with broken or missing text layers were made from the sample; twelve
  of them used to be filed as `OK`.
  When another program has one of its files or folders open, it tries again for about 3 seconds. A folder that
  stays in use is left alone; a file that `pages` has to replace is named in one line, with exit code 2.
- **README: from nothing to your first note**, in Chinese and English, for people who have never
  used a terminal: what is downloaded, how long it takes, what leaves your computer, Windows and
  Mac commands that need no activation (PowerShell blocks `Activate.ps1` by default), texts to
  paste into Claude Code, and what to do when stuck. The path uses the one sentence above; the
  commands are kept as a fallback.
- **Both READMEs start with "which of these are you?"**: a paid Claude plan and a computer; a phone, a free
  account or a computer that allows no installation; another AI subscription; at home in a terminal. For those
  who cannot install the tool there is a route through Gemini Notebook with a text to paste, and what it does
  not give: printed page numbers and a check of the PDF's text.
- **What to do when `claude` is not found** after its installation, step by step in both READMEs. The Windows
  lines were run on Windows with an empty user profile; the Mac lines come from the official documentation.
- **OCR without a graphics card**: `converter/rapidocr_adapter.py`, opt-in through the existing adapter
  contract. 4–6 seconds a page on a 12-thread desktop, against about 100 for Surya on the processor. It reads lines of
  text, no tables. See `docs/surya-adapter.md`.
- **`--glossary-pairs`** for `convert.py`, the command-line form of `T2N_RUNIN_PAIRS=1`: keeps each
  glossary term next to its definition when the PDF stores all terms first. Off by default.
- A book of 200 pages or more announces its page count and roughly how long it will take, and a
  batch ends by saying where the converted files are.
- **A PaddleOCR-VL 1.8 OCR adapter** (`converter/paddleocr_vl_adapter.py`), opt-in through the
  existing adapter contract: point `SURYA_ADAPTER` / `SURYA_VENV_PY` at it. Default behaviour,
  routing and `--force-surya` are unchanged. On a 20-page Traditional-Chinese scan set it left
  0.09% of characters unread (Surya 0.17: 1.74%) with no repeated-garbage pages. With its VLM
  served by vLLM (`PADDLEOCR_VL_SERVER_URL`, WSL2/Linux) the same 28 pages ran at 20 pages/min
  (steady state ~26) instead of 1.3, with the same accuracy scores. See `docs/surya-adapter.md`.

### Changed
- `--batch-dir`, a single-file conversion, `--resplit` and `post_convert.py` end with one line naming the books
  whose text nobody has compared with the pages. The line does not change the exit code.
- The message for a scan names three ways out instead of one.
- **What leaves your computer:** every page image and all text that Claude opens while it checks a book is
  sent to Anthropic. That is about 20 pages to start with and more when it finds bad ones; for a scan or a book
  whose text has to be recognised again it can be the whole book. In three trial runs with a 33-page chapter it was
  23 page images for the normal PDF (plus bits of text from other pages), all 33 for the one with a broken text
  layer, and 24 for the scan plus the text of all 33 pages. The question before going over 60 pages counts page
  images, not text. The scripts themselves still send nothing from a book, and running them by hand works as
  before. Both READMEs say so, and the skill has the agent report what it sent, text included.
  Sentences that said otherwise are corrected in both READMEs, the skill, `docs/architecture.md` and
  `docs/ocr-ladder.md`: local OCR and local search send nothing themselves, but what Claude opens afterwards is
  sent.
- The "Cost" section of both READMEs no longer says that writing notes is the only step that costs money: the
  check of a book and answering questions use the plan too.

### Fixed
- **`figure_remap.py extract` returned a paragraph, or a slice of the figure, as `pass` / `exact`.**
  A born-digital page with one picture and fewer than ten text blocks was taken for a scan, and the
  figure guessed from ink density. Such a page now uses the picture its caption owns. On 120 figures
  sampled from three whole open textbooks, 40 crops had been body text and 15 incomplete; now one
  is still body text, none are incomplete, and 4 are refused. On the bundled sample 19 of 19 figures
  are right (11 before). An icon or QR code beyond a paragraph is no longer joined to the figure,
  nor is the running header above it. No existing quality threshold changed. When what would be left
  out is large (one picture at least half the size of the largest kept, or all of them together at
  least half of all kept: two panels with a description between them, even if one is stored in
  strips), the figure is refused instead of returning one half.
- **A figure drawn with vectors could come back as an unrelated photo** elsewhere on the page. When a
  paragraph lies between the caption and the nearest picture, that picture is no longer used. The
  search of the pages next to it can still answer with a picture from there, so look at the crop.
  A legend or credit of three or more long lines, set apart between a picture and its caption,
  counts as such a paragraph, and that figure is refused too (none in the three sampled textbooks).
- **One scanned, locked or damaged file ended a whole batch in a traceback** when it came first in a
  new output folder. The other books are now converted, and the exit code is 1.
- **Mistakes are explained in one line, in Chinese and English, with the next step**: a missing file
  or folder, a Word file, a password-protected, damaged or incompletely
  downloaded PDF (all used to be called scans), an
  empty folder. Word and PowerPoint files in a batch folder are named instead of silently skipped.
  A missing `--batch-dir` folder exits 2; it used to print `Batch-dir done` and exit 0.
- A download cut off part-way that still showed its page count converted with blank pages and `[OK]`;
  it is now named as damaged, and so is one cut so early that it
  ended the whole batch in a traceback. A file missing only its last bytes, every page still readable,
  converts as before. With OCR set up, a file that is sent to OCR is not checked for this (see
  Known limitations).
- Converting a single scanned PDF printed `[OK]` and wrote an empty file; it now warns.
- A book that failed (an EPUB without pandoc, for example) was recorded as completed and skipped for
  good; the next run now tries it again. That covers an OCR run that stopped part-way and a failure
  after the full text was already written. A book an earlier version recorded this way stays
  recorded: convert it with `--force`.
- `--batch-dir` exited 0 when a book failed part-way (that EPUB, or OCR that stopped); it now exits 1.
  A table warning alone still exits 0.
- With the glossary option on, a heading the PDF stores after the terms stayed below the entries, and
  the first page of entries was filed under the previous section.
- The commit guard for contributors printed an error on every command in Claude Code on computers
  without a `python` command. It finds `python3` too, stays silent without either, and is no longer
  part of the ZIP download.
- **Installing on an Intel Mac failed while compiling a dependency.** cryptography 49 and later
  (pulled in by `pdfplumber` through `pdfminer.six`) and `pymupdf` 2.0 and later publish no x86_64
  macOS wheel. On Intel Macs they are now held below those versions (`requirements.txt` and
  `pyproject.toml`), and `requirements.txt` asks pip to prefer a ready-made wheel over a newer
  source release. Other platforms are not affected. 48.0.x has advisories fixed only in 49 and 50 (certificate path verification, PKCS#7
  decryption); the pipeline uses cryptography only to open encrypted PDFs.
- The quickstart CI job now also runs on an Intel Mac (`macos-15-intel`) and fails if a
  dependency is built from source.
- Install notes for Intel Macs, and for Windows Smart App Control blocking the unsigned Python
  that `uv` downloads.
- **Three-column pages came out with their columns interleaved.** The column sort splits a page
  at its centre; on a three-column page the centre runs through the middle column, so every line
  of it was treated as a full-width heading and the text alternated left, middle, right. The
  off-centre gutter check of 0.9.0 looks for one gutter and does not see this layout. The
  converter now looks for three columns (also above or below a wide table) and, when the PDF's
  own text order jumps between them less than the sorted text does, keeps the PDF's order (for
  the whole page, or only for a three-column block next to two-column prose the PDF stores
  right column first). Two
  measured books: 529 of 1,368 pages and 78 of 309 pages change; characters are identical, only
  their order differs. Books already converted need re-converting to benefit.
  `T2N_COLUMN_GUTTER_CHECK=0` restores the old output. Still not handled: a reference-list tail
  with fewer than 5 lines per column, one text column beside a wide table, and column order in
  PDFs that store the right column first (each column now reads whole, in that stored order).
- **`reading_order_check.py` missed most interleaved three-column pages** (it reported 47 and 9
  pages in those two books) because it only measured two-column gutters. It now measures three
  columns as well, so `--batch-dir` triage may mark more already-converted books `REVIEW`.

### Removed
- Descriptions of checks the program never had: per-page scores for garble, density and font risk that
  send single pages to OCR (both READMEs, `docs/ocr-ladder.md`), and the "Quality verification" list of the
  skill.

### Known limitations
Look at a figure crop before using it.
- **Body text returned as a figure:** on a page without a picture, a sentence that begins with
  "Figure 10.3" can be taken for the caption and the text above it returned as `pass`
  (OpenStax Pharmacology p. 305, 1 of the 120 sampled figures).
- **Part of a figure:** panels separated from the rest by three or more long lines are still left
  out, and the rest returned as `pass`, when each is smaller than half of the largest one kept and
  together they are smaller than half of all kept.
- **Correct figure refused:** a legend or credit of three or more long lines between a picture and
  its caption; or a large unrelated picture beyond a paragraph that falls to the same caption. A
  figure stored in strips is also refused when a small icon beyond a paragraph is at least half the
  size of one strip.
- **Vector figures** are not detected. An unrelated picture can still be returned for one when no
  paragraph lies between it and the caption, or from a neighbouring page.
- **The check of a book is a sample.** In 49 real books with one damaged page each, the 8 odd pages caught
  number codes in all 49 and an emptied page in 36, but a page with its neighbour's text in 4 and light
  misreadings in 3.
- RapidOCR was measured on 12 clean rendered pages, not on real scans.
- **Installation has not been walked through by a person on a new computer.** CI runs the README's install and
  convert commands on GitHub's Windows, Apple-silicon Mac and Intel Mac machines. On Windows the commands,
  including the installation of Claude Code, also ran in an empty user profile on a computer that already had
  Python. Not tried: the Python installer, logging in to Claude Code, a personal Mac of either kind. For Windows
  on ARM only the package index was checked.
- **Cut-off PDF with OCR set up:** a scan, a file with a broken text layer, or any file under
  `--force-surya` goes to OCR without the missing-page check, so lost pages can come out blank while
  the run reports success. Download such a file again if pages are missing.
- **Chapter split after OCR:** if it fails, only a `[warn]` is printed and the book counts as done;
  convert it with `--force`.
- Books with the same file name in different sub-folders share one output folder.
- A rare complete PDF whose page points to an empty (`null`) content object, and that also needs
  repair, is called damaged.

## [1.0.1] — 2026-12-09 — A missing package is named in one line, not a traceback

### Fixed
- **Running a command without its packages installed printed a Python traceback.** Skip
  `pip install -r requirements.txt` (or run outside the tool's venv) and every CLI ended in
  `ModuleNotFoundError: No module named 'pymupdf'` — readable to an engineer, not to a student,
  and an agent had to guess the fix. The 22 documented CLIs now check the four core packages
  right after the Python-version guard (`importlib.util.find_spec`: nothing is imported, nothing
  is installed) and, if any is missing, print one ASCII line and exit 2:
  `textbook-to-note: missing package(s): pymupdf, … - run: pip install -r requirements.txt (inside the tool's venv; AGENTS.md Step 2)`.
  `scan_fix_negatives.py --verify-dark` does the same for its optional `requests`. Nothing is
  installed automatically: without an active venv that would go into the system Python
  (refused under PEP 668 on Homebrew and Debian), and the optional engines are multi-GB.
  The optional engines already named themselves (pandoc, Docling, Surya, lancedb) and are
  unchanged. With the packages installed the output is unchanged. Spec:
  `openspec/changes/archive/missing-deps-message/`.

## [1.0.0] — 2026-12-09 — The converter tells you when a new version is out; installs and runs on macOS, Linux and Windows from a fresh clone

### Added
- **A run ends with one line when a newer release is on GitHub.** People install with
  `git clone` and never look at GitHub again, so fixes did not reach them. `convert.py` and
  `post_convert.py` now print, as the last line of their output,
  `textbook-to-note 有新版 X（你現在是 Y），對 AI 說『幫我更新轉檔工具』 · New version X (you have Y): ask your AI agent to update textbook-to-note`
  when GitHub's latest release is newer than the installed `pyproject.toml` version — one line,
  Chinese and English. The check is code (`shared/update_check.py`), not an instruction to an
  agent: at most one unauthenticated request a day to the public releases API (cached in
  `~/.cache/textbook-to-note/`), 3 s timeout, a fixed User-Agent and nothing else sent. The API
  allows 60 such requests an hour per IP, which a classroom behind one address exhausts: on
  HTTP 403 / 429 the check reads `version = "…"` from `pyproject.toml` on `main`
  (raw.githubusercontent.com) instead, once, same timeout and User-Agent. Offline or any other
  error → silent. On by default (a user who does not know a release exists cannot opt in to
  hearing about it); `T2N_UPDATE_CHECK=0` turns it off and the output is then byte-identical to
  0.9.0. `AGENTS.md` § Updating tells an agent how to update — `git pull` for a clone; for a ZIP
  download (no git, nothing to pull) a fresh folder with the user's `books/` `output/` `corpus/`
  `cache/` `.env` moved over, or a switch to a clone — then reinstall dependencies and
  summarise this changelog since the installed version. Specs:
  `openspec/changes/archive/update-check/`, `openspec/changes/archive/release-1-hardening/`.
- **Every command line refuses Python 3.9 in one line.** The `python3` that Apple's
  command-line tools install is 3.9; `pip install -r requirements.txt` succeeded on it and the
  first `convert.py` run died with `TypeError: unsupported operand type(s) for |`. Every CLI the
  docs mention now stops first with `textbook-to-note needs Python 3.10 or newer (this is 3.9.x)`
  and exit code 2.
- **`docs/versioning.md`:** what a 1.x version number promises — CLI flags of `convert.py`,
  `post_convert.py`, `split_manifest.py`, `figure_remap.py`; the `T2N_*` switches and their
  defaults; the `<!-- page N -->` / `<!-- REF: … -->` / `Source:` markers; `t2n-corpus/1` and
  `_manifest.json` schema 1; the `extract` JSON — and what it does not (figure-stage QC
  internals, the OCR ladder and table engines, log wording, `INDEXER_SCRIPT`).

### Fixed
- **`Figure 1.4 and Figure 1.5` no longer gets a marker inside a word.** The figure-reference
  pattern took a trailing panel letter (`Figure 2.3a and b`) even when it was the first letter
  of the next word, giving `Figure 1.4 and F <!-- REF: Figure 1.4 and F → see PDF page 5 -->igure 1.5`
  (in the quickstart sample itself; a search for `Figure 1.5` missed the line — the sample now
  reports `40f` instead of `39f`, `Figure 1.5` being a reference of its own). The same
  happened after `,` (`Figure 1.4, w <!-- … -->hich`) and `to`. A panel letter is now taken only
  when no letter follows it. **Existing corpora change on the next re-conversion** (not on
  `--resplit`, which does not re-annotate): on the author's corpus 3,621 lines in 962 files of
  167 of 291 books carry the broken pattern (2,015 of them outside `full_text.md`); by
  connector `,` 2,830, `and` 819, `to` 69. A few of those are genuine panel letters printed
  without a space (`Fig. 104.7,Aand B`), which now lose the letter from the reference instead.
  A search index built from the corpus has to be rebuilt for re-converted books.
- **No crash on a console that cannot print `✓`, `→` or `❌`.** On Windows without the UTF-8
  option, with output redirected (how an AI agent's shell runs the tools), stdout is cp950 or
  cp1252: `post_convert.py --resplit-only` crashed on its second run on `✓ nothing to resplit`,
  the OCR path on `→`, the books.json path on `✓ ✗`, `figure_embed_lint.py` on `❌ ✅`. Every
  CLI now prints `?` for a character its console cannot encode. On a UTF-8 console nothing
  changes.
- **`--batch-dir` finds `Book.PDF` on macOS and Linux.** Discovery used `rglob("*.pdf")`, which
  is case-sensitive on POSIX, so an upper-case suffix was silently skipped. Suffixes now match
  in any case (`.pdf`, `.epub`), and macOS `._*` AppleDouble files on external drives are
  skipped. On Windows, and for lower-case files anywhere, the list and its order are unchanged.
- **Junctions recognised on Python 3.10 / 3.11.** `Path.is_junction` only exists from 3.12, so
  on Windows with 3.10 / 3.11 `post_convert.py` and `--resplit --force` took a figure junction
  for a plain folder. They now read the reparse tag of `os.lstat` there.
- **`figure_remap.py extract` prints only JSON on stdout.** PyMuPDF's `find_tables()` prints
  `Consider using the pymupdf_layout package…` to stdout, in front of the JSON contract;
  everything printed during extraction now goes to stderr.

### Changed
- **PyMuPDF is imported as `pymupdf`, and pinned to `>=1.25,<3`.** The `fitz` name is
  deprecated (1.28 prints a warning about it, on stdout). The floor is the oldest release the
  test suite passes on (1.24.x fails one run-in-glossary check; 1.24.3 is the first with the
  `pymupdf` name at all); the ceiling keeps a future 3.x from arriving unannounced.
- **Install instructions use a virtual environment created with `python3` (Windows: `py`).**
  `examples/quickstart.md` (both languages), `AGENTS.md` Step 2 and the READMEs: the old first
  command `python -m venv .venv` fails on macOS, which has `python3` but no `python`, a system-wide
  `pip install` is refused by Homebrew's Python and current Debian/Ubuntu (PEP 668), and the
  quickstart's `\`-continued commands failed when pasted into PowerShell. Step 1 now starts
  with `python3 --version`, has separate macOS/Linux and Windows PowerShell blocks, and every
  later command is one line that works in bash, zsh and PowerShell.
- **CI runs on Windows, macOS and Linux with Python 3.10 and 3.12.** Added: the four test files
  that were not in CI (`test_clear_stale_chapters`, `test_source_pdf_readonly`,
  `test_split_same_page`, `test_docling_tables` — the last needs no Docling install),
  `T2N_TEST_PDF` set to the bundled sample so `figures/test_contract.py`'s real-PDF cases run,
  a `quickstart` job running steps 1–3 of `examples/quickstart.md` from a fresh checkout on all
  three systems (the step 2–3 commands are extracted from the page, so page and job cannot
  drift), and a `windows-cp1252` job that runs the same steps plus `post_convert.py --verify`
  without UTF-8 mode. The README's "Tested on Windows 11 and macOS" is replaced by what CI runs;
  there had been no macOS run.
- **README feature lists** (both languages) describe the 0.9.0 additions: chapter files start at
  their heading line, off-centre gutters are measured, batches end with a reading-order triage.
  `README.zh-TW.md` gets the 更新 section the English README had.

## [0.9.0] — 2026-12-09 — Chapter files start at their heading line; off-centre two-column pages no longer interleave; batches end with a reading-order triage

### Added
- **A batch ends with a triage, and the triage checks reading order.** Every existing check —
  OCR verdicts, table QC, the split validator, `chapter_check.py`, the index audit — looks at
  characters, tables, pages or chapters. A page whose two columns come out interleaved line by
  line passes all of them; the BMJ defect below was found by a person reading the output.
  `converter/reading_order_check.py` measures it from the PDF's own geometry: on each two-column
  text-layer page (measured gutter) it finds the column lines in that page's `full_text.md`
  section and counts how often consecutive ones switch sides; above 0.30 the page is
  interleaved. `triage_report.py` runs it for every entry that names its PDF, and one
  interleaved page makes the book `REVIEW` with the pages listed (`--no-reading-order` skips
  it). `triage_report.py` also had nothing feeding it: `--batch-dir` now appends one entry per
  converted book to `OUTPUT_DIR/batch_manifest.json` and writes the triage of that run's books
  to `OUTPUT_DIR/batch_triage.json` (`T2N_BATCH_TRIAGE=0` skips the triage). Report only:
  converted markdown and exit codes are unchanged.

  Measured: the BMJ paper converted without the gutter check has 16 of 17 measured pages
  interleaved, with it 0. On the author's corpus (225 books with a measurable page, 51,967
  pages) 24 books have at least one interleaved page — mostly books converted before the
  current column sort whose stored text still alternates columns, which a re-conversion fixes;
  75 pages (tables, boxed layouts) still read interleaved with today's converter. Spec:
  `openspec/changes/archive/batch-triage-reading-order/`.

### Changed
- **`--resplit` / `split_by_bookmarks` cuts a chapter at its heading line.** A bookmark used to
  resolve to the `<!-- page N -->` line of its page, so when the previous chapter ended
  mid-page, that page's first lines (the previous chapter's last sentence) were written into the
  *next* file. A search index that chunks file by file could not rejoin them: one sentence became
  two fragments, each citing one page. Now the new file starts at the heading line (its title
  is found by exact normalised equality on the bookmark's page; a `Chapter 5` / `PART II` label
  right above it goes with it), and the text above stays in the previous file. The new file
  begins with a copy of the page marker, so the one page the two files share is not a
  `page_overlap` (the validator allows exactly that case; a real overlap still fails). File
  names, `chNN` numbers and the set of files written are unchanged — same-page bookmarks still
  collapse, and a cut never creates a file. A title not found on its page, a title under 4
  characters, out-of-order bookmarks, or a page whose only leading text is a page number keep
  the page-top split. `T2N_SPLIT_AT_HEADING=0` restores the old output byte for byte.
  **Existing corpora change on the next `--resplit`:** on the author's 285-book corpus 142 books
  (7,119 of 18,827 chapter files) get text moved between adjacent files, a median of 21 lines
  per cut; the chapter files of the other 143 books are byte-identical to the old splitter's
  (for 135 of them re-checked against a `T2N_SPLIT_AT_HEADING=0` run, manifest included). Of the
  153 mid-sentence file boundaries a heuristic scan found in 28 books, 109 now keep the sentence whole in the previous file; the 44 left are
  false positives of the scan, books split by pattern rather than outline, or titles that never
  appear as a line of their page. A search index built from the corpus has to be rebuilt for the
  changed files. Spec: `openspec/changes/archive/split-at-heading/`.

### Fixed
- **Two-column journal pages with an off-centre gutter no longer come out one line left, one
  line right.** The text-layer column sort split every page at its centre. On BMJ-style pages
  (a left margin strip pushes the gutter to 0.59 of the width), every line of the left column
  straddled the centre, was filed as a full-width separator, and the output alternated between
  the columns line by line. Meng 2026 (BMJ 395:e101057) had 1,005 of 1,348 adjacent body-line
  pairs on pages 2–20 switching columns.

  After the centre split accepts a page, the converter now measures the real gutter from the
  column-width lines. If the centre split misfiles lines that have a column line beside them
  across that gutter, the page is declined and gets plain `get_text()` text — exactly its
  `T2N_COLUMN_SORT=0` output. It is not re-sorted at the measured gutter: on row-laid
  tables, that swaps one scramble for another.

  Measured effect:
  - **Two BMJ research papers:** 17 of 20 and 10 of 13 pages change, and their body text now
    reads in order.
  - **Known gap:** a page whose body text beside a table runs fewer than 5 column lines per side
    finds no gutter and keeps the old interleave. One such page in the second paper: 4 lines a
    side under a table.
  - **Unchanged:** a symmetric Frontiers paper is byte-identical, as are BMC, PLOS and MDPI
    papers.
  - **Guideline corpus:** 20 of 5,283 pages change (BMJ-family first pages, row-laid
    recommendation tables, sidebar pages). Every changed page equals its
    `T2N_COLUMN_SORT=0` text. With the check off, all 5,283 pages are identical to 0.8.3.
  - **Author's textbook library:** 792 books, up to 25 sampled pages each. 118 of 16,418
    sampled pages change, mostly multi-column reference lists, row-laid tables and figure
    pages, which the centre split had scrambled. About 20 of the 118 (12 books) were read
    in full, plus the 3 pages where a column-switch metric did not improve; none got worse.
    The other ~95 were checked by the metric only.

  `T2N_COLUMN_GUTTER_CHECK=0` restores the old output. Spec:
  `openspec/changes/archive/column-sort-offcentre-gutter/`.

## [0.8.3] — 2026-11-14 — Failing books held alone with a fix request; `--force` keeps figure links; gap chapters

### Added
- **A book that fails split validation is held alone, with a fix request.** `post_convert.py`
  used to count a resplit as done when it exited 0 and wrote a manifest; the validator's
  verdict in `_resplit_report.json` was never read, so a wrongly split book was indexed like
  any other. Now a book recorded as `valid: false` moves to `<corpus>/_held/<book>/`
  (ask-your-library skips `_`-folders, so it is out of search while every other book is handed
  off as usual) with a `_fix_request.md`: what failed, which `_split_config.json` keys address
  each check, the exact re-split / validate commands, the done criterion and the rules — a brief
  an AI agent can carry out. It is listed under `[FAIL]` (exit 1), re-split automatically once its
  markdown or the split config changes, and returns as soon as it validates. Measured on the
  author's corpus: 1 book failed (a two-page-spread scan OCR'd with both pages interleaved line
  by line). Loop and check→key table: `docs/corpus-maintenance.md`. Specs:
  `openspec/changes/archive/split-acceptance-gate/`, `…/held-book-fix-request/`.
- **`converter/chapter_check.py`: chapter numbers vs each file's own pages.** A split can pass
  every check and still number all chapters wrong (off by a constant). Every book resplit in a
  `post_convert.py` run gets counts of files whose opening confirms / contradicts their
  `chapter_number`, and a `[WARN]` when contradicted > confirmed. Report only — it never fails
  the run (in-text cross-references make a few files contradict in many correct books; on the
  author's corpus no book trips the warning). Also a CLI over a whole corpus.

### Changed
- **`--resplit --force` keeps a book's `figures*` / `images` folders.** `post_convert.py` links
  each corpus book's figure folder to the converted book (a junction on Windows); a forced
  resplit deleted the old book folder and the link with it, so every image in that book was
  unreachable until the links were recreated by hand (a real `figures` folder was simply
  lost). Folders resplit never writes (`figures*`, `images`, `_epub_src`, `*.bak`, …) now move
  into the rebuilt folder — links as links, targets never opened — and the run report lists
  them as `kept_dirs`. Everything resplit writes is unchanged. Checked on a real book with 476
  linked figures. Spec: `openspec/changes/archive/resplit-force-keeps-figures/`.
- **A bare-numbered chapter one level off is split as a chapter when it fills a numbering
  gap.** 0.8.0 moved `Chapter N` entries to the chapter level; `3 Paralysis and Weakness` was
  left alone because section numbers look the same. Now, between chapter-level entries `a` and
  `b`, entries at one other level numbered exactly `a+1 … b−1` (in order, on pages between
  theirs) are chapters too. Adams & Victor's Neurology (chapters 3–26 one Section deeper)
  splits with no config at all: every one of its 1,616 pages gets the same chapter number as
  the 24 hand-written overrides gave. Full corpus resplit before/after: several hundred books, 19,128
  files, 0 changed (books with `chapter_number_overrides` are still never promoted).
  Spec: `openspec/changes/archive/resplit-gap-chapters/`.

### Docs
- README (EN and zh-TW): support line after the quickstart pointer, new Cost and Limitations sections.
- Replaced exact corpus sizes in README and CHANGELOG with "several hundred books".
- README（英文與繁中）：quickstart 後加支持連結、新增「費用」與「限制」段落；README 與 CHANGELOG 中的精確語料庫書數改為概略說法。
- Added `CITATION.cff`.
- `docs/corpus-maintenance.md`: "When a resplit book fails validation" (the fix loop, check → config keys); README: every book of the author's corpus now passes the validator.

## [0.8.2] — 2026-11-14 — Few-chapter PDFs split without config; lost chapter numbers fail; opt-in glossary pairing

### Added
- **`T2N_RUNIN_PAIRS=1`** (default off; unset = byte-identical) keeps glossary terms next to
  their definitions on born-digital pages. A run-in glossary (bold term, definition on the same
  baseline, hanging indent) whose PDF stores every term before every definition, as the
  sample's Key Terms pages do, came out as one line of glued-together terms followed by the
  definitions; it is neither two columns nor a table, so the column sort rightly left it alone.
  With the flag, each entry becomes one paragraph, `**term** definition`, on pages with at
  least three such pairs whose definition is not the next line in the stream. Measured on 25
  born-digital PDFs (15,515 pages: the sample + 24 of the author's books, 17 of them with
  glossary / key-terms matter): 4 pages change, all corrections (sample p28–30, 70 entries;
  one figure of `Week N:` heads in a cardiac-rehab manual), 0 regressions, and with the flag
  unset every page is identical to 0.8.1. Opt-in because the real-book evidence is one page.
  Spec: `openspec/changes/archive/runin-glossary-pairs/`. Tests: `converter/test_runin_pairs.py`.

### Changed
- **A PDF whose outline has only one or two `Chapter N` entries** (an excerpt, a short
  monograph) now gets its chapter level without a split config. Before, the level was detected
  from at least three numbered titles only, so the `Chapter 1` entry mapped to no file and the
  validator failed `chapter_unmapped`. Bare numbers (`5 Stroke`) still need three; books that
  already had a level keep it.
- **The validator fails `chapter_numbers_missing`** when no file of a book carries a chapter
  number although the split chose a chapter level, or the book's split config set
  `chapter_regex` / `chapter_level` (`--resplit` notes the latter in the manifest as
  `chapter_numbers_expected`, only when it happens). Before, a regex that read `8a`/`8b` as 8, 8
  dropped every number of the book and the validator passed it. Books with no numbered titles
  (guidelines, handbooks) pass as before.
- **A book with no `full_text.md`** (chapter files only, split with `method: reconstruct`) is
  resplit from the PDF its chapter files' `Source:` line names. `post_convert.py` used to look
  for that line in `full_text.md` only, so such a book's PDF was not found without searching the
  whole PDF library, and its old split was carried silently. On the author's corpus: 28 of 94
  such books, every one now identical to the reviewed production corpus; 16 failed the
  validator before.
- **`T2N_REQUIRE_SOURCE_PDF=1` also covers books with no `full_text.md`**: one with no findable
  PDF is a `[FAIL]` with the fix (a `pdf` entry in `<corpus>/_split_config.json`, or `--pdf-map`)
  instead of being carried. Unset, nothing changes.
- **`_`-folders other than `_Guidelines` are not books**: `--resplit`, `post_convert.py` and
  `--validate` skip them (`_figure_remap`, `__pycache__`, …), as ask-your-library's indexer
  does. On the author's corpus this drops exactly `_figure_remap` (and `__pycache__` from
  validation); no book is affected.
- **The quickstart sample's `_split_config.json`** only renames `Glossary` → `Key Terms`; the
  chapter level it used to set is found automatically. The quickstart's commands and output are
  unchanged.

The two chapter-number changes, measured on the author's corpus before vs after: no output file and no validator
verdict changed (the level choice re-run on all 185 recorded outlines: no change); the validator
over the production corpus stays all-but-one.

Spec: `openspec/changes/archive/chapter-numbers-few-or-lost/`,
`openspec/changes/archive/no-full-text-sources/`. Tests: `converter/test_chapter_numbers.py`,
`converter/test_maintainer_config.py`.

## [0.8.1] — 2026-11-13 — The corpus is the hand-off; one converter for public and private use

Semantic search (Profile C) was documented as `INDEXER_SCRIPT` pointing at vault-search with an
`--incremental` / `--book` CLI. vault-search's current indexer has neither flag, so
`post_convert.py --index` died with an argparse error, and nothing said the corpus had to be
re-split first. Now the boundary is a folder: this repo writes a corpus, vault-search indexes it
with one command. Profiles A and B are unaffected and need no RAG at all.

This release also folds in the fixes the author's private copy of the converter had and this
repo lacked, so the two no longer need to be kept in sync by hand. On four real PDFs
(two born-digital textbooks, a clinical guideline, a 30-page scanned excerpt through Surya)
the private copy and this release produce byte-identical markdown, and byte-identical corpora
after `post_convert.py --resplit-only`.

vault-search is now ask-your-library ([drpwchen/ask-your-library](https://github.com/drpwchen/ask-your-library));
the docs use the new name. Env vars (`VAULT_SEARCH_DIR`, `VAULT_SEARCH_PY`) and printed messages are unchanged.

### Added
- **`--resplit` writes `<out>/corpus.json`** = `{"format": "t2n-corpus/1", "kind": "textbook"}`,
  the marker of the corpus format specified in vault-search's
  [`docs/corpus-format.md`](https://github.com/drpwchen/ask-your-library/blob/main/docs/corpus-format.md).
  Written only when absent; an existing `corpus.json` is never overwritten (a different one gets
  a one-line warning on stderr, exit code unchanged), and the source corpus's own `corpus.json`
  is not copied. Every other output file is byte-identical to 0.8.0.
- **`post_convert.py --index` keeps a corpus in step and hands it over.** It re-splits only the
  books that are new to `CORPUS_DIR` (default `./corpus`; `--corpus DIR` overrides) or whose
  markdown is newer than their manifest, finding each book's PDF next to its `Source:` path or
  in `T2N_PDF_ROOTS` (default `BOOKS_DIR`); links the books' figure folders into the corpus
  (junction / symlink, never a copy); then, with `VAULT_SEARCH_DIR` pointing at a vault-search
  checkout, runs `<VAULT_SEARCH_DIR>/server/corpus.py add <CORPUS_DIR>` (with `VAULT_SEARCH_PY`
  if set). `--resplit-only` stops before the hand-off, `--backfill` is the hand-off alone. Any
  failed step is listed after `[FAIL]` and exits 1 (a failed `corpus.py add` passes its own
  code through).
- **`T2N_OCR_GUTTER=1`** (default off; unset = byte-identical) splits OCR'd two-column pages at
  a measured gutter instead of the page center, for boxed layouts whose gutter sits well off
  center. Opt-in because the evidence is two pages, not a corpus.
- **`T2N_CONFIG_DIR`** (default `BOOKS_DIR`, so unset changes nothing): the folder holding
  `books.json`, `already_converted.json`, `rename_skip.json` and `rename_fixes.json`, for a
  library that keeps its settings outside the folder of source PDFs (a synced drive, say).
- **`books.json` aliases and `~`**: a list value (`"lien": ["lien_basic", "lien_clinical"]`)
  makes `--batch lien` convert every book it names; an exact alias wins over the substring
  match. `src` / `out` may start with `~`.
- **`T2N_REQUIRE_SOURCE_PDF=1`** (default off): `post_convert.py` refuses to resplit a book whose
  source PDF it cannot find without searching — a `full_text.md` with no `Source:` line, or one
  whose `Source:` PDF is gone and not under `T2N_PDF_ROOTS` by name. The book is listed under
  `[FAIL]` with the missing path and the fix, its corpus copy is left as it was, exit 1. Unset,
  such a book is resplit by carrying its existing split, as before.
- **`pyproject.toml`**: `pip install -e .` installs the core dependencies and the
  `t2n-convert`, `t2n-post-convert` and `t2n-split-validate` commands. `requirements.txt` keeps
  working.
- **Claude Code plugin and marketplace in this repo** (`.claude-plugin/plugin.json`,
  `.claude-plugin/marketplace.json`, marketplace name `drpwchen`): `/plugin marketplace add
  drpwchen/textbook-to-note`, then `/plugin install textbook-to-note@drpwchen`, installs the
  two skills as `/textbook-to-note:textbook-to-md` and `/textbook-to-note:figure-remap`. When
  loaded as a plugin, the skills' `{REPO}` is the plugin's own folder
  (`${CLAUDE_PLUGIN_ROOT}`), so no placeholder needs replacing; copying the skills by hand
  works as before. The plugin installs no Python packages and no MCP server: Python
  dependencies are still `pip install -r requirements.txt`, and semantic search stays the
  optional ask-your-library step.
- **5-minute quickstart** (`examples/quickstart.md`, English and 繁體中文, linked from the top of
  both READMEs): convert the sample → `--resplit` → ask Claude Code from the corpus with page
  citations → optionally `corpus.py add` and ask through `textbook_search`. Every step was run
  end to end once on Windows 11; the page lists the measured times (convert 1.1 s, resplit
  0.4 s for 33 pages).
- **Sample book for a first run**: `examples/sample/` holds Chapter 1 of OpenStax *Anatomy and
  Physiology* (1st ed., CC BY 4.0; 33 pages, 2.2 MB; attribution in
  `examples/sample/ATTRIBUTION.md`) and a `_split_config.json` entry for it — a one-chapter
  excerpt is too short for `--resplit` to detect the chapter level on its own.

### Changed
- **A book that needs OCR while Surya is not set up now fails the `--batch-dir` run** instead of
  being skipped: a `[FAIL]` line names the missing `SURYA_VENV_PY` / `SURYA_ADAPTER`, the book
  is *not* marked completed, and the run exits 1. Before, it was marked completed, so once
  Surya was installed every later run skipped the book silently. Which PDFs go to OCR is
  unchanged; the other books in the run convert as before.
- **One Docling worker per batch run** (`T2N_DOCLING=1`): `--batch-dir` and `--batch` share one
  warm worker and one GPU lease across all books instead of paying the 4–12 s model load per
  book. A worker that gives up after repeated restart failures is replaced for the next book,
  as a per-book worker would have been, and none is started under `T2N_TABLE_MERGE=1` (which
  does not use Docling). Output is unchanged.
- **A Surya-OCR'd book's `full_text.md` now starts with its `Source:` line**, the same line the
  text-layer path writes. Before, an OCR'd book had no record of its PDF, so `--resplit` and
  `post_convert.py` could only find it by searching the PDF roots for a matching folder name.
  Provenance only: which PDFs go to OCR, and the OCR text itself, are unchanged. Visible
  effects: the line also heads the book's first chapter file (as on the text-layer path), and a
  resplit now splits an OCR'd book from its PDF instead of carrying its old split.
- **PDF roots are walked only when a lookup needs them.** A resplit used to list every PDF
  under each root before splitting; now a book whose `Source:` PDFs all exist resolves them by
  path and lists nothing. Output is unchanged; on a large synced library it saves a full
  recursive listing per run.
- **Batch log line** also reports Docling tables, review-queue flags, sideways pages and the
  reliability flag per book.
- **`verify` and `INDEX.md` list each guideline** under `_Guidelines/` as its own entry, and
  no longer list `_Guidelines` (or other `_`-tooling folders) as a book.
- **`--resplit` no longer copies batch bookkeeping** (`batch_progress.json`,
  `conversion_summary.json`, `already_converted.json`) found inside a book folder — a guideline
  run with `OUTPUT_DIR=<output>/_Guidelines` leaves one there.
- **`--index` with nothing configured** prints `[skip]` and the exact `corpus.py add` command
  to run, exit 0. `VAULT_SEARCH_DIR` set to something that is not a vault-search checkout says
  so instead of silently skipping.
- **Docs (quickstart / plugin)**: the quickstart's activate step covers Git Bash, PowerShell and
  macOS/Linux; step 5 installs ask-your-library in its own venv, calls that venv's Python by
  absolute path for `corpus.py add` and `claude mcp add`, needs no `VAULT_PATH`
  (ask-your-library ≥ 3.3.0), and gives `corpus.py add` as 6–144 s (first run loads the model).
  The READMEs name ask-your-library's corpus embedding model, `qwen3-embedding:0.6b` (was
  `bge-m3`, its vault-notes model). `plugin.json` and `marketplace.json` share one description
  (skills only; install requirements from a clone), and the README recommends the GitHub
  marketplace form: a local-path one copies the whole folder, `.venv/` included, into the cache.
- **Docs**: AGENTS.md Step 5, `docs/setup-details.md`, `docs/architecture.md`, both READMEs and
  the `textbook-to-md` skill describe Profile C as `convert.py` → `convert.py --resplit` →
  `corpus.py add <corpus>`, and how to convert guidelines into `<corpus>/_Guidelines/<Name>/`
  (a `--batch-dir` run with `OUTPUT_DIR=<output>/_Guidelines`; no new flag).

### Deprecated
- **`INDEXER_SCRIPT`** still runs exactly as before (`--incremental`; `--audit` reads that
  indexer's `lance_db` / `textbook_chunks`), with a warning on stderr pointing at
  `corpus.py add`. It wins over `VAULT_SEARCH_DIR` while set, so existing setups do not change.

### Fixed
- **`figure-remap` skill metadata was dropped.** Its `description` was a plain YAML scalar
  containing `: `, so the frontmatter failed to parse — `claude plugin validate`: "At runtime
  this skill loads with empty metadata (all frontmatter fields silently dropped)". It is now a
  folded block; the text is unchanged.

Specs: `openspec/changes/archive/corpus-handoff/`, `openspec/changes/archive/private-upport/`,
`openspec/changes/archive/maintainer-config/`.
Tests: `converter/test_corpus_handoff.py`, `converter/test_private_upport.py`,
`converter/test_maintainer_config.py`, `converter/test_surya_ocr.py`.

## [0.8.0] — 2026-11-13 — `--resplit`: re-split a corpus with a per-book manifest and validator

First public release since 0.7.3; it also carries 0.7.4–0.7.7 (sections below), which were
tagged locally but never published separately.

### Added
- **`convert.py --resplit <corpus> --out <dir> --pdf-root <dir>`** re-splits every book's
  `full_text.md` by its PDF outline into a new directory, without re-converting. The source
  corpus and the PDFs are never written (checked by size, mtime and sha256 before and after);
  an `--out` that overlaps the corpus or a `--pdf-root` is refused with exit 2. `--book` limits
  the run, `--pdf-map` overrides the PDF lookup, and a re-run resumes. Books without
  `full_text.md` keep their existing chapter files ("carried"); books shipped as one PDF per
  chapter are split per PDF. Figure folders are not copied. For a book with no config entry, a
  resplit writes the same chapter files a conversion would (same-page merge as in 0.7.5).
- **`_manifest.json` per book**: every file's PDF page range, the real chapter number parsed
  from the title (never the bookmark's position), `kind` (body / references / front / back),
  the PDF's own printed page labels when it has them (`page_confidence: printed`, else
  `pdf_only`), and every outline entry with its page.
- **Validator** — `python converter/split_manifest.py --validate <dir>` fails a book on an empty
  file, a page claimed by two files or skipped, chapter numbers out of order or with a gap,
  a chapter count different from the outline's, or a chapter whose first two pages do not
  contain its title.
- **Per-book split config** (`<out>/_split_config.json`): for books whose outline is wrong —
  which outline level is the chapter, a chapter-number regex, page offset, outline titles to
  drop or rename, locating chapters by their title in the text when every bookmark points at
  page 1, per-file number overrides, chapters that really are absent. Every entry needs a
  `reason`. A book is fixed by its entry, never by loosening a check.
- **`T2N_SPLIT_DEEP_HEADINGS=1`** (default off; unset output is byte-identical) writes outline
  entries below the split level into the chapter files as `##` / `###` headings, just above the
  matching line on that page; entries with no matching line are skipped, nothing is moved.
- **A `Chapter N` bookmark at a different outline level than the book's other chapters is
  split as a chapter.** Without this, such a chapter was swallowed by its neighbour or left
  unnumbered: one book had chapters 26–30 inside the file of chapter 25 (they sat one Section
  deeper in the outline); two books had chapter 1 at the top level, so its sections became
  unnumbered files marked as front matter. The entry and the entries below it move to the
  chapter level; `sections` in the manifest keep the PDF's own levels; the run report counts
  `promoted_chapters`. Only `Chapter N` / `Chap. N` titles, only when the book has a chapter
  level, only numbers no chapter already carries. Off switch per book:
  `"promote_chapters": false` in the split config. Books whose config numbers files by hand
  (`chapter_number_overrides`) are left as they were.
- **Validator check `chapter_unmapped`**: a book fails when its outline names `Chapter N` and
  no file carries N. Without it the validator checked only the numbers that were assigned,
  and five wrongly split books passed.

### Measured
On the author's corpus (several hundred books; numbers in the archived change folders): 0-byte chapter files
5,046 → 0; all but one book pass the validator (the remaining one has no outline and lost its
chapter titles to two-column OCR); 47 books needed a config entry. A hand check of 100 random
chapters found the chapter number right in 99; the miss was a book whose outline, merged from
per-chapter PDFs, numbered every chapter +7 without failing any check — fixed by its config
entry.
With `T2N_SPLIT_DEEP_HEADINGS=1` on the same corpus, 58,385 of 63,406 deeper outline entries
(92.1%) found their line and became headings; validator results were unchanged.
Cross-level chapters (measured 2026-11-13): resplit before vs after the fix changed 3 books, all
corrections; 281 identical. The `chapter_unmapped` check found 5 books that had passed while
wrong (3 fixed by the code, 2 by config entries); validator still all but one.

## [0.7.7] — 2026-11-09 — Note-writing rules for conflicts, flagged tables and citation checks

### Changed
- **`workflows/note-writing.md` now says what to do when sources disagree.** A table of which
  side may replace the other without a human (newer edition or newer guideline: low-stakes
  only, through a four-condition gate; a single primary study never overrides a guideline or
  textbook consensus), what counts as high stakes (doses, cut-offs, contraindications, red
  flags), how a replacement is written (old value struck through with its citation, never
  deleted), and a cap of about five high-stakes conflicts per run, beyond which the new value
  is deferred to an errata log instead of written inline.
- **Values from a flagged table are not citable until checked** against the PDF page the
  converter names; an uncheckable high-stakes value is not written at all. The flag sits once
  at the table's start, so a search hit from the middle of a table must be traced back to it.
- **Citation checks**: a DOI unknown to CrossRef is checked in PubMed and DataCite before it
  is called fabricated; a number quoted by a review is cited via the primary paper.
- **Retired guidelines** are marked in the note itself (`⚠️ superseded by …`), and guideline
  filtering uses the index's source-type field, not a folder name.
- Merging into an existing note: an uncited old point is searched for a source first; the
  self-check accepts exactly two uncited markers (agent-inferred, existing note without source)
  and gains two items (flagged-table values, conflict gate).
- Documentation only — no converter behaviour changes.

## [0.7.6] — 2026-11-09 — Re-conversion no longer leaves old chapter files behind

### Fixed
- **`--batch-dir` re-conversion kept chapter files the new split no longer produces.** New
  chapter files overwrote old ones by name only, so a chapter that disappeared from the split
  (for example every empty file 0.7.5 stops writing) stayed on disk and kept being indexed.
  After `full_text.md` has been rewritten successfully — fitz, Surya and EPUB paths, whether the
  re-conversion came from `--force` or from the source being newer than `full_text.md` — the
  book's previous split files are deleted before the new split writes. Only names the
  converter's own splitters produce (`^ch\d{2,}[a-z]?(_[A-Za-z0-9_]*)?\.md$`,
  `^pages_\d{4}-\d{4}\.md$`), only directly in `OUTPUT_BASE/<book>/` (no recursion, no
  symlinks; any other directory is refused with a warning). A failed conversion and a skipped
  book are left untouched. The run log prints the removed names, one line per book; files are
  deleted directly, since they are regenerable from `full_text.md`.
  Measured on the existing corpus: across 403 book folders no file starting with `ch`/`pages`
  falls outside the patterns and `full_text.md` is never matched; re-splitting 39 bookmarked
  books shows a re-conversion would have left 1,214 stale files, all without text (1,208 empty,
  6 page-marker-only). Kill switch `T2N_CLEAR_STALE_CHAPTERS=0` restores the 0.7.5 behaviour.
  New test: `converter/test_clear_stale_chapters.py` (27 checks).

## [0.7.5] — 2026-11-09 — No more empty chapter files from same-page bookmarks

### Fixed
- **Bookmark split wrote a 0-byte chapter file for every bookmark sharing a page with the
  next one** (typically a Part bookmark and its first chapter). Across the existing corpus
  that was 5,046 of 22,461 chapter files. Such bookmarks now collapse into one split point and
  only the file with content is written; a file with no text besides `<!-- page N -->` markers
  is not written either. Surviving files keep their exact name and bytes — sequence numbers are
  not renumbered, so `chNN` has gaps — which keeps `_chapter_index.chapters.json` and the
  `seq` chapter-index strategy valid. No text moves between files.
  Measured by re-splitting 37 real books (old vs new splitter on the same `full_text.md` and
  PDF bookmarks): 3,424 → 2,198 files, 1,220 empty + 7 marker-only files gone, 0 surviving
  files changed, 0 dropped files had text; the one remaining empty file comes from an
  out-of-order bookmark, which this release deliberately leaves alone.
  Kill switch `T2N_SPLIT_SAME_PAGE_MERGE=0` restores the 0.7.4 output byte for byte (37/37).
  Books already on disk change only when re-split. New test:
  `converter/test_split_same_page.py` (19 checks).

## [0.7.4] — 2026-11-09 — The converter no longer writes to your PDFs

### Fixed
- **`--batch-dir` wrote bookmarks into the user's source PDFs.** When a PDF had no bookmarks
  and chapter detection found chapters in its text (fitz path or Surya OCR path),
  `add_pdf_bookmarks()` saved those guessed chapters back into the original file with an
  incremental save — contradicting the documented promise that source PDFs are never
  modified, and leaving later runs unable to tell publisher bookmarks from guessed ones.
  The write-back is removed outright; no flag brings it back. Chapter files in the markdown
  output are unchanged (old vs new output compared on 3 real books: identical apart from the
  `Source:` path line). PDFs already modified by an earlier run are not repaired by this
  release. New test: `converter/test_source_pdf_readonly.py` (sha256 / size / mtime of a
  bookmark-less PDF on the fitz path, the OCR path and a read-only file; fails 5 of 9 checks
  against 0.7.3).

### Changed
- **`AGENTS.md` shortened (17.4 KB → 11.6 KB)** so the instruction file fits agents that cap
  the combined instruction chain at 32 KiB. The long passages — the profile-C indexer note,
  the `requirements.txt` coverage list, the environment-variable list, the full OCR
  procedure (Step 4.5), the indexer prerequisites (Step 5), skill placeholder substitution
  (Step 6), the note-workflow walkthrough (Step 7) and the format-hook note (Step 8) — moved
  verbatim to the new `docs/setup-details.md`; each step keeps a short summary plus a link.
  No behaviour changed.

## [0.7.3] — 2026-11-03 — The citation lint runs outside this repo again

### Fixed
- **`citations/textbook_chapter_index.py` can be copied out of this repo again.** 0.7.2 made it
  import `shared.config` for the default `output/` directory, so the byte-identical copy in
  [note-supplement](https://github.com/drpwchen/note-supplement) could not even be imported.
  When `shared/` is not there, the default `output/` fallback is simply skipped (an explicit
  `--textbook-dir` or `TEXTBOOK_DIR` still works); any other import error is still raised.
  Behaviour inside this repo is unchanged.

## [0.7.2] — 2026-08-26 — A silent wrong answer is worse than a refusal

### Added
- **`openspec/` — the tool's behaviour contract, written down.** Four domain specs
  (`conversion`, `table-extraction`, `figure-extraction`, `note-workflow`) state what this
  tool does as testable requirements: each scenario's THEN is something a program or a
  person can observe, every threshold carries its number, and every requirement states what
  must *not* happen. They were extracted from this repo's own `README.md`, `AGENTS.md`,
  `docs/`, `CHANGELOG.md`, and the constants in `converter/convert.py` and `figures/*.py`,
  and describe behaviour that shipped as of 0.7.1 — **no behaviour changed in this entry**.

  The reason to have them: the rules this project keeps re-deriving in prose — *never tune a
  QC threshold to make a failing case pass*, *a default-ON behaviour needs a corpus
  measurement*, *the gate refuses rather than guesses*, *misbinding is flagged, never
  auto-repaired* — are now in one place a reviewer can check a change against, instead of
  being scattered across changelog entries nobody re-reads.

- **`.claude/hooks/spec-sync-guard.py`** — a `PreToolUse` hook that blocks a `git commit`
  staging `converter/`, `figures/`, `citations/`, `shared/`, `skills/`, `workflows/`, or
  `templates/` while staging nothing under `openspec/` and no `CHANGELOG.md` entry.
  Test-only changesets are exempt; `[no-spec]` in the commit message bypasses it. Written in
  Python rather than the usual bash+`jq` so it runs unchanged on Windows, and it fails open
  on any unexpected condition — a guard that blocks commits for its own reasons is worse
  than no guard.

- **`.githooks/commit-msg` — the guard now runs for every committer, not just some sessions.**
  The `PreToolUse` hook above is only loaded when the Claude Code session's project root *is*
  this repo; a session rooted elsewhere never reads `.claude/settings.json`, so the guard
  never fires. That was measured on 2026-08-20 in a sibling repo running the same guard: a
  commit touching only implementation code went through with exit 0, and the guard's own
  test suite passed 21/21 the whole time. **The logic was correct; nothing was connected
  to it.**

  The git hook has no such condition — Claude, another agent, or a person typing by hand all
  go through it. It is `commit-msg` rather than `pre-commit` because the `[no-spec]` escape
  hatch lives in the commit message, which `pre-commit` cannot see; `commit-msg` also runs
  after the index is final, so `git commit -a` content is covered without guessing at flags.
  Merges, rebases, cherry-picks and reverts pass through untouched — those replay decisions
  someone already made. Both entry points call one `verdict()`; a second copy of the rule
  would drift from the first within days.

  **Install once per clone** (git hooks do not travel with a clone):

  ```
  git config core.hooksPath .githooks
  ```

  Without it, commits proceed as before — this is defence in depth, not the only defence.

- **`.claude/hooks/test_spec_guard_git.sh`** — 11 behaviour tests that run real `git commit`
  calls in a throwaway repo against the real guard and the real hook file. The existing
  synthetic-payload tests prove the *logic*; these prove the *wiring*, and the 2026-08-20
  incident is precisely the failure the first kind cannot see.

- **`.gitattributes`** — pins `.githooks/*` and `*.sh` to LF. With `core.autocrlf=true` a
  checkout rewrites the hook to CRLF and `#!/bin/sh` fails as `bad interpreter: /bin/sh^M`,
  which would take the guard down silently.

- **`CLAUDE.md`** — routes the repo's two AI audiences apart: an agent *deploying* this tool
  for a user reads `AGENTS.md`; an agent *changing this repo* reads `openspec/README.md`.

- **Change tiers — how much ceremony a change earns, decided before it starts**
  (`CLAUDE.md`). A three-tier rule: one follow-up prompt fixes a misread requirement → no spec, `[no-spec]`, tests still
  green; unambiguous scope → half a page of acceptance criteria; OCR routing, table gating, or
  release discipline → the full cycle plus an independent verifier pass. Running the full
  ceremony on every change was costing more than it caught, and the alternative to *some*
  ceremony was never *less* ceremony — it was the spec quietly becoming a changelog again.
  The tier test is "cheap to notice and cheap to undo", **not "small diff"**: a two-line change
  with fuzzy scope is exactly where an agent improvises. Outside contributors default to
  Tier 1. No behaviour changed.

### Fixed
- **The chapter index no longer scans whatever directory you happened to be in** (#17). Both
  `citations/textbook_chapter_index.py` and `citations/textbook_ref_lint.py` defaulted their
  corpus root to `Path(".")`. Run from the repo root, `--rebuild` indexed `converter/`, `docs/`,
  `figures/`… as if each were a book, wrote a 0-book index and printed `OK` — after which every
  citation into every book came back UNVERIFIABLE with nothing saying the wrong tree had been
  scanned. Run from a Windows home directory it died outright on the `Application Data` junction
  with `PermissionError`, writing nothing.

  The root is now `--textbook-dir`, else `TEXTBOOK_DIR`, else this repo's own `output/` when it
  exists, and the command **refuses** rather than falling back to the working directory. A
  rebuild that recognises no book at all exits 2 without writing (`--allow-empty` overrides), the
  summary line names the root it actually scanned, and an unreadable subdirectory is skipped and
  counted instead of aborting the run. `workflows/note-writing.md` documents the commands with
  the corpus named, since its bare form is what led into this.

- **A book this repo's own converter chapter-split is now recognised, and says why it cannot be
  verified** (#15). `convert.py` writes `ch01_Introduction.md`, `ch02_…` — and **that number is a
  split-point counter, not the book's printed chapter number** (`ch_num = idx + 1`, over
  `detect_chapters()` hits or level-1 *and* level-2 bookmarks). No index strategy matched the
  shape, so every book converted through `--batch-dir` recorded `strategy: "none"` and every
  citation into it returned "no machine-readable chapter structure (sliced by page or by
  section)" — inaccurate, and with no way forward.

  Such a book is now `strategy: "seq"`, carrying its sequence→title table, and a citation into it
  reports which *file* the cited number lands on and names `_chapter_index.chapters.json`, a new
  optional hand-written `{book: {chapter: title}}` file that pins the real chapter table and makes
  the book check normally. **The `chNN` number is still never read as a chapter number** — doing
  that would hand back a confidently wrong chapter table for any book whose bookmarks include
  sub-sections, which is precisely the failure `textbook_ref_lint.py`'s `FILE_INDEX` verdict
  exists to catch.

### Changed
- **The review queue's continuation trigger is geometric, not textual** (#14). It fired on a
  `(Continued)` caption in the page text, or on a table the merger stitched — and the merger is
  `T2N_TABLE_MERGE=1`, default OFF. A textbook that simply runs a table past a page break without
  printing a continuation caption — most of them — was therefore invisible to it, leaving the
  dosage trigger as the only cover. A purely categorical clinical table (ASA physical status,
  NYHA class, Mallampati) carries no dose token, so it was monitored by **nothing**: the reported
  case is Morgan & Mikhail 7e's ASA table across pages 477→478, coming out with every class label
  one row from its definition, in a grid clean enough that the structural QC gate had no
  complaint.

  With `T2N_REVIEW_QUEUE=1`, a table is now flagged as a continuation when the page geometry says
  so — previous page's table running to the bottom, this one resuming at the top, same column
  count, column x-edges within tolerance — using the merge path's own `TABLE_MERGE_*` constants
  and working with the merger off. Still flag-only: nothing is stitched, reordered or repaired,
  and the reason string names geometry so a reviewer can tell it from a caption-driven flag.
  `T2N_REVIEW_QUEUE` stays default OFF and output with it unset is byte-identical.

  `docs/table-review.md` also stops implying the two triggers are an intersection. They have
  always been independent in code (`review_reasons()` returns a reason for either); the pilot
  measured its 1-in-6 rate *on* the continuation×dose intersection, which is a sampling fact, not
  a trigger condition — and reading it as one is what left this class of table uncovered.

## [0.7.1] — 2026-08-19 — A check that asks a model cannot be the one that blocks

### Changed
- **The QC chain is now model-free: the OCR long-line check (`qc_text_contamination`) and the
  caption-match check (`qc_caption_match`) are no longer called at all**
  (`figures/figure_qc_gate.py`, issue #16). Two checks remain, both pure computation, both
  blocking: whitespace fill and fitz text bleed. `figure_remap.py extract` is documented as a
  deterministic contract: a `pass` is the figure the caption owns, a `fail` is a correct
  refusal. It wasn't one — the long-line check asked the local vision model to transcribe the
  crop and counted lines ≥ 30 chars, so the gate inherited the model's run-to-run variation,
  and a crop whose count sat near the threshold of 7 came back `pass` on one run and `fail` on
  the next with no input changed.

  **Measured** on 25 crops (the ones that actually reach this check, out of 48 figures across
  12 born-digital textbooks), each crop run 5×:

  | | drifting line count | verdict crossed the threshold |
  |---|---|---|
  | unchanged code | 16/24 | 7/24 |
  | greedy decoding pinned | 10/25 | 2/25 |

  Pinning the decode removed the *sampling* half and nothing else. What survived has a shape:
  every unstable crop reads `[first, x, x, x, x]` — only the FIRST call on a crop differs,
  because it is computed against whatever the previous image left in the server's cache;
  repeats hit that cache and agree. An extraction only ever makes that first call. End-to-end,
  48 specs run twice, `status` + output sha256 compared: 3/48 flipped before, 1/48 with
  decoding pinned, 0/48 with the calls removed.

  So there is no threshold to fix, and no "advisory log" worth keeping either: a per-crop
  number that changes between runs cannot gate *or* inform, and it cost ~2 s of GPU per
  successful extraction to record. Both model-backed checks were removed from the chain
  outright (the functions remain as opt-in diagnostics, marked legacy). With them gone, the
  strict extraction path — the default, and the only path the note-writing workflow uses —
  **makes no ollama call at all**; the only vision call left anywhere in the gate is the bbox
  suggestion inside the discouraged `--no-strict` fallback ladder, whose proposal must still
  pass the computed checks. Whether a QC-passed crop is *worth embedding* is judged where it
  already lives: the workflow's frontier-tier classification step, which reads every crop
  before any embed (added in 0.7.0).

  **Removing them costs nothing on the path that matters:** `qc_text_bleed` reads the PDF's
  own text layer and catches the same failure mode — a crop that swallowed a sentence — with
  better evidence, and the scanned backend never enters this chain at all
  (`figure_scanned.py` runs its own whitespace-only QC). `qc_degradation()` accordingly only
  tracks the two computed checks. One semantic side effect, stated for the record: the QC
  log's per-book fail rate (which drives the `purge_recommended` suggestion at >30%) no
  longer includes contamination fails, so books' fail rates will read lower than under ≤0.7.0
  — the two counts are not comparable across the boundary.

  **Verified** on a rebuilt set of 48 specs across 12 books (fig_id + page harvested from the
  converted corpus's REF markers), run twice with the model reachable and once with it
  unreachable: 0/48 differences in `status` or output sha256 between any pair of runs —
  23 passes and 25 deterministic refusals, identical every time. The verdict depends on
  nothing but the PDF, and turning the model off does not change a single crop.

### Added
- **The remaining legacy vision calls are pinned to greedy decoding** — `temperature 0`,
  `top_k 1`, fixed `seed` (`_vision_options()`; the seed is overridable with
  `T2N_OLLAMA_SEED`). They previously sent `temperature 0.1` with no seed. This matters only
  for the `--no-strict` ladder's bbox suggestion, which feeds a crop attempt; it keeps that
  proposal from drifting between runs.
- **Five contract tests**, all hermetic — the transport is stubbed, so CI needs no model and
  no GPU: `run_local_qc` never calls a vision helper (a helper that raises on call proves
  it), the reasons list carries exactly the two computed checks, a computed check still
  blocks, a skipped computed check still degrades the gate, and the legacy vision helpers
  send greedy decoding options when invoked directly.

### Fixed
- **Documentation that claimed a determinism the code did not have.** The README described
  "whitespace-fill, text-bleed, and OCR-long-line checks" as running "before any AI is allowed
  to judge the crop" — the third of those *was* the AI. Corrected in `README.md`,
  `README.zh-TW.md`, `docs/architecture.md`, `skills/figure-remap/SKILL.md`,
  `figures/CALIBRATION.md`, and the module and function docstrings, which now say plainly
  that the QC chain is two computed checks and no model. Also corrected: the READMEs listed
  ollama as a figure-QC requirement (it no longer is), and `skills/figure-remap/SKILL.md`
  described `visual_check.py` as "used inside the gate" (it never was — only the legacy
  whole-book batch tools call it; both scripts are now marked legacy, superseded by the
  workflow's per-crop frontier classification).

## [0.7.0] — 2026-08-19 — A crop that passes QC still has to be a figure

### Added
- **A deterministic junk pre-gate on extracted crops** (`figures/pregate.py`, ported from the
  private deployment of this pipeline). The QC gate answers *"is this crop the figure the caption
  names?"* — a correctness question, where a wrong answer puts a wrong figure in a note. It has no
  opinion on a second question: *"is this a figure at all?"* A full-width chapter-title banner at
  the top of a chapter's first page has caption-like text above figure-like geometry, crops
  cleanly, and passes every QC check, because nothing in QC is looking for "this is typography".

  Two rules, both on page metadata fitz already has at crop time — no model, no pixels beyond a
  standard deviation, no per-book tuning: `blank` (crop pixel std < 3.0) and `banner` (crop starts
  at the top of the page, ends in its upper third, spans ≥ 95% of page width, and contains fewer
  than 40 vector paths). A kill returns `status:fail` with `hard_fail:false` and a
  `reason:"pregate=…"` — a **skip**, not a miss: the caller drops that fig_id instead of retrying,
  because a retry only re-crops the same banner.

  **Measured**, thresholds fitted on a dev set of n=301 crops with frozen reference labels and then
  measured unchanged on a later held-out set of n=244: zero kills on crops labelled embed or
  callout on **both** sets (the hard requirement — a killed good figure has no downstream rescue);
  banner recall **42/45** on dev and **50/50** on held-out; killed banners carried ≤ 19 vector paths
  while good figures with the same top-of-page geometry carried ≥ 72, so the threshold of 40 sits in
  an empty band. Known cost, reported rather than hidden: a damaged figure lying under a full-width
  banner is killed too — 6 such crops per set go un-embedded, which is the price of the
  zero-false-kill requirement.

  A third rule keyed on table detection was **tried and rejected**: fitz `find_tables` fires on
  flowcharts and designed figures, and on the held-out set every threshold combination killed
  crops labelled embed/callout, three of them flowcharts. `figures/CALIBRATION.md` records why,
  so the next person does not re-derive it.

  **Scope and safety**: the pre-gate needs the winning crop's bbox, so it runs on the born-digital
  geometric path and abstains on the scanned `caption_anchor` backend and the `existing` fast path.
  It is fail-open — any exception inside it means no kill — so it can never become a new source of
  missing figures through its own bugs. Unlike the QC thresholds, its numbers are **not per-book
  knobs**: `pregate.py` and `CALIBRATION.md` both say not to refit them on the set you then quote,
  which is what turns a measurement into a claim.

- **The figure-classification step of the note workflow, with its frozen prompt**
  (`figures/classify_prompt.txt`, and a new section in `workflows/note-writing.md`). A QC `pass`
  says the crop is the raster the caption owns; it does not say the crop is worth embedding. The
  workflow previously went straight from `pass` to embed, so tables, truncated figures, and the
  banners the pre-gate cannot see reached notes. Now every crop is classified in one batch before
  the first embed — image and caption only, never the filename or figure number — into
  embed / callout / skip / retry, with one deterministic abstention rule on top: an `embed` whose
  `usable` is not `yes`, or whose `crop_quality` is `uncertain`, or whose `confidence` is `low`,
  becomes `retry`, the one case a human looks at the image.

  **Measured** on the same held-out set of 244 crops: **Claude Sonnet 5** with this prompt and rule
  let **1 junk crop of 100** through; **Claude Haiku 4.5** let **6 of 100** through on the same set,
  and every one of its misses was a high-confidence perceptual error with all four fields
  self-consistent — a table called `other`, a chapter banner called `imaging`. The abstention rule
  reads the model's own fields, so it cannot reach that class of error; the cheaper tier is not
  substitutable with more rules here, which is why the workflow says to run this step on a
  frontier-tier model. Both numbers are measurements of those models on that set, not properties of
  the pipeline, and the prompt is frozen for the same reason: reword it and the numbers no longer
  describe it.

- **13 contract regression checks for the pre-gate** in `figures/test_contract.py` — rule verdicts,
  fail-open behavior on missing pdf/page/bbox and on an unreadable PDF, and the kill-path contract
  shape (fail + `hard_fail:false` + skip-not-retry reason + crop removed). All are pure-unit, so
  they run in CI without a fixture PDF.

## [0.6.3] — 2026-08-16 — The GPU rungs can take a machine-wide lease

### Added
- **Optional GPU-lease integration for the Surya and Docling rungs** (ported from the private
  deployment of this pipeline, where it has been running since 2026-08-10). On a machine that runs
  several GPU jobs (OCR batches, embedding indexers, transcription), two of them loading models
  onto the same card at once ends in OOM or a silently throttled crawl. `_gpu_lease_ctx()` in
  `converter/convert.py` now brackets the GPU rungs with a FIFO lease when a broker is present:
  Surya per adapter subprocess batch (so queued short jobs can slip in mid-book), Docling for the
  worker's whole lifetime (its model sits in VRAM until `close()` — `convert_pdf`'s self-created
  worker and `scan_table_pass.py`'s batch worker both hold it create-to-close).

  **No setup required**: without a broker the context is a `contextlib.nullcontext` and behavior
  is byte-identical to 0.6.2 — the pipeline stays standalone. To integrate, point
  `T2N_GPU_LEASE_DIR` at a directory whose `gpu_lease.py` exposes
  `lease(name, min_free_mb=..., timeout=...)` as a context manager. The fitz/pdfplumber path is
  pure CPU and never takes the lease.

## [0.6.2] — 2026-08-16 — The caption counter learns the same dashes the fig-ref pass already knew

### Fixed
- **The whole-book table-loss warning never fired on books that number tables with an en dash**
  ([#13](https://github.com/drpwchen/textbook-to-note/issues/13)). Both book-level checks
  (zero-table and partial-loss) key on `total_captions`, and the caption counter's regex accepted
  only a literal `.` or ASCII `-` between the chapter and table number. Morgan & Mikhail's Clinical
  Anesthesiology 7e writes "TABLE 1–1" (en dash) throughout: the counter saw **0 captions**, the
  `>= 10 captions` guard on both branches never opened, and a book that lost essentially all of its
  tables (2 extracted against ~600 caption/ref mentions) shipped with **no `[!warning]` block at
  all** — precisely the silent outcome those checks exist to prevent.

  This is the whole-book twin of [#10](https://github.com/drpwchen/textbook-to-note/issues/10)
  (figure refs blind to en dashes in Katzung 16e). The fig-ref fix moved its dash set into
  `shared/config.py` as `SEP_CLASS`; the caption counter simply never adopted it. It does now —
  one regex separator changed, no thresholds touched, extraction itself unchanged. On the
  reporter's book the partial-loss branch fires as designed and the warning block appears at the
  top of the markdown.

  Note the warning is the fix's whole payload: the underlying loss (tables pdfplumber cannot see
  on those pages) is a known limitation the warning exists to surface, not something this release
  changes.

  Tests: caption counting across en dash / em dash / hyphen / period numbering plus a
  false-positive control, in `test_table_fixes.py` (the end-to-end counter wiring was already
  covered by case 6; a PDF fixture cannot carry the en dash itself because fitz's base-14 font
  maps it to "?").

## [0.6.1] — 2026-08-09 — The reversed-cell guard is judged per row, not per table

### Fixed
- **A sideways header strip on an otherwise upright page slipped past both guards.** 0.6.0's
  repair guard stands a page upright only when its glyphs are *overwhelmingly* non-upright, and its
  detect guard aggregated the reversed-vs-forward tally over the **whole table**. Neither covers the
  common mixed page: a landscape table imposed sideways above upright body text, or a page that
  already carries `/Rotate 90` so only part of its glyphs come back non-upright. The page is too
  mixed to stand upright — rotating it would lay the upright half on its side — and the table's
  upright body rows contribute enough forward tokens to outvote the reversed header, so the
  table-wide ratio never trips. The reversed row reaches the markdown with a full body of real data
  hanging under column labels that were read backwards and out of order.

  The detect guard is now evaluated **per row as well as over the table**: one row meeting the same
  unchanged thresholds (≥6 reversed-only tokens, beating forward matches ≥3:1) rejects the table.
  No threshold was loosened — only the granularity of the tally — and rejecting costs no content,
  since the page prose that fitz read correctly is emitted either way.

  Blast radius measured before the change, over all 47,350 tables in a several-hundred-book physical-medicine
  corpus using each table's own page prose as the oracle: **17 tables newly rejected, in 5 books**
  (Braddom 6e and 7e Table 43.1 "Inherited and Acquired Myopathies", two VA/DoD CPG recommendation
  categorization appendices, one PRM research handbook). Every one was inspected and every one was
  genuinely reversed — no good table is threatened by the rule. The failure predates 0.6.0: these
  are tables the old aggregate happily emitted.

  Tests: a mixed table (reversed header + three upright body rows) that the table-level rule scores
  as clean, plus negative controls for an upright header, a 5-token row (one below the floor) and a
  row that mixes reversed and forward text. Mutation-verified — dropping the per-row branch,
  lowering the floor to 5, and removing the per-row ratio test each break a distinct test.

## [0.6.0] — 2026-08-09 — Tables printed sideways stop coming out backwards

### Fixed
- **Sideways-printed pages emitted character-reversed tables** (#11, contributed by
  [@retyu3245-arch](https://github.com/retyu3245-arch)). A landscape table is often imposed
  *sideways* on a portrait page: the page is `/Rotate 0`, but every glyph carries a rotated text
  matrix. fitz reads such a page correctly, so the prose is fine — but pdfplumber orders words by
  `(top, x0)` assuming upright text, so it reads the page bottom-to-top and hands back every cell
  reversed with its columns scrambled: `periodontitis` → `sititnodoirep`.

  This is the failure mode this project exists to end. The log is green, the markdown looks like a
  populated table, and grep never errors — it just silently never matches. The data is present,
  wrong, and unfindable.

  Two independent guards, because they fail differently. **Repair:** a page whose glyphs are
  overwhelmingly non-upright is re-parsed through an in-memory one-page copy with `/Rotate` set so
  the text stands upright; the direction comes from the text matrix rather than being hardcoded,
  and both stand-in pages come from the same bytes so the fitz geometry matches the pdfplumber page
  it is paired with. **Detect:** a table whose tokens match the page's own text layer far better
  reversed than forward is rejected through the existing pseudo-table channel — no word list and no
  language assumption, so a table is rejected only on evidence from the source PDF itself. The
  repair leaves an HTML comment and is counted in `stats["sideways_pages"]`; a rewrite is never
  silent. Kill-switch `T2N_SIDEWAYS=0` disables both.

  Measured on a six-book dental corpus (~7,100 pages): 249 sideways pages repaired in one 12th
  edition alone, 1,784 reversed tokens → 0, usable tables 92 → 334. Measured again before merge on
  an unrelated physical-medicine corpus of several hundred books: **34 books, ~99 tables, 378 rows** were
  reversed — electrotherapy parameter tables, hip-OA injection trial tables, differential-diagnosis
  grids. Not a typesetting quirk of one publisher.

  Pages that are not sideways are byte-identical before and after, in both the plain and the
  cross-page-merge path.
- **The Docling rung could still emit reversed cells.** The repair above only reaches the
  pdfplumber path: when `T2N_DOCLING=1` and Docling returns tables for a page,
  `extract_tables_md()` is never called for it, so neither guard ran. The detect guard now rides on
  that rung too — its oracle (the page's fitz text) is already in hand there, so the cost is a
  string comparison. A rejected Docling table also lets the page fall through to pdfplumber, which
  re-parses it upright and can recover the table for real. The reject list is now extended rather
  than replaced at that hand-off, so a Docling-rung rejection is still reported when pdfplumber
  then handles the page.
- **The figure crop fast path looked under the source-PDF folder** (#12, contributed by
  [@drivysu](https://github.com/drivysu)). `figures/figure_qc_gate.py` imported `BOOKS_DIR` as
  `TEXTBOOK_MD_BASE` and then looked for the pre-extracted crop at `<root>/<book>/figures/`. But
  `BOOKS_DIR` is the *source PDF* folder everywhere else in the repo (`books.json`,
  `already_converted.json`, `--batch-dir`, `rename_skip.json`), and a PDF folder has no per-book
  markdown directories and no `figures/` — so no single value could satisfy both readings. Setting
  it for the converter broke the figure cache; setting it for the figure gate broke the converter.
  The crop root now resolves from `OUTPUT_DIR`, where `convert.py` writes.

  Quiet rather than loud: under `--source auto` the cache simply always missed and the entrypoint
  fell through to strict geometric re-extraction, so figures still came out *correct*, just
  re-extracted on every call. `--source existing` is the loud case — cache-only, so it hard-failed
  on a corpus where the crops did exist.

### Changed
- The figure crop root now resolves `T2N_FIGURE_MD_BASE` → `TEXTBOOK_DIR` → `OUTPUT_DIR`.
  `citations/` already used `TEXTBOOK_DIR` for this same "converted markdown corpus", so a corpus
  that has been pointed at once no longer has to be pointed at twice under a second name.

## [0.5.0] — 2026-08-08 — Chapter references are checked, not trusted

### Added
- **`citations/textbook_chapter_index.py` + `citations/textbook_ref_lint.py`** — proves every
  `Author Ch.N` citation in a note points at a chapter that actually exists, and prints that
  chapter's real title so a human can see whether it matches the claim. The gap this closes: 0.4.0
  made *figure filenames* exact-match strings, but a book plus a chapter number is one too — and a
  wrong one reads perfectly. Right surname, plausible number, true claim, wrong location. Two
  failure modes that survive human review because the content behind them is usually right:
  - **One name, several books.** A note cited `ElMiedany Ch.5`; that chapter is Psoriatic Arthritis
    in the rheumatology volume, and the intended source was a different ElMiedany book entirely.
    Nothing in the citation says which book it means. Fix by citing the edition
    (`Braddom 7e Ch.49`) or pinning a default in `_chapter_index.defaults.json`.
  - **File sequence cited as chapter number.** `ch105_Medical_Complications_of_SCI.md` is chapter 7
    of its book. "Ch.105" leads to the right content and to a location that does not exist on paper.
  The index normalises the six filename conventions the converter has emitted (including
  `<part>_<chapter>_Title.md`, and one-directory-per-chapter books) and records per-book
  **coverage**, because a gap in a half-converted book means *cannot verify*, not *wrong citation*.
  Verdicts: `BAD_CHAPTER` / `AMBIGUOUS` / `FILE_INDEX` (exit 1), `UNVERIFIABLE` (exit 3 — never a
  pass), `OK`. Corpus location comes from `--textbook-dir` or `TEXTBOOK_DIR`.
- **`citations/test_chapter_refs.py`** — hermetic regression suite (fake corpus in a temp dir, no
  textbooks or network needed), wired into CI. Every case locks an invariant that was a real bug
  found while running the lint over a live corpus: strategy ordering (ranking by "most chapters
  matched" reads `02_8_Title.md` as chapter 2 and mislabels a whole book), leading-zero
  normalisation, possessive stripping that must not eat a real trailing `s`, numeric — not lexical —
  ordering when mapping a file sequence back to its chapter (`ch100` sorts before `ch11`), and the
  coverage threshold that keeps a gap in a partly-converted book out of the offender list.

### Changed
- **`workflows/note-writing.md`** — new drafting rule ("read the chapter number off the corpus,
  never off the topic") with both failure modes and the commands, plus a self-check item. Exit 3 is
  called out explicitly as *not* a pass.

## [0.4.0] — 2026-08-07 — Exact-match strings

### Added
- **`figures/figure_embed_lint.py`** — proves every figure a note embeds actually exists. The
  extract contract already returns the authoritative path in its `file` field, but nothing checked
  that notes used it: a filename rebuilt from the `--out` template or from the `Fig_{id}_{Book}`
  convention looks right in review and only breaks at render time. Reports MISSING (a guessed name,
  or an embed written for an extract that actually failed) and CASE MISMATCH (opens on
  Windows/macOS, breaks on git and Linux). Exits 0 clean / 1 offenders / **3 unverifiable** — a lint
  that can't reach its source of truth must never read as a pass.

### Changed
- **Exact-match strings are copied, never generated** — documented in
  [`figures/CALIBRATION.md`](figures/CALIBRATION.md) and the `figure-remap` skill. `--caption` is
  pasted verbatim from the converted markdown, `--book` verbatim from the corpus directory name, and
  a fig_id that isn't in the manifest is a **stop**, not something to construct from the pattern you
  just calibrated (a plausible-but-wrong fig_id makes geometric matching claim the *neighbouring*
  figure — and it passes QC, because it is a perfectly good crop of the wrong thing). Notes embed
  the contract's `file` value verbatim; a failed extract gets a `<!-- TODO -->` comment and never an
  embed. No behavior change to the extractor itself.

### Added
- **CI (`.github/workflows/ci.yml`)** — GitHub Actions: the five hermetic test scripts (`converter/test_review_queue.py`, `test_table_fixes.py`, `test_table_merge.py`, `test_surya_ocr.py`, `figures/test_contract.py`) on an ubuntu + windows matrix, plus a gitleaks full-history secret scan on every push and PR. `test_docling_tables.py` stays local-only (needs a full Docling install). No runtime behavior change.
- **Corpus-maintenance tools for whole-corpus and post-batch operations**, ported from the
  production toolchain ([`docs/corpus-maintenance.md`](docs/corpus-maintenance.md)). All three act
  on an existing corpus rather than a single conversion, and the two that rewrite files default to
  a dry-run report:
  - `converter/triage_report.py` turns a batch manifest into BLOCKED / REVIEW / ODD / OK buckets,
    each with the reason and the evidence, so a bad conversion is caught by the report instead of
    by a human happening to look at that one book. Thresholds sit near the p90 of a reference
    corpus — an absolute cutoff like flag-rate > 0.40 flags ~84% of a clinical corpus, i.e.
    nothing — and are meant to be re-derived whenever the table pipeline changes.
  - `converter/strip_fake_tables.py` demotes false-positive tables — single-column pipe-wrapped
    text, mostly-empty diagram-label grids, and small word-split fragments — back to plain text in
    a corpus converted before the frame-reject fixes shipped. Content-preserving (cell text is
    re-emitted as lines, so grep still hits), a book's own `Table N.N` label vetoes demotion, and
    `--only-completed` / `--exclude-pending` keep it from racing a running batch.
  - `converter/expand_ligatures.py` expands typographic ligatures (`ﬁ` / `ﬂ` / `ﬀ` / ...) in a
    corpus converted before `clean_text()` learned to — the raw single-codepoint glyphs leave a
    book unsearchable for any word that contains one (`speciﬁc` does not match `specific`). It
    reuses the converter's own ligature map (so the two never drift), changes only those glyphs,
    and is idempotent.
  - `converter/scan_table_pass.py` recovers tables from scan-only books that routed through Surya
    OCR and so came out as running text with zero tables. It is caption-targeted: it finds the
    pages whose OCR text names a table and asks the Docling rung only about those pages (plus each
    successor), rather than rendering every page of an 800-page book.

## [0.3.1] — 2026-07-23 — Contributor fixes and production hardening

The first release to carry outside contributions. Three fixes to corpus text fidelity —
typographic ligatures, en/em dashes in figure references, and presentational HTML in EPUBs —
arrived as pull requests from [@pig18888](https://github.com/pig18888); a follow-up then
collapses the project's scattered dash definitions into one. Alongside them: two fixes proven on
a full 154-book production run before landing here, and a docs-only split into three usage
profiles so an agent installs only the stack the user actually asked for.

### Fixed
- **Typographic ligatures are expanded so the corpus stays searchable**
  ([#6](https://github.com/drpwchen/textbook-to-note/pull/6), thanks
  [@pig18888](https://github.com/pig18888)). PDF text layers emit `ﬁ`, `ﬂ`, `ﬀ`, `ﬃ`, `ﬄ`, `ﬅ`,
  `ﬆ` as single codepoints, so a search for `specific` finds zero hits in a book that holds 116
  occurrences of `speciﬁc`. `clean_text()` now maps them to their ASCII pairs explicitly — not via
  NFKC, which would also rewrite the scientific notation (`μ`, the U+2212 minus, superscripts) the
  corpus needs to keep intact.
- **Figure and table references are matched across the full range of dashes**
  ([#8](https://github.com/drpwchen/textbook-to-note/pull/8), thanks
  [@pig18888](https://github.com/pig18888)). Publishers typeset figure numbers with whatever dash
  their house style uses; Katzung 16e runs on en dashes throughout (`Figure 33–3`) — 717 en dashes
  to 8 ASCII hyphens — so the old `[-.]` pattern matched 14 references and left figure extraction
  blind for the whole book. The detection patterns now span U+2010–U+2015 and U+2212.
- **Presentational HTML is stripped from converted EPUBs**
  ([#9](https://github.com/drpwchen/textbook-to-note/pull/9), thanks
  [@pig18888](https://github.com/pig18888)). calibre leaves `<a>` / `<div>` / `<span>` wrappers
  that pandoc passes straight through in gfm; they carry no meaning but on one 52-chapter textbook
  they were 41% of every character, diluting each chunk the indexer builds. `strip_epub_noise()`
  drops the wrappers and keeps their inner text — semantic tags stay in, since `<sup>` / `<sub>`
  carry chemical formulae and charges and the table tags carry structure.
- **One dash definition, shared by both sides of the figure pipeline**
  ([#10](https://github.com/drpwchen/textbook-to-note/issues/10)). #8 widened the converter's
  figure/table reference detection to U+2010–U+2015 and U+2212, but the figure stage kept its own
  narrower, hand-maintained copies (`qc_metrics._SEP`, `figure_qc_gate._DASHES`,
  `figure_scanned._DASHES`) — so a book typeset in, say, non-breaking hyphens would get
  `<!-- REF: ... -->` markers the caption matcher silently failed to consume. The canonical set
  now lives in `shared/config.py` (`DASH_CHARS` / `SEP_CLASS`) and all four call sites import it;
  the OCR-substitution neighbour checks inside `normalize_fig_id()` were widened with it. Existing
  normalize/caption tests re-run: 242 pass / 0 fail / 5 skip, unchanged from baseline.
- **Docling degraded-book warning no longer cries wolf on every book after one failure.** The
  warning tested the worker's `last_error` for truthiness, but that field is sticky by design (the
  *last* error, never cleared on success) — with a shared warm worker, a single page timeout in book
  61 of a 154-book run flagged the next 62 books as degraded. The worker now keeps a cumulative
  `failure_count` and the book-level check compares a before/after snapshot, so the warning names
  the number of pages *this* book actually lost to fallback.
- **A PDF whose page tree pdfminer refuses is repaired instead of silently losing every table.**
  pdfplumber's parser is stricter than MuPDF about damaged page trees / xref, and returns zero
  pages where fitz reads the book fine — which costs 100% of the book's tables while the prose
  converts normally (two references of 464 and 752 pages hit this in a corpus run). When
  pdfplumber parses 0 pages but fitz sees a full book, the PDF is rewritten through fitz
  (`garbage=4, clean=True`) to a temp copy and the table pass retried on that; the repair is
  reported in the book's warnings either way. Both fixes were proven in a 154-book production
  run before landing here.

### Changed
- **Three usage profiles replace the implicit all-or-nothing setup** (docs only). The repo reads
  as one pipeline you either adopt whole or not at all, but the parts stack cleanly:
  **A** converter-only (markdown + `grep`), **B** A plus the note workflow and figures,
  **C** B plus semantic search via the companion
  [vault-search](https://github.com/drpwchen/vault-search) indexer. Both READMEs open with the
  table, and `AGENTS.md` now asks which profile *first* — before any install — and marks every
  later step with the profiles it belongs to. The failure this prevents is an agent helpfully
  installing ollama, an embedding model, and the skills for a user who only ever wanted greppable
  markdown; the same over-eagerness that made the OCR path in 0.3.0 expensive.
- **The Surya-adapter reference now reports measured GPU numbers.** The GPU smoke run finished
  after 0.3.0 was tagged, so [`docs/surya-adapter.md`](docs/surya-adapter.md) now carries it
  beside the CPU run: ~0.15 pages/s end to end and a capped inference server fitting in ~2.3 GB
  VRAM on an 8 GB card, closing [#4](https://github.com/drpwchen/textbook-to-note/issues/4).
  Flagged as an order-of-magnitude anchor — n=5 pages, measured once, on a card shared with
  another job — not a benchmark.

## [0.3.0] — 2026-07-22 — The OCR rung, and telling the truth in the docs

Where 0.2.0 was about table fidelity, this one is about the two places the project was
quietly asking users to trust something that wasn't there: an OCR rung whose central
component was never shipped, and documentation describing behaviour the code did not have.
Both were found the same way — by an outside user's agent following the docs literally and
burning hours on it ([#3](https://github.com/drpwchen/textbook-to-note/issues/3)).

### Added
- **A reference OCR adapter ships** — `converter/surya_adapter.py`, targeting Surya 0.22.x, plus
  [`docs/surya-adapter.md`](docs/surya-adapter.md) ([#4](https://github.com/drpwchen/textbook-to-note/issues/4)).
  `SURYA_ADAPTER` had been a first-class config value, required for `surya_available()`, executed
  as a subprocess — and the file it pointed at existed only on the author's machine, with no
  published interface. An agent following the setup guide reasonably assumed it was part of the
  repo, could not find it, and reverse-engineered one against the removed `surya.ocr` API. The doc
  now publishes the contract (JSON Lines on stdout, `fixture` + `blocks[].text` + **required**
  `blocks[].bbox`, one line per image even when blank, logging on stderr, non-zero exit fails the
  batch) so any engine can take that rung, and states plainly why an adapter written for Surya
  0.17 dies on 0.22: `surya.ocr` is gone, `FoundationPredictor` became `SuryaInferenceManager`,
  and blocks now carry `html` rather than flat text.
- **Documented, tested memory caps for the OCR inference server.** Surya 0.22 serves its VLM
  behind llama.cpp or vllm, and llama.cpp sizes its KV cache as
  `parallel × ctx_per_slot` — defaulting to `8 × 12288 = 98304` tokens for a model whose weights
  are ~1.4 GB. That cache, not the model, is what became a reported 48 GB run for one user. The
  doc ships a launch command with the caps in it; measured peak RSS with them was **3121 MB**.
- **OCR output QC gate** — the OCR rung now fails loud like every other rung. `surya_ocr_pdf()`
  counts unparseable adapter lines, images with no answer, and empty pages, and **raises instead
  of writing markdown** when the empty-page ratio exceeds `T2N_OCR_EMPTY_PAGE_MAX` (0.35) or mean
  characters per page falls below `T2N_OCR_MIN_CHARS_PER_PAGE` (200). Previously a JSON parse
  failure was silently `continue`d and a near-empty book reported success in KB — the shape of a
  real incident where a scanned book produced 20 KB where ~1.6 MB was expected (~25 chars/page).
  Thresholds are calibrated against two real scanned references (689 and 788 pages: empty ratios
  0.054 / 0.003, mean 1791 / 2005 chars per page), so they clear legitimate blank and plate pages
  by roughly an order of magnitude. Per-book counters are surfaced in the batch report.

### Fixed
- **Two-column reading order on OCR'd pages** — the OCR path sorted blocks by `(y0, x0)`, which
  walks across the gutter and back on every band of a two-column page, interleaving the columns.
  Every character is present and individually correct, so no downstream check could see it — the
  same defect the fitz path already carried a dedicated column sort for. Both paths now share one
  `column_order_boxes()` (`T2N_COLUMN_SORT=0` restores the old sort on both). Byte-identity of the
  fitz path across two full books was verified as part of the same re-conversion run used for #5.
- **`DOCLING_DEVICE` defaults to `auto`** instead of a hardcoded `"cuda"`, resolving CUDA → Apple
  Silicon MPS → CPU inside the worker. A CPU-only machine no longer asks Docling for CUDA, and
  `mps` is now reachable at all (previously anything that wasn't the literal `"cuda"` mapped to
  CPU). Resolution logic is unit-tested without torch or a GPU; **the real MPS path is unverified**
  — there is no Apple Silicon in the development environment.
- **pdfplumber page cache is released after each page** ([#5](https://github.com/drpwchen/textbook-to-note/issues/5)).
  `convert_pdf()` opened one `pdfplumber.PDF` for a whole book and reached into `plumber.pages[i]`
  per page. `PDF.pages` holds every materialized `Page` for the object's lifetime, and each `Page`
  caches its `chars` / `edges` / `rects` on first use, so peak memory grew roughly linearly with the
  number of pages the table gate let through — nothing released them until `close()` at the end of
  the book. Every page is read exactly once, so `flush_cache()` + `close()` after its single use
  cannot change output, and **byte-identity was verified** on two books (a 1297-page table-dense
  reference, 627 tables, and a 638-page ordinary one): 23/23 output files identical each, before
  and after. Measured peak RSS: **6899 MB → 803 MB** on the dense book (8.6x), **6209 MB → 133 MB**
  on the ordinary one (46.6x), and the curve flattens instead of climbing to the last page.
  The ordinary book is the more interesting number: the issue predicted table-sparse books would
  barely leak because the gate skips them, but the gate admits far more pages than actually yield
  tables (638 pages, 12 tables extracted, still 6.2 GB), so the leak was never confined to
  table-dense books.

### Changed
- **Documentation audited against the code, and corrected where it disagreed.** Each of these
  was somewhere a reader could act on the docs and get a different result than the repo delivers:
  semantic search was described as if an indexer shipped (it does not — `post_convert.py --index`
  prints `[skip]` and returns success without `INDEXER_SCRIPT`, which is now stated, with the
  companion repo [vault-search](https://github.com/drpwchen/vault-search) named as the thing to
  point it at); `requirements.txt` was said to cover the semantic-search stack (lines 7-16 are all
  comments); the figure-remap contract was documented with a `match_method` key that the
  validator actively *rejects* (the real key is `match_quality`, and `qc_degraded` / `qc_skipped`
  were undocumented); docs used a `textbook-md/` output directory that is really `OUTPUT_DIR`
  (default `./output`); `architecture.md` pointed at a section of itself that does not exist; and
  `scan_fix_negatives.py` read `OLLAMA_VISION_MODEL` while the rest of the repo uses the `T2N_`
  namespace (now `T2N_OLLAMA_VISION_MODEL`, with the old name kept as a fallback so existing
  environments don't silently switch models). Also corrected: the skill claimed a strict figure
  hard_fail exits 2 (it exits 1), and that chapter splitting is not attempted on OCR'd books
  (it is, best-effort).
- **README no longer claims per-page OCR engine selection** (both variants). The detection
  signals are per-page; the routing decision is per-book — one trip of the check sends the whole
  PDF to OCR. Per-page routing is future work and is now labelled as such rather than described
  as shipped.
- **Setup guide no longer provisions OCR up front** (`AGENTS.md`, [#3](https://github.com/drpwchen/textbook-to-note/issues/3)).
  Step 1 asked whether the user had a GPU and pointed at the OCR ladder before a single page had
  been converted, which reads to a coding agent as "install the OCR stack now." It is an exception
  path: OCR routing exists only in the `--batch-dir` code path, and the single-file path never
  invokes it at all. A first-time user's agent installed Surya, hit the missing adapter ([#4](https://github.com/drpwchen/textbook-to-note/issues/4)),
  wrote its own against the removed `surya.ocr` API, chased that into a local VLM inference server,
  and exhausted 48 GB of RAM — on a born-digital PDF that converted correctly with no OCR at all.
  The GPU question is gone from Step 1 and OCR now lives in a new **Step 4.5**, entered only when
  Step 4's output is actually garbled or empty, with a diagnose-before-installing checklist.
- **Related-projects section now links [note-supplement](https://github.com/drpwchen/note-supplement)**
  (both README variants). It covers the direction this pipeline deliberately does not: merging new
  source material into notes that already exist, where the risk is not missing content but silently
  overwriting content the existing note already got right.

## [0.2.0] — 2026-07-21 — Table fidelity

A sustained pass over how the pipeline handles textbook tables, driven by measuring the real
corpus rather than by intuition. Every change defaults to preserving prior output (a kill-switch
restores byte-identical behavior) unless it corrects output that was already wrong.

### Added
- **Cross-page table merge** (`T2N_TABLE_MERGE=1`, default OFF) — stitch a table that ends near
  a page bottom to a geometrically-matching table at the top of the next page; dedupes the
  repeated header, leaves a `<!-- table continues from page N -->` trace.
- **Docling table rung** (`T2N_DOCLING=1`, default OFF) — a layout-model table extractor that
  gets multi-column shape right where `pdfplumber` collapses borderless grids; falls back to
  `pdfplumber` per-page when it finds nothing, so no page is left worse off.
- **Table QC gate** — flags *structural* damage (ragged rows, empty first cell, run-together
  text, single-column collapse, content-retention) with a `<!-- ⚠️ … -->` trace, never
  auto-"fixing" it.
- **Out-of-band review queue** (`T2N_REVIEW_QUEUE=1`, default OFF; recommended ON for clinical
  corpora) — the QC gate sees structure but not **misbinding** (a value merged into the *wrong
  row* of an otherwise clean grid). There is no safe automatic fix, so the high-risk subset
  (continuation-page tables + dosage/threshold tables) is flagged for a bring-your-own-model
  second opinion. In testing ~1 in 6 continuation×dose tables carried a high-severity misbinding
  vs ~0 in a random sample. See [`docs/table-review.md`](docs/table-review.md).
- **Spanned category-header collapse** (`T2N_TABLE_HEADER_COLLAPSE=1`, default ON) — a section
  header broadcast across every column of a wide grid becomes a phantom full-width data row. A
  real data row never repeats one ≥15-char string across ≥3 columns, so the row is re-cast as a
  single header cell — structural only, never moves a value between rows. Hit 130/232 (56%) of
  one dense pharmacology reference's tables.
- **Book-level table-reliability banner** (detection only) — when ≥40% of a book's tables (given
  ≥10) trip a QC flag, a `> [!caution]` banner is hung at the top of the markdown telling the
  downstream model to verify every table against the source PDF; `reliability_flagged` /
  `flag_rate` land in the per-book stats. One reference ran 66%.
- **Whole-book table-failure warning** (`T2N_BOOK_TABLE_CHECK`, default ON) — table loss is
  bimodal (a book extracts fine or loses every table); a loud warning is emitted when a book
  yields 0 tables despite ≥10 captions, or `pdfplumber` parses 0 pages while `fitz` opens fine.

### Fixed
- **Page-frame pseudo-table rejection** (`T2N_TABLE_FRAME_REJECT`, default ON) — page-decoration
  rectangles made `pdfplumber` "find" a whole-page 1-column table that dumps every word into one
  cell (real multi-column tables arrive column-interleaved but caption-and-values intact, reading
  as clean data while the binding is destroyed). Rejected and replaced by a trace comment.
  Measured at 9.9% of extracted tables across 128 books.
- **Two false-positive table detections** — running prose and a navigation strip that the frame
  heuristic misread as tables, narrowed without regressing real rejections.
- **Docling ligature corruption** — repair ligature glyphs against the page's own text layer
  before emitting, so the markdown and the QC retention check both see corrected text.
- **Furniture false-rejections** — a geometry-only running-header/footer band rule, measured for
  its false-kill rate and narrowed.

## [0.1.0] — 2026-07-19 — Initial public release

PDF/EPUB textbook → AI-searchable markdown → structured, fully-cited notes. Five stages:
convert (0-token, silent-failure detection, column-aware reading order), chunk (heading-aware),
retrieve (local LanceDB semantic search with source weighting), write (template-driven,
citation-enforced, non-destructive), extract figures (geometric match + deterministic QC gate).
Bilingual READMEs and note templates; ships as skills an AI agent installs from `AGENTS.md`.

[0.3.1]: https://github.com/drpwchen/textbook-to-note/releases/tag/v0.3.1
[0.3.0]: https://github.com/drpwchen/textbook-to-note/releases/tag/v0.3.0
[0.2.0]: https://github.com/drpwchen/textbook-to-note/releases/tag/v0.2.0
[0.1.0]: https://github.com/drpwchen/textbook-to-note/releases/tag/v0.1.0
