# page-batches

Requested by the maintainer on 2026-12-28 after reading the flow of `page-look`, and shipped in the same version: the number of pages that go
together has to depend on the pages, and a published book has no patient data to look for.

## Why

- **5 and 10 pages were fixed numbers.** A page of two columns in small type holds several times the text of a page of a pocket book.
- **A model takes in an image of limited size.** A spread or a large sheet is scaled down to it, and fewer pages in the folder do not make its print larger.
- **The question about patient data made no sense for a textbook.** In 21 textbooks the check named 32 of 8,899 pages, none of them with patient data.

## Where the numbers come from

- Load: the middle page of 2,252 pages from 450 medical books has 1,070; 5 of them are the folder size that had been measured.
- Line height: in the exam of `page-look` errors were found on print of 17 px as well as on larger print (24 of 25 pages up to 18 px); images of 1,100 px, about 11 px
  a line, lost 8 of 24 missing negations. It is measured on the image. The size of the sheet says nothing: one book has sheets of 73 x 98 inches and lines of 20 px.
- The same exam with the new folders, 26 folders for 173 texts: 38 of 42 wrong pages (before 39), 21 of 22 badly wrong ones (22), 75 of 81 signs and
  directions (75), 36 of 37 tables fallen apart (35 of 36), 8 of 30 sound pages called wrong (7).
- New pages with one planted error: `docs/ocr-ladder.md`, "How many pages go into a folder". Cutting made no difference that can be shown on clean pages with lines of
  10 to 15 px. It stays because the request asks for it, it costs about US$0.001 for a spread, and blurred scans were not tested.
- A published book is recognised without the user in 212 of 395 PDFs of a medical library; for the others the user or the file name has to say it.

## What changes

- `page_check.py`: `next_batch`, `line_height`, `grid`, `cut`, `load`; `look --kind book|other`; the cost follows the text and the parts.
- `patient_check.py`: `published`, `--kind other`.
- `page_prompts.py`: a paragraph for folders with parts. The measured instruction is unchanged.
