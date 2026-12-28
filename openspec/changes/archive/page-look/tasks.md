# Tasks: page-look

## Implementation
- [x] `converter/patient_check.py`  → Pages that look like patient data are named before anything is sent
- [x] `converter/pc_check.py`, `--try`  → The user learns what this computer can do
- [x] `page_check.py look`: question, cost, held pages  → Every page is looked at once, after one question
- [x] Folders of 5, instruction on every page, full-size images, `converter/page_prompts.py`  → Pages are handed out in small folders, with the instruction on every page; A page can be put next to its text
- [x] `retype`, `settle`, second look, `status` with doubt  → Only wrong pages are done again, and then looked at again
- [x] Length and blank-page tests in `replace` and `retype`  → New text for a page is tested for two things a model does not notice
- [x] Wording of the cost  → Estimates are called estimates
- [x] `pages` without the 60-image stop once `look` was agreed  → Page images beyond 60 need the user's yes
- [x] Skill, `AGENTS.md`, `docs/ocr-ladder.md`, both READMEs, quickstart  → One sentence puts a book into the library; OCR is a ladder with the frontier model last

## Verification
- [x] `converter/test_page_look.py`: a test per scenario that needs no model; `converter/test_page_check.py` still passes
- [x] Exam pages with the shipped instruction and folder sizes: table in `proposal.md`; typing out 391 of 393
- [x] False alarms of the patient check on real textbooks: 32 of 8,899 pages
- [x] A look inside Claude Code with a real agent: 5 pages of the bundled sample with 3 planted errors, all 3 found (Haiku, 61,000 tokens, 29 s). Scores were measured through the API

## Ship
- [x] `CHANGELOG.md` entry, released as 1.2.0
- [x] Version bump to 1.2.0
- [ ] Tag and GitHub release (release step)
- [x] Archive: fold the delta into `openspec/specs/`, move this directory to `changes/archive/`
