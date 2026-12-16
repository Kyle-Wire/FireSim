# EXP-2026-018: the held edge from the start (H2) with the Cruz crown rate (C1) on Jones Road  (short proposal, T3)

Model / component: FireSim held-edge rule (A22 H2) + crown rate C1   Owner (thread): FireSim owner (Pinelands cycle)   Date: 2026-12-16   Status: Proposed (needs the coordinator: T3)
Champion commit: M5   Candidate: C1 + H2 (existing switches; off = M5 bit for bit). Region coastal-nj, hazard fire, bucket DEV (Jones Road only).

1. **Question.** EXP-017: with C1 the fire is about 2x too big by 07:47Z and 4.6x by 40 h, and most of the excess is on day 2, when the
   real fire was held. M5's held edge (H3, flame under 2.44 m does not carry fire) only starts at hour 35 here, because the Pinelands run had
   no wind event to end. Does the same rule from the start (H2: `--hold-flame 2.44` without `--hold-after-event`) stop the day-2 overrun
   without killing the first run?
2. **Prediction.** C1 + H2: 07:47Z area ratio 1.1-1.8 and Jaccard 0.40-0.55 (the first run is crown fire, flames far above 2.44 m, so it
   barely changes); final ratio 1.2-2.5 (day 2 is mostly surface fire in shrub). M5 + H2 (R91), run alongside as a control: under 0.15 at 07:47Z.
3. **Test.** T3, DEV, CPU on THE-COW. EXP-017's command with `--hold-after-event` removed (C1 + H2), and EXP-014's with it removed
   (R91 + H2), seeds 0-2 each, new run ids, `tools/os/launch.sh`, scored by `scripts/pine_m5_score.py` unchanged.
4. **Pass line.** C1 + H2 is a Pinelands lead if at 07:47Z (D 375 m) the median Jaccard >= 0.45 and area ratio 0.6-1.6, and the final
   area ratio is <= 2.0. A lead goes to Berkeley 2014 and Wharton 2022 (DEV) next; nothing is kept from one fire. Drop "the hold timing is
   the day-2 problem" if the final ratio stays above 3.0.
5. **Cost.** About 20 CPU min for both (EXP-017 took 16 min). No GPU, no TEST/SEALED fire.

## Result (append only, never edit the lines above)
2026-12-16 03:22-03:55Z, commit 70b60b5. Runs **FIRE-NJC-20261216-0004** (R91 + H2, 4 min) and **FIRE-NJC-20261216-0003** (C1 + H2,
12 min; the first start of 0003 died with no output when its WSL shell closed, and was started again with `setsid`, same command and
run id). Score: `scripts/pine_m5_score.py`, `results/pinelands/exp018_result.json` (C1 + H2), `exp018_r91h2_result.json` (control);
charts `64_jones_road_c1_h2.png`, `63_jones_road_r91_h2.png`.

| Outline | observed km2 | M5 | C1 | **C1 + H2** (ratio / Jaccard) | R91 + H2 |
|---|---|---|---|---|---|
| 07:47Z, D 375 m (scored) | 41.3 | 0.12 / 0.12 | 1.94 / 0.41 | **1.07 / 0.38** | 0.004 / 0.004 |
| 07:47Z, D 750 m (reported only) | 49.6 | 0.10 / 0.10 | 1.61 / 0.50 | 0.89 / 0.45 | 0.003 |
| final scar at 40 h | 55.3 | 0.37 / 0.28 | 4.57 / 0.22 | **1.84 / 0.31** | 0.003 |

- **Verdict: FAIL, narrowly** (line: Jaccard >= 0.45 and ratio 0.6-1.6 at 07:47Z, final <= 2.0). The area passes at both times (1.07, 1.84);
  the Jaccard at 07:47Z (0.38) does not. Not a lead. Not dropped either (drop line: final above 3.0).
- **Prediction:** close but under on all three (07:47Z ratio 1.1-1.8, got 1.07; Jaccard 0.40-0.55, got 0.38; final 1.2-2.5, got 1.84).
  Control (R91 + H2) under 0.15: right; the fire dies at 0.17 km2, because R91 flames rarely pass 2.44 m.
- **Shape.** Right size, wrong place: the model spreads west and south of the ignition and misses the observed north-east lobe. Timing too:
  about 40 km2 by 00:10Z against 13 reported, then flat overnight (held), then a day-2 afternoon run to about 100 km2 that the real fire did not make.
- **Houses.** 325-584 building points lit (real: 1 building); not scored.
- **Learned.** H2 from the start removes most of C1's day-2 overrun, so the late hold was a large part of it. What is left is direction and
  first-evening pace, which one fire cannot separate from its own weather. A blend or calibrated crown rate is worth a proposal only on
  several DEV fires (coordinator, 16 Dec): Berkeley 2014 and Wharton 2022 need M5, C1 and C1 + H2 rows first. Next: EXP-2026-019.
