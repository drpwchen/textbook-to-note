# release-1-hardening

Tier 1 — 2026-12-09. From the independent 1.0 readiness review (B1–B6, S1–S10, N1–N7) and the
maintainer's fix brief for 1.0.0. **Status: implemented on `release/1.0`, awaiting the
maintainer's line-by-line approval of this proposal and its delta before merge.**

## Why

The tool is about to be handed to students on macOS, Linux and Windows who install it from a
fresh `git clone`. The review ran it on Python 3.9 / 3.10 / 3.12 / 3.14, on Windows and on
Linux, and with non-UTF-8 consoles, and found that the default path breaks in ways the
maintainer's machine and CI could not show:

- **Python 3.9** (the `python3` of Apple's command-line tools up to macOS 15): `pip install`
  succeeds, then `convert.py --help` dies with `TypeError: unsupported operand type(s) for |`.
- **cp950 / cp1252 stdout** (any Windows without the UTF-8 option, output redirected — which is
  how an AI agent's shell runs it): `post_convert.py --resplit-only` crashes on its own `✓`
  with `UnicodeEncodeError`; so do the OCR path (`→`), the books.json path (`✓ ✗`) and
  `figure_embed_lint.py` (`❌ ✅`).
- **`.PDF` on macOS / Linux:** `--batch-dir` used `rglob("*.pdf")`, which is case-sensitive on
  POSIX: `Book.PDF` was silently not converted (measured in WSL: `Found 1 PDFs` for one `.pdf`
  and one `.PDF`).
- **Python 3.10 / 3.11 on Windows:** `Path.is_junction` is 3.12+, so a figure junction was taken
  for a plain folder (3 test failures on 3.10: `test_private_upport` 50/52, `test_resplit`
  120/121).
- **`figure_remap.py extract`:** its stdout is documented as the JSON contract, but PyMuPDF's
  `find_tables()` prints `Consider using the pymupdf_layout package…` in front of it;
  `json.loads(stdout)` failed on the bundled sample (Fig 1.6, p. 9) with PyMuPDF 1.27.2 and
  1.28.2.
- **Figure references:** `Figure 1.4 and Figure 1.5` became
  `Figure 1.4 and F <!-- REF: Figure 1.4 and F → see PDF page 5 -->igure 1.5` — in the
  quickstart sample itself. Grep for `Figure 1.5` misses that line. Measured on the maintainer's
  corpus (`textbook-md`, read only, regex `(and|to|,)\s*[A-Za-z] → see PDF page \d+ -->[A-Za-z]`):
  **3,621 lines in 962 files** of 167 of 291 book folders (2,015 lines outside `full_text.md`,
  which duplicates the chapter files). By connector: `,` 2,830, `and` 819, `to` 69.
- **Update notice:** Chinese only in an English-first repo, and silent for most of a classroom:
  60 unauthenticated API requests per hour per IP, one NAT address for the room (the review got
  HTTP 403 from the maintainer's own PC).

## What changes

1. Every user-run CLI stops on Python < 3.10 with one line,
   `textbook-to-note needs Python 3.10 or newer (this is 3.9.25)`, exit code 2.
2. Every user-run CLI replaces an unencodable character on stdout/stderr with `?` instead of
   crashing. On a UTF-8 stdout the output is byte-identical.
3. `--batch-dir` matches `.pdf` / `.epub` in any letter case and skips `._*` AppleDouble files.
4. Junctions are recognised on Python 3.10 / 3.11 through the reparse tag of `os.lstat`.
5. `figure_remap.py extract` / `extract-page`: everything printed during extraction goes to
   stderr; stdout carries only the JSON (JSONL).
6. A trailing panel letter of a figure reference (`Figure 2.3a and b`) is taken only when no
   letter follows it.
7. The update notice is one bilingual line, and on HTTP 403 / 429 from the API the version is
   read once from `pyproject.toml` on `main` (raw.githubusercontent.com).

Docs and CI (no requirement): quickstart and `AGENTS.md` Step 2 use a venv created with
`python3` / `py`, every command is one line or has a PowerShell variant; README claims match
what CI runs; CI covers Windows, macOS and Linux × Python 3.10 and 3.12, the quickstart from a
fresh checkout, and a cp1252 Windows job; `pymupdf>=1.25,<3` imported as `pymupdf`;
`docs/versioning.md` defines the 1.x promise.

## Not doing

- No `requires-python` bump to 3.12 (3.10 is kept and now tested).
- Not making the corpus byte-identical across operating systems (CRLF on Windows, `\` in the
  `Source:` path — review N1); `docs/versioning.md` states it.
- Not changing `SKIP_FOLDERS` matching or the batch progress key's path separator (N2).
- Not decoding `cmd /c mklink` errors with the OEM code page (N3).
- Not making the test harnesses themselves print on cp1252 (N4); CI keeps `PYTHONUTF8=1` for
  the test-suite job and runs the CLIs without it in a separate job.
- Not touching `.claude/settings.json`'s maintainer hook (S2).
- Not removing `INDEXER_SCRIPT`: it is a requirement with scenarios, three tests and four docs,
  not a mechanical removal. `docs/versioning.md` puts it outside the 1.x promise instead.
- `Figure 1.4 and a larger view` still takes `and a` into the reference (a single letter
  followed by a space is indistinguishable from a panel letter); out of scope.
- Not changing the PyMuPDF warnings themselves or `find_tables()` calls; not touching any QC
  threshold or `T2N_TABLE_*` constant.
- The GitHub Release object for each tag (review B6/S10) is a release-step task, not code.

## Risk

- **Default output changes (item 6):** every book with a `Figure X and Figure Y`,
  `Figure X, which…` or `Figure X to Figure Y` line gets a different REF marker on its next
  conversion — the 3,621 lines above. This corrects demonstrably wrong output (a word split by
  a marker), which is what the repo rule requires of a default-ON change; it has no kill switch,
  as no one wants the split word back. CHANGELOG carries an "Existing corpora change" note.
  `--resplit` does not re-annotate: the markers change only when a book is re-converted.
- **Update check (item 7), default stays ON** — maintainer decision (2026-12-09): users who do
  not know a release exists cannot opt in to hearing about it. The fallback adds at most one
  request (same 3 s timeout, same User-Agent, nothing about the user sent), only after a
  403/429, at most once a day; an offline machine still waits at most once a day (now up to
  2 × 3 s if the API answered 403 and the fallback then timed out).
- **The fallback trusts `main`:** `pyproject.toml` on `main` equals the latest release only
  because versions are bumped in the release commit alone. A version bump merged to `main`
  before its tag would be announced early. `docs/versioning.md` and the release flow keep the
  bump in the release commit.
- **Item 2** changes nothing on a UTF-8 stdout (the stream's `errors` is changed only when it is
  `strict`; the encoding is never changed). On a cp1252 stdout, a book title in Chinese prints as
  `?` where it used to crash.
- **Item 1** runs at import of the CLI modules: a 3.9 interpreter importing `converter/convert.py`
  as a library now exits 2 instead of raising `TypeError` — it could not have worked either way.

## Measured (2026-12-09)

See the report of this change; summary in `tasks.md` § Verification.

## Affected specs

- `openspec/specs/conversion/spec.md` — 5 requirements added, 1 modified (update check)
- `openspec/specs/figure-extraction/spec.md` — 1 requirement added
