# first-run-readiness

Tier 1.

## Why

The tool is about to be used by people who have never programmed. Walking the README from a clean
Windows profile, and making the mistakes such a user makes, found:

- `Activate.ps1` is blocked by the default PowerShell policy, so every later command used the wrong
  Python or none.
- A folder whose first book is a scan, a locked PDF or a damaged file ended the whole batch in a
  traceback (the progress file was written before its folder existed). The other books were not
  converted. A locked or damaged file was reported as a scan needing OCR.
- A mistyped file name was a traceback; a mistyped folder printed `Batch-dir done`.
- A single scanned PDF printed `[OK]` and wrote an empty file.
- A book that failed was marked completed, so it was skipped after the cause was fixed.
- On the bundled sample the Key Terms pages listed all terms, then all definitions. The fix existed
  only as an environment variable, and it left the `KEY TERMS` heading below the entries, so the
  chapter split filed 28 of them under the section before.

## What changes

- One line in Chinese and English says what is wrong with a file and what to do next.
- One unreadable book no longer stops the others.
- A failed book is tried again on the next run.
- Long books announce their page count and approximate duration.
- `--glossary-pairs` is the command-line form of `T2N_RUNIN_PAIRS=1`; the heading above the entries
  goes back above them.
- The READMEs carry a complete path for people who have never used a terminal.

## Not doing

- `T2N_RUNIN_PAIRS` stays off by default: its default is covered by `docs/versioning.md`.
- No password removal, no automatic OCR install.
- No installer program.

## Risk

Exit codes change in two cases that used to be misleading: a missing `--batch-dir` folder is 2
(was 0), and a batch with an unreadable file is 1. A clean run is unchanged.

## Affected specs

- `openspec/specs/conversion/spec.md` — three requirements added, "Run-in glossary entries can be
  rejoined on the text-layer path (opt-in)" modified
