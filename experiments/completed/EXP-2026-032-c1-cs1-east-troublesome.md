# EXP-2026-032: Does C1 + CS1 (crown rate + crown shape) hold up on East Troublesome?  (5-line proposal, T3)

Model / component: FireSim crown fire (C1 = Cruz 2005 rate, CS1 = RP-438 crown L/B)   Owner: FireSim owner (cycle 6)   Date: 2026-12-16   Status: Done: NO VERDICT (wall cap); partial seed points to an area overrun
Champion: M5   Candidates: M5 + `--crown-rate cruz05` (C1) and M5 + `--crown-rate cruz05 --crown-lb r91c` (C1 + CS1)   Bucket: DEV (ET, spent fast-loop fire).

**Seen before (disclosed).** EXP-025/026 (CS1 halves C1's area at 3.5-5 m/s, fixes Pinelands night size and drift), A25 (C1 overran
East Troublesome; its ET numbers not reread for this proposal), EXP-030 (ET M5 seeds 0-3: bits 0.8245, AUC 0.516, area 0.447, J 0.382;
H3o failed there). Almeda and Marshall inputs are missing on THE-COW, so ET is the only western fast-loop fire that can run now.

1. **Question.** C1 + CS1 is the Pinelands night candidate. Before it could ever become a champion change it must not break a western
   wind-event fire. On ET, does C1 still overrun, and does CS1 (which only lifts torching cells' length-to-breadth where the surface value
   is lower) change anything under strong wind? If C1 + CS1 fails here, CS1 stays a Pinelands-only candidate and no crown change goes to
   the champion.
2. **Prediction.** C1 raises ET's area well above M5 (ratio > 0.8, Jaccard up) and house bits move by more than 0.005 either way. C1 + CS1
   is within 15 % of C1's area on ET, because at ET's 10-20 m/s the surface L/B already exceeds 1 + 0.125 V in most torching cells.
   Confidence 50 on the CS1 part.
3. **Test.** T3, THE-COW CPU, one thread, model code c978737 (8bc9b72 tip of `claude/project-thread-yugfdn`), DEV. The fast-loop FROZEN M5
   command (`results/fastloop/EXP030/runner.sh`) plus the switch, ET seeds 0-3, two rows; M5 = the saved seeds (EXP-030's off-switch check
   holds at this code). Scored with `results/fastloop/EXP030/score_one.py` (fl_score.py's per-fire `one()`), plus the share of torching
   cell-hours where CS1 changed L/B (logged by the run if available, else not reported).
4. **Pass line (fixed now).** C1 + CS1 "holds on ET" if its house bits are not worse than M5's by more than 0.005 AND its area ratio is
   0.6-1.6. Otherwise CS1 stays Pinelands-only and the crown change is not offered as a champion change. C1's row is reported, not scored.
5. **Cost.** EXP-030's ET seeds took 530-1,170 s at one thread (0.95 core-h for 4); C1 burns more, so budget 2x: cap 3 core-hours for 8
   runs. Above the standing approval (T3), so coordinator approval.

## Result (append only), 16 Dec 2026
Approval CHI main 85a4805, recorded on THE-COW from the inbox. Run FIRE-VDWESTER-20261216-0002, code c978737, one thread. Files
`results/fastloop/EXP032/`. Cost 1.92 of 3 core-hours, no GPU.

- **C1 + CS1, ET seed 0: cut by the 115-minute wall cap at simulated hour 23.9 of 43.** By then 1,230 km2 burned: area ratio 1.44
  against the final perimeter (a lower bound, area only grows), Jaccard 0.56; still adding about 55 km2 an hour (962 km2 at hour 20,
  1,174 at hour 23), so the 1.6 ceiling (about 1,360 km2) would fall within about 3 more simulated hours. M5's final is 0.45.
- **Not run:** seeds 1-3 and the C1 row. House bits not scored (no seed finished). CS1's torching count is not logged by run_fire.py.
- **Pass line: NO VERDICT.** The partial seed points to a fail on area.
- **Prediction.** C1 overrun on ET: right in direction (by hour 24 it is already 3.2x M5's final). CS1 vs C1: not read (no C1 row).
- **Cost of a verdict.** C1 runs about 4.4 simulated hours per wall hour on ET at one thread, so the full 8-run test is about 80
  core-hours. Not proposed: the information gain is low, since even a pass on bits would come with an area at or past the ceiling.
- **Decision (owner, within the proposal's fail branch).** CS1 and C1 stay Pinelands-only candidates behind their options; no crown change
  is offered as a champion change. A crown rate that switches by canopy (CBD) or wind range is the honest next idea, and it needs its
  own sandbox first.
