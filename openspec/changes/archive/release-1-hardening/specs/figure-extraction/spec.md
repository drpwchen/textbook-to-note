# Delta — figure-extraction

## ADDED Requirements

### Requirement: The extract CLI's stdout is the contract and nothing else

`figures/figure_remap.py extract` SHALL write exactly one JSON object (the contract: `status`,
`match_quality`, `hard_fail`, `file`, `fig_id`, `reason`, `qc_degraded`, `qc_skipped`) to stdout,
and `extract-page` one JSON object per line. Anything printed to `sys.stdout` while extracting —
by this code or by a library such as PyMuPDF — SHALL go to stderr.

#### Scenario: PyMuPDF prints a hint
- **GIVEN** the bundled sample `examples/sample/OpenStax_Anatomy-and-Physiology-Ch1_1e_2013.pdf`
  and a PyMuPDF whose `find_tables()` prints `Consider using the pymupdf_layout package…`
- **WHEN** `figure_remap.py extract --book sample --fig-id 1.6 --caption "" --out <png> --pdf <sample> --page 9 --source pdf` runs
- **THEN** `json.loads(stdout)` succeeds, its keys are exactly the contract keys, `status` is
  `pass`, the exit code is 0, and the hint (if printed) is on stderr

#### Scenario: a failed extraction (failure case)
- **GIVEN** a far-off page
- **THEN** stdout is still one JSON object (`status` `fail`) and the exit code is 1

#### Negative constraints
- MUST NOT drop what a library prints: it moves to stderr.
- MUST NOT change the contract's keys or exit codes.
