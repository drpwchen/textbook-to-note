# Tasks — figure-single-raster-pages

- [x] `_text_outside_rasters()` in `_select_backend()` → A page with its own text is not treated as a scan
- [x] `_body_text_in_crop()` after the scanned backend's QC → Body text is not returned as a figure
- [x] `_drop_rasters_beyond_text()` → A picture beyond a body paragraph belongs to something else
- [x] `PAGE_MARGIN_BAND` in the label step → A running header is not part of a figure
- [x] Refusal when a body paragraph lies between the caption and the nearest raster → A picture behind a body paragraph is not the caption's figure
- [x] `figures/test_contract.py`: a check per scenario

## Measurement

Bundled sample, all 19 figures, every crop looked at: 11 right before, 19 right after (Fig 1.1 also
holds the chapter title above it).

Three whole open textbooks (OpenStax Pharmacology, Anatomy and Physiology 2e, Astronomy 2e; 3,000+
pages), 40 figure captions sampled from each, old and new crops looked at side by side:

| | before | after |
|---|---|---|
| crop changed | – | 73 of 120 |
| returned as `pass` but holds body text | 40 | 1 |
| returned as `pass` but part of the figure is missing | 15 | 0 |
| refused | 3 | 4 |

The 4 refusals: one page holds no picture (the "caption" is a sentence), two chapter-opening photos
fall under the existing banner rule, one figure under the existing white-space rule. The 46 pages
that already used the geometric backend gave the same crops.

The running-header rule was added after that and measured on the same 120: 11 crops lose the page
header and the empty space beside it, each looked at, no part of a figure lost.

The one body-text crop is Pharmacology p. 305, "Figure 10.3": the page has no picture, a sentence
that begins with "Figure 10.3" is taken for the caption, and the body-paragraph check misses it
because the crop holds less than half of each text block. The release before this change returns the
same crop. An earlier version of this table said 0. Not fixed here.

Re-measured after the refusal for a picture behind a body paragraph was added, the same 120 on the
whole books, before and after that change, all looked at side by side: 0 crops differ (pixel
comparison), 116 `pass`, 4 refused. Rarity of the refused layout in other books is not measured.

Re-measured after `LEFT_OUT_PANEL_MIN` (0.5) was added, the same 120 on the whole books, before and
after: 0 crops differ (pixel comparison), 116 `pass`, 4 not `pass` (3 `fail`, 1 `escalate`), so there
was no changed crop to look at. The refusal is shown on synthetic pages only (`figures/test_contract.py`);
how often the layout occurs in other books is not measured.

Re-measured after the summed-area condition was added (left-out rasters together against all kept,
for a panel stored in strips), the same 120 on the whole books, before and after: 0 crops differ
(pixel comparison of the 116 `pass`; the other 4 have the same status), so there was no changed crop
to look at. The layout is shown on synthetic pages only.

- [x] `LEFT_OUT_PANEL_MIN` → Half of a two-part figure is not returned
- [ ] Archive on release
