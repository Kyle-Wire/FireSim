# EXP-2026-032 result (16 Dec 2026): not decided. C1 + CS1 cannot finish an East Troublesome seed inside the wall cap

Run FIRE-VDWESTER-20261216-0002 on THE-COW, model code c978737 (later commits only add analysis scripts), one thread, DEV. Modelled.

- **C1 + CS1, ET seed 0** (FROZEN M5 + `--crown-rate cruz05 --crown-lb r91c`): **cut by the 115-min wall cap** at simulated hour
  23.9 of 43 (6,906 s). It had burned 1,230 km², an area ratio of **1.44** against the final perimeter, with Jaccard 0.56. That is the
  partial raster scored with the a52 `spread()`; it is a lower bound, because area only grows. It was adding about 55 km² an hour
  (hour 20: 962 km², hour 23: 1,174 km²). At that pace it would pass the 1.6 ceiling (about 1,360 km²) within about 3 simulated hours.
  M5's final is about 380 km² (0.45).
- **Not run:** C1+CS1 seeds 1-3, and the C1 row (seeds 0-3, report only). The runner stops at the first cut.
- **Pass line:** not decided. No row finished, so house bits were not scored. The partial seed points strongly to a fail on the area test.
- **CS1 torching count:** run_fire.py does not log it, so it is not reported.
- **Cost:** 1.92 of 3 core-hours, no GPU.
- **Why it ran out:** at one thread, C1 runs about 4.4 simulated hours for each wall hour on ET, so 43 h needs about 10 wall hours a
  seed. Four seeds in each of two rows would need about 80 core-hours, far over the 3 core-h cap and the 115-min wall cap. M5 seeds
  took 530-1,170 s.

Small files here: run.log, cost.tsv, the cut seed's stdout and result_partial.json, runner.sh. The partial arrival raster stays in
runs/fastloop/EXP032.
