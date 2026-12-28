# Delta: conversion

## MODIFIED Requirements

Text that replaces or joins the text of `page-look`. Requirements touched: "One sentence puts a book into the library", "Pages that look like
patient data are named before anything is sent", "Every page is looked at once, after one question", "Pages are handed out in small folders, with
the instruction on every page".

```diff
-check it for patient data, convert it, ask how to go on
+check it for patient data unless it is a published book, convert it, ask how to go on
```

```diff
-these: pages that may hold patient data, whether
+these: pages that may hold patient data (never for a published book), whether
```

```diff
-- MUST NOT show any page to a model before the patient check has run and the user has agreed.
+- MUST NOT show any page to a model before the user has agreed and, unless it is a published book, the patient check has run.
```

```diff
-Exit code: 0 nothing found, 1 something found or not checked, 2 not done.
+Exit code: 0 nothing found or not searched, 1 something found or not checked, 2 not done.
+
+The check is for slides, handouts, own scans, files from a hospital and files nobody can place. A published book is not searched, by this script
+or by `look`: when the user says that it is one (`look --kind book`, remembered for the book), or when the file has 100 pages or more (`BOOK_PAGES`), at most 3 of 12
+sampled pages are landscape and at most 3 are scans, and one of its first 12 pages holds an ISBN together with an imprint. `--kind other` searches it all the same.
+
+#### Scenario: a published book
+- **GIVEN** a 120-page PDF with an ISBN and a copyright line on page 4 and `MRN` on page 61
+- **WHEN** `patient_check.py` or `look` runs
+- **THEN** stdout says that it is a published book and why, page 61 is not named, and `look` asks about the cost only
+
+#### Scenario: looks like a book, but nobody can be sure (failure case)
+- **GIVEN** the same file as slides, as a scan, with 70 pages, or without the copyright line
+- **WHEN** `patient_check.py` runs
+- **THEN** page 61 is named as `chart number` and the exit code is 1
```

```diff
-its first call prints the findings of the
-patient check, the cost
+its first call prints the findings of the
+patient check (or that a published book is not searched), the cost
```

```diff
-`look` SHALL write folders of at most 5 pages (`LOOK_PAGES`): the page image,
+`look` SHALL write folders of consecutive pages: the page image,
```

```diff
-Images SHALL have a long edge of 2,576 px, less where more than 4,784 patches of 28 px would result.
-
-#### Scenario: interrupted
+Images SHALL have a long edge of 2,576 px, less where more than 4,784 patches of 28 px would result.
+
+How many pages a folder holds SHALL follow from the pages (`next_batch`): their load, one for each Chinese character and a quarter for each other character, adds up to
+at most 5,500 (`LOOK_LOAD`) and there are at most 7 (`LOOK_PAGES`); for `retype` 11,000 and 10. A page above the limit is alone. The height of a line of print is measured on the
+image of the whole page (`line_height`). Below 16 px (`LINE_MIN`) the page SHALL be alone in its folder and be cut into the fewest parts, at most 9, on which a line is
+18 px high; the parts overlap by 6% on each side and lie next to the image of the whole page as `part_NNNN_1.jpg` and so on, and `PROMPT.md` says how to use them.
+The printed cost SHALL count the text of every page, and the parts by a sample of at most 24 pages.
+
+#### Scenario: ordinary pages and small pages
+- **GIVEN** 12 pages A4 with 5,300 characters each, or 16 pages of 360 x 540 points in 13-point type
+- **WHEN** `look` hands them out
+- **THEN** the folders hold 5, 5 and 2 pages, or 7, 7 and 2
+
+#### Scenario: a spread, a large sheet and ordinary pages in one book
+- **GIVEN** nine pages: 3 is a spread and 6 an A3 sheet, both in 8-point type, 8 an A3 sheet in 22-point type
+- **WHEN** `look` hands them out
+- **THEN** the folders hold 1-2, 3, 4-5, 6 and 7-9; only pages 3 and 6 are cut, and every word of them stands whole on a part
+
+#### Scenario: a scanned spread (failure case)
+- **GIVEN** a spread as a picture without text, on a sheet of any size
+- **WHEN** it is handed out
+- **THEN** it is cut like the printed one
+
+#### Scenario: interrupted
```

```diff
-- MUST NOT hand out more than 5 pages to look at, or 10 to type out, in one folder.
+- MUST NOT hand out more than 7 pages to look at, or 10 to type out, in one folder.
```
