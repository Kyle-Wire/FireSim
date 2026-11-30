# A34: E0 on 8 seeds, the no-model baselines, M4 against E0 at equal seeds

- E0 runs (8 seeds, the E0 command line at the current code):
  - Marshall ran as one run.
  - East Troublesome, Tubbs and Camp each ran as seeds 0-3 and 4-7. The two halves were joined by `scripts/merge_seeds.py` and rescored as one 8-seed ensemble.
  - Results are in `results/<fire>/*_E0_ens8/`.
- `baselines.json` / `.txt` (`scripts/baselines.py`): (a) no spread, (b) climatology houses, (c) circle.
  - The circle grows linearly to the observed final area at the end of the run window. Choosing the end of the window is mine; A34 does not say when the circle reaches the final area.
- `seed_spread_m4_e0_ens8.json` / `.txt` (`scripts/seed_spread.py`): M4 at 8 seeds against E0 at 8 seeds, with the per-seed spread of both runs.
- `TABLE.md` (`scripts/a34_table.py`): every score for E0, M4 and the three baselines, side by side.

Read from the table:
- At equal seeds, M4's A8 is worse than E0's on Camp: 2.745 against 2.710. Its building part is 1.400 against 1.354; its area part is better, 1.345 against 1.356.
- On East Troublesome the circle beats both runs: A8 2.715 for the circle, 3.024 for M4, 3.430 for E0. Its ratio at 36.8 h is 0.93 and its overlap 0.427, against M4's 0.51 and 0.407.
- Climatology houses (building part 1.0) beat the model's house part on three fires:

  | Fire | M4 building part | E0 building part |
  |---|---|---|
  | Tubbs | 1.700 | 1.826 |
  | East Troublesome | 1.725 | 1.802 |
  | Camp | 1.400 | 1.354 |

  Only Marshall's M4 beats climatology (0.907).
