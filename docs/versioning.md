# Versioning — what a version number promises

From **1.0.0** this project follows [Semantic Versioning 2.0.0](https://semver.org/) strictly,
measured against the public interface listed below. Before 1.0.0 the versioning was loose:
minor versions changed default output and flags without notice in the version number.

| Bump | When |
|---|---|
| **MAJOR** (2.0.0) | Something in the public interface is removed, renamed or changes meaning: a flag, an env switch or its default, a marker format, the corpus contract, the `extract` JSON contract. |
| **MINOR** (1.1.0) | Something is added to the public interface, **or the default output changes** — the markdown a given PDF converts to, or the files `--resplit` writes. A default-output change always comes with an **"Existing corpora change"** note in `CHANGELOG.md`: which books, how many files, and what to rebuild (usually: re-run `--resplit`, rebuild the search index). |
| **PATCH** (1.0.1) | Fixes that leave the default output of every book the same: a crash, a wrong exit code, an error message, docs, an opt-in path. |

A fix that corrects wrong default output (a split word, a misfiled column) is therefore a
minor version, not a patch: your corpus changes on the next run, and you should hear about it.

## The public interface (covered by the promise)

### Command lines

The flags, positional arguments and exit codes of:

- `converter/convert.py` (`t2n-convert`) — single file, `--batch-dir`, `--batch`, `--resplit`
  and their options
- `converter/post_convert.py` (`t2n-post-convert`)
- `converter/split_manifest.py --validate` (`t2n-split-validate`)
- `converter/page_check.py` (`t2n-page-check`) and its exit codes; which pages it picks, the size of its images and folders,
  and the wording of the instructions for models may change
- `figures/figure_remap.py extract` and `extract-page`

Every command line refuses a Python older than 3.10 with one line and exit code 2.

### Environment variables and their defaults

Paths: `BOOKS_DIR`, `OUTPUT_DIR`, `CORPUS_DIR`, `T2N_PDF_ROOTS`, `T2N_CONFIG_DIR`,
`CONVERTER_SKIP_FOLDERS`, `SURYA_VENV_PY`, `SURYA_ADAPTER`, `VAULT_SEARCH_DIR`,
`VAULT_SEARCH_PY`, `FIGURE_REGISTRY_SCRIPT` (see `shared/config.py`).

Behaviour switches — the name, the meaning of `0` / `1`, and the default:

| Switch | Default | |
|---|---|---|
| `T2N_COLUMN_SORT` | on | column-aware reading order |
| `T2N_COLUMN_GUTTER_CHECK` | on | off-centre gutter and three-column vetoes of the centre split |
| `T2N_SYMBOL_FONTS` | on | signs of publisher symbol fonts get their character |
| `T2N_SPLIT_SAME_PAGE_MERGE` | on | same-page bookmarks make one chapter file |
| `T2N_SPLIT_AT_HEADING` | on | chapter files start at their heading line |
| `T2N_SPLIT_DEEP_HEADINGS` | off | deeper outline entries written as headings |
| `T2N_CLEAR_STALE_CHAPTERS` | on | re-conversion deletes the book's old split files |
| `T2N_SIDEWAYS` | on | sideways-page detection and table re-parse |
| `T2N_TABLE_GATE` | on | cheap pre-check before the table pass |
| `T2N_TABLE_FRAME_REJECT` | on | page-frame pseudo-table rejection |
| `T2N_TABLE_FRAME_CONTENT_COLS` | on | content-column test of the frame rejection |
| `T2N_TABLE_FURNITURE_REJECT` | on | running-header/footer pseudo-table rejection |
| `T2N_TABLE_HEADER_COLLAPSE` | on | spanned category-header collapse |
| `T2N_TABLE_KEYWORDS` | empty | extra table-caption keywords |
| `T2N_TABLE_MERGE` | off | cross-page table merge |
| `T2N_BOOK_TABLE_CHECK` | on | whole-book table-failure warning |
| `T2N_REVIEW_QUEUE` | off | out-of-band table review queue |
| `T2N_RUNIN_PAIRS` | off | run-in glossary pairs rejoined |
| `T2N_REQUIRE_SOURCE_PDF` | off | resplit fails a book whose PDF it cannot find without searching |
| `T2N_BATCH_TRIAGE` | on | `--batch-dir` ends with a triage |
| `T2N_UPDATE_CHECK` | on | end-of-run line when a newer release exists |

### Output markers

- `<!-- page N -->` at the start of each PDF page (N = 1-based PDF page)
- `<!-- REF: <reference> → see PDF page N -->` after a figure / table reference
- the `Source:` line naming the source PDF
- the `<!-- ⚠️ … -->` warning comments keep their `<!-- ⚠️` prefix (their wording is not
  covered, see below)

### Corpus contract

- the `corpus.json` marker `{"format": "t2n-corpus/1", "kind": "textbook"}`
- `_manifest.json` **schema 1**: fields may be added in a minor version, never renamed or
  re-defined (see the docstring of `converter/split_manifest.py`)
- `_split_config.json` keys and their meaning

### `figure_remap.py extract` JSON

The contract object documented at the top of `figures/figure_remap.py` (`status`,
`match_quality`, `hard_fail`, `file`, `fig_id`, `reason`, `qc_degraded`, `qc_skipped`) is the
only thing on stdout; exit 0 = pass, 1 = fail, 2 = escalate.

## Not covered (may change in any minor version)

- **Figure-stage internals:** the QC gate (`figures/figure_qc_gate.py`), `pregate.py`,
  `qc_metrics.py`, the visual checks, `batch_remap.py`, their thresholds, logs and the
  `T2N_QC_*`, `T2N_OLLAMA_*`, `T2N_FIGURE_MD_BASE`, `T2N_EXTRACT_FIGURES_SCRIPT`,
  `T2N_BATCH_LOG_PATH`, `T2N_PLAYBOOK_PATH` settings. The figure stage is experimental; only
  the `extract` contract above is promised.
- **The OCR ladder and table engines:** which engines exist, their adapters' internals, Surya /
  Docling versions, and `T2N_OCR_*`, `T2N_SURYA_*`, `T2N_DOCLING`, `T2N_LIGATURE_REPAIR`,
  `T2N_GPU_LEASE_DIR`. The adapter interface in `docs/surya-adapter.md` is versioned on its
  own.
- **Wording of log lines,** progress output, report text and warning comments. Parse the
  markers and JSON listed above, not prose.
- **Helper scripts** not listed under *Command lines* (`patient_check.py`, `pc_check.py`, `chapter_check.py`, `triage_report.py`,
  `reading_order_check.py`, `strip_fake_tables.py`, `scan_table_pass.py`,
  `expand_ligatures.py`, `rename_books.py`, `scan_fix_negatives.py`, the `citations/` and
  `figures/` helpers): their flags may change in a minor version, with a CHANGELOG entry.
- **Test hooks:** `T2N_TEST_*`, `T2N_UPDATE_URL`, `T2N_UPDATE_RAW_URL`, `T2N_UPDATE_CACHE`,
  `T2N_FAKE_MODE`.
- **`INDEXER_SCRIPT`:** deprecated since 0.8.1 in favour of handing the corpus to
  ask-your-library. It still works in 1.x but is outside this promise: it may be removed in a
  minor version, announced in `CHANGELOG.md` first.
- **Byte-identity across operating systems:** a corpus converted on Windows has CRLF line
  endings and `\` in the `Source:` path; on macOS / Linux LF and `/`. Within one OS, the
  promise above holds.
