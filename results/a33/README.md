# A33: M4 = M3+H3(2.44)+E3+F1 on 8 seeds, against E0

```
python scripts/seed_spread.py ../data results/a33/seed_spread.json marshall_2021=<E0>,<M4> tubbs_2017=... east_troublesome_2020=... camp_2018=...
```

- Runs (results/<fire>/<run>/):
  - marshall_..._H3E3F1_ens8 and et_..._H3E3F1_ens8 each ran in one go.
  - Tubbs and Camp ran slower than in A32, so each was split into seeds 0-3 and 4-7 (`--seed-start`). The two halves were joined into `_ens8` by `scripts/merge_seeds.py`, which checks that both halves ran the same model code, and then rescored. The merge was checked on Marshall: its 8 seeds, split 4 + 4, give exactly its 8-seed A8 and AUC.
- E0 is kept at its recorded seeds.
- Every M4 ensemble score uses all 8 seeds.
- `seed_spread.txt` gives every score with its min, median and max over the seeds, and the rule applied to the ensemble and to each seed alone.
- A single seed's A8 is not comparable with an ensemble's:
  - With one seed, each house and cell gets a probability of 0 or 1 (clipped to 0.005 / 0.995). Each miss therefore costs about 7.6 bits.
  - So single seeds fail the A8 clauses on Camp (8 of 8), Marshall (7 of 8) and Tubbs (3 of 8). Leaving out the A8 clauses, 5 of 8 seeds pass. The other 3 fail on Marshall's first-time overlap: seeds 4, 6 and 7 are more than 0.02 under E0's 0.461.
