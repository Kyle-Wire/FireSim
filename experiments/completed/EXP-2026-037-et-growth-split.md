# EXP-2026-037: Where does C1 + CS1's East Troublesome overrun come from: head, flanks or spot fires?  (short proposal, T0)

Model / component: FireSim crown fire and embers (diagnostic only, no model change)   Owner: FireSim owner (cycle 8, thread "Find why fire overruns East Troublesome")   Date: 2026-12-17   Status: Done: SPOT-LED (spot-started 94 % of the overrun outside the 23.7 h outline; head and flanks dropped as levers)
Champion commit: M5 (`claude/project-thread-duioh2`)   Candidate: the saved EXP-032 C1 + CS1 run (code c978737)   Bucket: DEV (ET, spent fast-loop fire).

**Seen before (disclosed).** EXP-032's partial seed 0 (C1 + CS1, cut at h23.9): area 123 km2 at h0 (start outline), 1,174 km2 at h23;
against NASA FEDS 1.08 / Jaccard 0.63 at h12.3 and 1.68 / 0.52 at h23.7 (`results/fastloop/EXP032/C1CS1_seed0_result_partial.json`,
read 17 Dec before writing this). So the overrun builds after hour 12: the real fire added 146 km2 from h12.3 to h23.7, the model 593.
The same file logs 54,696 spot fires by h23.9, and new spot fires per new km2 rose from 17-25 (h6-h12) to 35-62 (h13-h17, h19-h23).
HRRR box wind those hours: 5-8 m/s mean, gusts to 20 m/s, RH 20-26 %. EXP-036: C1's head rate agrees with the observed 10 % wind
rule (1.22), so the head rate is not the suspect. I have not opened either arrival grid.

1. **Question.** Is the area C1 + CS1 burns outside the observed 23.7 h outline mostly (a) spot-started area (ground some ember-lit
   spot reached before the main front), (b) the main front's flanks and back (crown cells spreading sideways), or (c) the main front's
   head? (a) points at embers (ember counts scale with C1's higher intensity), (b) at crown-cell shape and flank rate, (c) back at
   the head rate after all. Whichever is under 20 % is ruled out as the main lever for this fire.
2. **Prediction.** Of C1 + CS1's outside area at 23.7 h: spot-started >= 50 %, main-front flank + back 20-40 %, head < 20 %. M5 seed 0
   at the same hour has far less area and a spot-started share under 30 %. Most of the outside area lit after hour 12.3. Confidence 55.
3. **Test.** T0, no new fire run. `firesim/growth_split.py` (steepest-descent origins on the arrival grid, spread angle vs the model's
   own heading field) via `scripts/exp037_growth_split.py`, on THE-COW: the saved `arrival_seed0_partial.npz` of EXP-032 C1 + CS1 and
   EXP-030's off-switch M5 seed 0 (`M5chk/seed0/arrival_seed0.npz`, identical to the saved fast-loop M5 seed 0), both cut at 23.68 h.
   Heading per hour from `Fire.coarse` with the FROZEN M5 inputs (HRRR, ADS fuels, roads 0; heading does not depend on the crown
   rate). Split by outside/inside the FEDS 23.68 h outline, by lit before/after 12.32 h, and spot area by jump distance (< 150 m,
   150-1,000 m, > 1 km). Method first checked on planted answers in the cloud (`sandbox/growth_split_planted.py`: spot-started IoU >= 0.90
   and area within 10 % on uniform and patchy scenes, < 1 % false spot area with no spots, circle 25/50/25 % head/flank/back, heading
   side right for east and north). If the planted test fails, no fire is read.
4. **Pass line (fixed now).** The class holding >= 50 % of C1 + CS1's outside area "leads"; if none reaches 50 %, MIXED and the top two
   are named. Spot-led -> next is an ember sandbox (C1 + CS1 with embers off and with M5-intensity embers in a western scene). Flank-led ->
   a crown-cell flank sandbox. Head-led -> revisit EXP-036. A class under 20 % is dropped as a lever for ET.
5. **Cost.** Under 0.1 core-h on THE-COW (reads two grids, 24 heading fields), seconds in the cloud for the planted test. Standing
   approval (T0, CPU < 1 h, DEV, proposal and prediction pushed first).

## Result (append only, never edit the lines above)
2026-12-17, run FIRE-VDWESTER-20261217-0002 on THE-COW (57 s, 1 thread, 0.02 of 0.1 core-h; approval CHI main f09eb60), code at e59b907
(analysis only; model code c978737 made both grids). Files `results/fastloop/EXP037/` (result json, maps npz, chart 83). Planted test
first, cloud: spot-started IoU 0.999 (uniform) and 0.995 (patchy), area 1.001 / 1.005, false spot area 0 with no spots, circle 25/50/25 %,
heading side right east and north: PASS (`results/exp037/planted.json`). Modelled, not observed; partial seed 0 only.

| outside the 23.7 h outline (km2) | C1 + CS1 | M5 |
|---|---|---|
| total | 551.8 | 35.0 |
| spot-started (jump < 150 m / 150-1,000 m / > 1 km) | 517.8 (146 / 325 / 47) | 12.2 (2 / 9 / 0.4) |
| main front head / flank / back | 3.8 / 17.8 / 12.4 | 2.3 / 12.8 / 7.7 |
| lit after 12.3 h | 429.8 | 25.4 |

- **Verdict (by the line): SPOT-LED.** Spot-started 0.938 of C1 + CS1's outside area; main flank + back 0.055 and head 0.007 are both
  under 20 %: **dropped as levers for ET**. Inside the outline too, 525 of 665 km2 is spot-started: in this run the main front hardly
  moves after hour 0 (head 8.7 km2 in all) and the fire travels by spot fires. 19,378 spot roots (M5 799); most jumps 150-1,000 m.
  Inside spot basins the spread is mostly sideways (spot flank 326 of 518 km2 outside): many spots, each widening.
- **Prediction.** Spot-led >= 50 %: right (94 %). Flank + back 20-40 %: wrong (5.5 %). Head < 20 %: right. M5 spot share < 30 % of its
  outside area: wrong (35 %, but on 35 km2). Most outside area after 12.3 h: right (78 %).
- **Learned.** C1's crown rate multiplies the fireline intensity that sets ember count (`lam = gen x I x cell^2`) and throw distance
  (`(I/10)^a_i`); the ember priors were set with R91 intensities. So on a crowning western fire C1 floods the landscape with spot
  fires; its head rate is fine (EXP-036). The suspect is the ember coupling to the crown rate, not the crown rate itself.
- **Next.** EXP-038 (T2 sandbox, cloud): C1 + CS1 with the ember count and throw taken from the R91 intensity (front keeps C1), against
  C1 + CS1, C1 + CS1 with no embers, and M5, in a western timber scene at ET-like wind.
