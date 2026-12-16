# EXP-2026-030 result (16 Dec 2026): H3o fails the no-harm check on East Troublesome

Run FIRE-VDWESTER-20261216-0001 on THE-COW, FireSim model code = c978737, one thread a run, DEV only. Modelled, not observed.

- **Off-switch check:** ET seed 0 with the frozen M5 command came out identical to the saved fast-loop M5 seed 0: the same
  422,387 cells burned, and house probabilities matched on all 5,648 buildings (max difference 0). See `offswitch.json`.
- **East Troublesome, seeds 0-3, M5 vs M5 + `--hold-op 6`** (scored with fl_score.py's own `one()`, `score_one.py`):

  | | M5 (saved) | H3o |
  |---|---|---|
  | house bits (S1) | 0.8245 | 0.8451 (+0.0206) |
  | house AUC | 0.516 | 0.500 |
  | area ratio at 72 h | 0.447 | 0.362 |
  | Jaccard | 0.382 | 0.327 |
  | seeds alive | 4 of 4 | 4 of 4 |

  H3o line on every seed: "wind-event cut hour 27, operational-period start hour 16". The hold starts 11 h early, as predicted.
- **Pass line:** ET's area ratio stays above the 0.35 floor (0.362), but house bits get worse by 0.021 against the rule's
  0.005. **H3o fails. Drop it**, and score Pinelands day 2 report-only (proposal line 4).
- **Not run:** Almeda (seeds 0-3) and Eaton. Almeda's inputs (`FireSim/data/almeda_2020/`) are missing on THE-COW, and so are
  Marshall's (`data/marshall_2021/`). Neither path appears in the cleanup log. The first Almeda run stopped at once
  (RasterioIOError, LF2016_FBFM40.tif). Almeda cannot change the verdict: the rule fails on ET alone. I skipped Eaton
  (report only) because the H3o decision was already made, so it would add little.
- **Cost:** 1.19 core-hours of 4 (`cost.tsv`). No GPU. No run hit the wall cap or the budget cap.
- fl_score.py `main()` was not used: it needs all three fast-loop fires' inputs.
