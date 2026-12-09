# Delta — conversion

## ADDED Requirements

### Requirement: A command line refuses a Python older than 3.10 in one line

Every CLI the docs tell a user to run (`converter/`: `convert.py`, `post_convert.py`,
`split_manifest.py`, `chapter_check.py`, `expand_ligatures.py`, `reading_order_check.py`,
`rename_books.py`, `scan_fix_negatives.py`, `scan_table_pass.py`, `strip_fake_tables.py`,
`triage_report.py`; `figures/`: `figure_remap.py`, `batch_remap.py`, `figure_embed_lint.py`,
`figure_qc_gate.py`, `pregate.py`, `qc_metrics.py`, `visual_check.py`,
`visual_check_batch.py`; `citations/`: `textbook_chapter_index.py`, `textbook_ref_lint.py`;
`shared/config.py`) SHALL, as its first statement after the module docstring and
`from __future__` imports, check `sys.version_info < (3, 10)`, and on an older Python write

    textbook-to-note needs Python 3.10 or newer (this is X.Y.Z)

as the only line on stderr and exit with code 2.

#### Scenario: Python 3.9
- **GIVEN** a Python 3.9 interpreter (with or without the dependencies installed)
- **WHEN** any of the CLIs above runs with `--help`
- **THEN** the exit code is 2, stdout is empty, and stderr is exactly that line with X.Y.Z the
  running version

#### Scenario: Python 3.10 or newer
- **GIVEN** Python 3.10, 3.12 or later
- **THEN** the check has no effect: output and exit codes are those of the build before it

#### Negative constraints
- The check MUST precede every import other than `sys` and every annotation evaluated at import.
- `converter/surya_adapter.py` and `converter/docling_tables.py` (run inside the OCR / Docling
  engine environments) MUST NOT carry the check.

### Requirement: A command line does not crash on a stdout that cannot encode its markers

Each CLI of the previous requirement except `rename_books.py` (which reconfigures stdout to
UTF-8 at import) SHALL, at the start of `main()` (`convert.py`, `post_convert.py`,
`split_manifest.py`) or of its `if __name__ == "__main__":` block (the others), set
`errors="replace"` on `sys.stdout` and `sys.stderr` when the stream has a `reconfigure` method
and its current `errors` is `strict`. The encoding itself SHALL NOT be changed.

#### Scenario: cp1252 stdout
- **GIVEN** `PYTHONUTF8=0 PYTHONIOENCODING=cp1252`, the quickstart's converted sample in
  `OUTPUT_DIR` and its split config in the corpus
- **WHEN** `post_convert.py --resplit-only --corpus <dir>` runs a second time (nothing to resplit)
- **THEN** the exit code is 0, stderr has no traceback, and stdout contains
  `? nothing to resplit` where the UTF-8 output has `✓ nothing to resplit`

#### Scenario: figure_embed_lint on cp1252 (failure case)
- **GIVEN** the same encoding and a note embedding a file that does not exist
- **WHEN** `figures/figure_embed_lint.py <notes> --notes-dir <notes>` runs
- **THEN** the exit code is 1 (broken embed found, as documented), stdout contains
  `? 1 note(s)`, and stderr has no traceback

#### Scenario: UTF-8 stdout
- **GIVEN** a UTF-8 stdout
- **THEN** stdout is byte-identical to the build before this change (`✓`, `❌` unchanged)

#### Negative constraints
- MUST NOT change `sys.stdout.encoding`.
- MUST NOT replace or remove any marker in source code.

### Requirement: `--batch-dir` finds books whatever the letter case of their suffix

`--batch-dir <dir>` SHALL convert every regular file under `<dir>` (recursively) whose suffix,
lower-cased, is `.pdf` or `.epub` — all PDFs sorted by path, then all EPUBs sorted by path — and
SHALL skip every file whose name starts with `._` (macOS AppleDouble metadata).

#### Scenario: upper-case suffix on macOS / Linux
- **GIVEN** `books/` holding the quickstart sample renamed to `…_2013.PDF`
- **WHEN** `convert.py --batch-dir books` runs on any OS
- **THEN** stdout contains `Found 1 PDFs` and `output/…_2013/full_text.md` is written

#### Scenario: AppleDouble files (failure case)
- **GIVEN** `books/._…_2013.pdf` (a 4 KB metadata file, not a PDF) next to the real PDF
- **THEN** it is not counted, not opened and not reported as an error

#### Negative constraints
- MUST NOT pick up a folder whose name ends in `.pdf`.
- MUST NOT change the order or the progress keys of a library whose files all end in lower-case
  `.pdf` / `.epub`.

### Requirement: Junctions are links on every supported Python

`resplit.is_junction(p)` SHALL return `Path.is_junction()` where it exists (3.12+), and
otherwise whether `os.lstat(p).st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT`; a missing
`st_reparse_tag` attribute (any non-Windows OS) or an `OSError` gives False.
`resplit._is_dir_link` and `post_convert._is_link` SHALL use it.

#### Scenario: Windows, Python 3.10
- **GIVEN** `corpus/<book>/figures` is a junction made by `post_convert.py`
- **WHEN** `post_convert.py` or `--resplit --force` checks it
- **THEN** it is treated as a link (not copied, not descended into, moved as a link) — the
  checks `test_private_upport.py` and `test_resplit.py` make on 3.12 pass on 3.10

#### Scenario: not a junction (failure case)
- **GIVEN** a plain folder, a missing path, or (macOS / Linux) a symlink
- **THEN** `is_junction` is False and raises nothing

### Requirement: A figure reference never takes the first letter of the next word

The figure-reference pattern of `converter/convert.py` SHALL take a trailing
`and` / `to` / `,` + panel letter into the reference only when that letter is not followed by
another letter.

#### Scenario: two references
- **GIVEN** the page text `Figure 1.4 and Figure 1.5`
- **WHEN** the page is annotated (page 5)
- **THEN** the text is
  `Figure 1.4 <!-- REF: Figure 1.4 → see PDF page 5 --> and Figure 1.5 <!-- REF: Figure 1.5 → see PDF page 5 -->`;
  likewise `Figure 1.4, which` and `Figure 1.4 to Figure 1.6` end the first reference at `1.4`

#### Scenario: panel letters
- **GIVEN** `Figure 2.3a and b show` or `(Fig. 5.1A to C).`
- **THEN** the reference is `Figure 2.3a and b` / `Fig. 5.1A to C`, as before

#### Negative constraints
- MUST NOT insert a marker inside a word.
- MUST NOT change table, box or CJK reference patterns.

## MODIFIED Requirements

### Requirement: The converter CLIs tell the user when a newer release exists

`convert.py main()` and `post_convert.py main()` SHALL call `shared.update_check.register()`,
which, unless `T2N_UPDATE_CHECK=0`, runs `update_check.run()` at interpreter exit.

`run()` SHALL print exactly one line to stdout, as the last line of the output,

    textbook-to-note 有新版 {latest}（你現在是 {current}），對 AI 說『幫我更新轉檔工具』 · New version {latest} (you have {current}): ask your AI agent to update textbook-to-note

when and only when the latest release is strictly newer than the installed version, compared as
integer tuples (`v0.10.0` > `0.9.9`).

- **Installed version:** the `version = "…"` line of the checkout's `pyproject.toml`, else the
  installed package metadata; none → nothing is checked or printed.
- **Latest release:** `tag_name` of `GET https://api.github.com/repos/drpwchen/textbook-to-note/releases/latest`,
  unauthenticated, header `User-Agent: textbook-to-note-update-check`, timeout `TIMEOUT_S` = 3 s.
- **Rate-limit fallback:** when that GET answers HTTP 403 or 429, one
  `GET https://raw.githubusercontent.com/drpwchen/textbook-to-note/main/pyproject.toml` with the
  same header and timeout, whose first `version = "…"` line is the latest version. No fallback
  for any other failure.
- **At most once per `CHECK_INTERVAL_S` = 86,400 s:** the time of the last attempt and its answer
  are stored in `~/.cache/textbook-to-note/update_check.json` (`T2N_UPDATE_CACHE` overrides the
  path); within the interval the stored answer is used and no request is made. A failed attempt
  is stored too (keeping the previous answer).

#### Scenario: a newer release exists
- **GIVEN** the API answers `{"tag_name": "v99.0.0"}`
- **WHEN** `python converter/convert.py` runs
- **THEN** stdout is the output with the check off, followed by exactly the line above with
  latest `99.0.0`, and no fallback request is made

#### Scenario: rate limited, the fallback answers
- **GIVEN** the API answers HTTP 403 (or 429) and the fallback serves `version = "99.0.0"`
- **THEN** stdout is the output with the check off followed by the line with latest `99.0.0`;
  exactly two requests were made, API first, both with the User-Agent above

#### Scenario: already the latest
- **GIVEN** the API (or, after a 403, the fallback) answers the installed version
- **THEN** stdout is byte-identical to the output with the check off

#### Scenario: no network, rate limited without fallback, or malformed (failure cases)
- **GIVEN** the URL is unreachable; or the API answers HTTP 403 and the fallback is unreachable;
  or the API answers a body that is not JSON (no fallback is tried)
- **THEN** stdout is byte-identical to the output with the check off, the run does not fail,
  and a second run within 24 h makes no request and does not wait

#### Scenario: kill switch
- **GIVEN** `T2N_UPDATE_CHECK=0`
- **THEN** stdout is byte-identical to the build before this change, no request is made and no
  cache file is created

#### Scenario: unwritable cache (failure case)
- **GIVEN** the cache path cannot be created
- **THEN** the run does not fail and the line is still printed when a newer release exists

#### Negative constraints
- MUST NOT send anything but those GETs — at most two per check, the second only after a 403 /
  429 — (no version, path, book, machine or user data).
- MUST NOT require a GitHub account or token.
- MUST NOT pull, install or modify anything.
- MUST NOT raise out of `run()` or change any exit code.
- MUST NOT run from library functions — only the two CLIs' `main()`.
