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
