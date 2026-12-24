# page-check-one-sentence

Tier 2 (touches OCR routing). **Approved 2026-12-24** by the maintainer, with one change: redoing bad
pages is bounded by the result and has a fallback, not by three rounds. Decisions: an unchecked book may
enter the library with a reminder; 20 pages per book; a model may read a whole scan once the user agreed
to the stated cost.

## Why

A PDF can carry a text layer that has nothing to do with what is printed on the page: old OCR that
misread everything, a font whose character table is wrong, a layer shifted by a page. The converter
copies that layer and reports success. Fifteen synthetic books (fourteen with a
broken layer, one plain scan as a control) were built from the bundled CC BY sample
(33 pages each) and one self-written Chinese text, and converted with 1.1.0 (not yet released), without an OCR
engine:

| Broken text layer | Bad pages | `--batch-dir` | Triage | Single file |
|---|---|---|---|---|
| Page scan + old OCR layer of number codes | 33 | exit 0 | `OK` | `[OK]` |
| Page scan + old OCR layer of wrong letters | 33 | exit 0 | `OK` | `[OK]` |
| Page scan + old OCR layer, about 1 letter in 13 wrong | 33 | exit 0 | `OK` | `[OK]` |
| Font table maps letters to digits | 33 | exit 0 | `OK` | `[OK]` |
| Font table maps letters to private-use codes | 33 | **exit 1, `FITZ-FAIL`** | - | `[OK]` |
| Font table maps letters to other letters | 33 | exit 0 | `OK` | `[OK]` |
| Font table missing (pdfplumber shows `(cid:NN)`) | 33 | exit 0 | `OK` | `[OK]` |
| Identity-H font, no table | 33 | exit 0 | `OK` | `[OK]` |
| Text layer one page off | 33 | exit 0 | `OK` | `[OK]` |
| Chinese scan read by an English OCR engine | 33 | exit 0 | `OK` | `[OK]` |
| Number codes on pages 13-23 only | 11 | exit 0 | `OK` | `[OK]` |
| No text on pages 13-23 only | 11 | exit 0 | `OK` | `[OK]` |
| Private-use codes on pages 13-23 only | 11 | exit 0 | `OK` | `[OK]` |
| Scan whose only text is a scanner-app watermark | 33 | exit 0 | **`BLOCKED`** | `[OK]` |
| Scan with no text (control) | 33 | **exit 1, `SCAN`** | - | `[OK]` + warning |

Twelve of fifteen are filed as `OK` with exit code 0.

Root cause: nothing compares the text with the page. `is_scan_only()` counts characters on the first
five pages. `detect_fitz_silent_failure()` asks, on five sampled pages, whether more than half of the
characters are of an unusual kind; digits and Latin letters are not, however wrong they are. Triage
judges the text by bytes per page only. The single-file path never runs the second check, and only prints
a warning when the first one trips.

Adding a rule per failure type does not end: each row above would need its own, and a page that is one
page off is flawless text. A model that sees the page image and the text next to each other needs no
rule for any of them.

## What changes

- After a conversion, the agent looks at about 20 pages of the book, image next to text, before it says
  the book is done. Twelve are random, one from each twelfth of the book; eight are the pages least like
  the rest of the same book.
- When a page is bad, the agent finds how far the damage goes, redoes those pages by whatever route
  works, and looks again until they are good. When every usable route was tried, or two changes in a row
  did not help, it keeps the best text; pages still not good are marked in the text and named to the user.
- One sentence ("把這本書轉成你能讀的，收進書庫") runs all of it, through the existing
  `textbook-to-md` skill.
- The documents state the goal, what counts as good, and the tools. They stop prescribing a diagnosis.

## What is removed

- `docs/ocr-ladder.md`: the four-signal silent-failure recipe and its per-page `verdict` field. The code
  never had them.
- The README claims (gate 1 and the OCR ladder paragraph, both languages) that pages are scored for garble
  ratio, density, font risk and pattern misses and that only those pages go to OCR. The code does not do this.
- `skills/textbook-to-md/SKILL.md` "Quality verification" checklist, and the diagnosis steps of
  `docs/setup-details.md` Step 4.5.
- In the spec, the scenario "Sparse page count triggers the density check". Its two numbers (0.35 and 200)
  belong to the check of OCR output, not to routing; they move, corrected, to the OCR ladder requirement.
- README step 6 as the main path. Its commands stay as the fallback.

## Not doing

- No new rule or threshold that recognises a kind of broken text.
- No change to which PDFs `--batch-dir` routes to OCR, and none to the exit codes. The existing two
  checks stay as a free first guess at the method; passing them no longer means anything.
- No automatic install of an OCR engine.
- No sending of a whole book to a model without the user agreeing to the stated cost.
- No re-check of books already in a corpus.
- No table check: the review queue and the QC gate are unchanged.

## Risk

- A look at 20 pages is a sample. With 10% of a 600-page book bad, the twelve random pages alone miss it
  in 28% of cases when the bad pages are scattered and 9% when they are in one block; at 2% it is 79%
  and 76%. The eight odd pages are there for small damage: in the prototype, on the 33-page sample, they held a single
  bad page in 33 of 33 positions for every garbled or empty layer tried, but in 8 of 33 for a page
  carrying its neighbour's text and 12 of 33 for mild misreadings. Small damage of those two kinds can
  be missed, and the report to the user must not claim otherwise.
- The images and text of the looked-at pages go to the model provider. Today conversion sends nothing.
- The ranking was run on 50 real books (28,960 pages): no error, no book stopped, at most 18 s per book. Pages
  with next to no text filled all 8 places in many of them, so they may now take 3. With one damaged
  page per book, the 8 pages then caught number codes in 49 of 49 books (13 before), wrong letters in 18 (6),
  an emptied page in 36 (40), a neighbour's text in 4 (3) and mild misreadings in 3 (2).

## Affected specs

- `openspec/specs/conversion/spec.md`: eight requirements added; "Silent extraction failure is
  detected, not trusted" and "OCR is a ladder with the frontier model last" modified.
