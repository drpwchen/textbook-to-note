# Tasks — figure-single-raster-pages

- [x] `_text_outside_rasters()` in `_select_backend()` → A page with its own text is not treated as a scan
- [x] `_body_text_in_crop()` after the scanned backend's QC → Body text is not returned as a figure
- [x] `_drop_rasters_beyond_text()` → A picture beyond a body paragraph belongs to something else
- [x] `PAGE_MARGIN_BAND` in the label step → A running header is not part of a figure
- [x] `figures/test_contract.py`: a check per scenario

## Measurement

Bundled sample, all 19 figures, every crop looked at: 11 right before, 19 right after (Fig 1.1 also
holds the chapter title above it).

Three whole open textbooks (OpenStax Pharmacology, Anatomy and Physiology 2e, Astronomy 2e; 3,000+
pages), 40 figure captions sampled from each, old and new crops looked at side by side:

| | before | after |
|---|---|---|
| crop changed | – | 73 of 120 |
| returned as `pass` but holds body text | 40 | 0 |
| returned as `pass` but part of the figure is missing | 15 | 0 |
| refused | 3 | 4 |

The 4 refusals: one page holds no picture (the "caption" is a sentence), two chapter-opening photos
fall under the existing banner rule, one figure under the existing white-space rule. The 46 pages
that already used the geometric backend gave the same crops.

The running-header rule was added after that and measured on the same 120: 11 crops lose the page
header and the empty space beside it, each looked at, no part of a figure lost.

- [ ] Archive on release
