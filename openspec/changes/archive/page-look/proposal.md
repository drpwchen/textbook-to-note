# page-look

Tier 2 (touches OCR routing in the documents and the route a page takes). The flow was **approved by the maintainer on
2026-12-28**: patient data first, then "in a hurry?", then this computer against online with time and cost, a look at
every page, and only the wrong pages typed out again. The decisions on top of it: Claude Sonnet types online; every page
is looked at, asked once with the cost; folders of 10 pages at most.

## Why

- **A sample misses pages.** `page_check.py pages` looks at 20 pages. In 50 real books its 8 odd pages held a page with its
  neighbour's text in 4, mild misreadings in 3. A lost `<` leaves a page that reads perfectly.
- **A cheap model can look at all of them.** Measured on 85 real pages with 416 texts (as extracted, repaired, and with one
  planted error each): Claude Haiku 5.5 called 41 of 42 wrong pages wrong and pointed at 155 of 167 lost or turned signs
  and directions. That is about US$1 for a 600-page book at list prices.
- **The images are too small today.** At 1,100 px a lost "not" was pointed at on 16 of 24 pages, at the model's full size on 21.
- **The estimate is wrong.** The script says 2,000 tokens a page; measured, it is about 7,000. The skill says at least US$3
  per 100 pages typed out by a model; with Claude Sonnet it is US$2.3.
- **Nothing checks for patient data** before pages are sent, and nobody tells the user what the own computer could do.

How the pages are handed out decides whether it works. The same model and instruction, on the same pages:

| | one page per request | 10 pages, one answer at the end | 10 pages, answer after each | 5 pages, answer after each, instruction with every page |
|---|---|---|---|---|
| wrong pages called wrong | 41/42 | 26/42 | 35/42 | **39/42** |
| badly wrong pages (30% of the test items or more) | 22/22 | 18/22 | 20/22 | **22/22** |
| signs and directions pointed at (same 81 in all) | 73/81 | 54/81 | 71/81 | **75/81** |
| tables fallen apart into loose lines | 35/37 | 17/37 | 36/37 | **35/36** |

Typing out is not sensitive to it: Claude Sonnet 5.6, 10 pages in one go, 391 of 393 test items, the same as one by one.

## What changes

- `converter/patient_check.py`: which pages look like patient data; runs locally, prints page numbers and kinds only, and
  writes thumbnails for the user for pages it cannot read.
- `converter/pc_check.py`: can this computer do the OCR, how long; `--try` measures it on 3 pages of the book.
- `converter/page_check.py`: `look` (every page, folders of 5 for a cheap model), `retype` (wrong pages, folders of 10),
  `settle`; page images as large as the model takes them; warnings for new text that is much shorter or stands on a page
  without print.
- The skill, `docs/ocr-ladder.md` and `AGENTS.md` describe the new order. Typing out online is a choice with a price, no longer the
  last resort.
- READMEs: cost, "what leaves your computer", "0 tokens".

## Not doing

- No change to which PDFs `--batch-dir` sends to an OCR engine, to its thresholds or to any exit code of the converters.
- No call to a model or the network from any script; the agent hands the folders to models.
- No reading of the labels inside figures. No route measured reads them.
- No removal of `pages` and `record`: the 20-page sample stays for whoever wants less.
- No automatic removal of patient data, and no claim that a file is free of it.
- No automatic install of an OCR engine.

## Risk

- Every page is sent instead of 20. Therefore nothing is handed out before the user agreed to the stated cost, and pages can be held back.
- About one sound page in five is called wrong and typed out for nothing. On half of 40 such pages checked by hand something was wrong after all.
- The same page looked at twice can get two answers; a look is no guarantee.
- Measured through the API with an agent's order of steps, not inside Claude Code. Pages were books; slides were not tested.
- The share of a subscription's weekly limit is an estimate and is called one wherever it is stated.
- The patient check was tried on 8,899 pages of textbooks (32 pages named, 0.4%) and on invented records. How many real ones it misses is not known.

## Affected specs

- `openspec/specs/conversion/spec.md`: seven requirements added; "OCR is a ladder with the frontier model last", "A page can be
  put next to its text", "Page images beyond 60 need the user's yes" and "One sentence puts a book into the library" modified.
