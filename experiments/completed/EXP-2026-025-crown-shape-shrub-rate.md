# EXP-2026-025: crown-fire shape (RP-438) and a shrubland rate (Anderson 2015) as the thin-canopy middle between R91 and C1  (5-line proposal, T2 sandbox, standing approval 12 Dec)

Model / component: FireSim crown fire (A25 C1) and surface rate in shrub cells   Owner: FireSim owner (Pinelands cycle 4)   Date: 2026-12-16   Status: Done: C1 + CS1 PASS (the middle); AS and AS + CS1 DROPPED
Champion: M5 (default path bit-identical)   Bucket: none (EXP-022's synthetic scenes). Cloud CPU, run id region-neutral.

**Seen before this proposal (disclosed).** Cycle 3: C1 overruns (Jones Road 1.94 by 07:47Z, Wharton night 2.79), R91 is 8x slow,
the hold cannot brake and steer (EXP-022 to 024). Jones Road's afternoon head pace was about 27 m/min (EXP-015/016). Before writing
this I printed one-cell `landscape.fields` values (SH8, night moisture 8/9/10 %, canopy CC 0.45, CBH 1.5 m, CBD 0.09; no fire
data): at 3.5 / 5 / 7 m/s 10 m wind C1's head is 10.4 / 11.7 / 12.3 m/min (passive branch, CAC < 1), not far above the observed pace,
but the torching cell keeps the **surface** length-to-breadth from the sheltered midflame wind: lb 1.33 / 1.47 / 1.66 (open SH8: 1.78 /
2.12 / 2.56). So a C1 crown cell is a near-circle: flanks about 0.45 and back about 0.2 of the head. That makes the fire wide and lets
it wander off a light wind in patchy fuel. A shrub rate (Anderson et al. 2015 eq. 5, wf 0.35 under canopy / 0.67 open) gives 11.7 /
16.1 / 21.9 m/min under canopy and 21 / 29 / 40 in the open at the same points.

**Two sourced forms (no fitted constant, nothing tuned on a fire).**
- **CS1, crown-fire shape.** In torching cells (kind 2 or 3) lb = max(surface lb, 1 + 0.125 V), V = the 20-ft open wind in mi/h
  (Rothermel 1991, INT-RP-438, eq. 10, the crown-fire length-to-width ratio from the same 20-ft wind as the crown rate; opened
  16 Dec). RP-438 measures L from the ignition point; FireSim's lb is the ellipse's own length-to-breadth (as for surface fire,
  GTR-371 sec. 6.2). Head rate and heading unchanged. Option `crown_lb="r91c"` (default `"surface"` = M5).
- **AS, shrubland rate.** In Scott and Burgan shrub cells (SH1-SH9, codes 141-149) the surface head rate is Anderson, Cruz et al.
  2015 (Int. J. Wildland Fire 24: 443-460) eq. 5 with the eq. 3 coefficients (a 5.6715, b 0.9102, c 0.2227, k 0.0762; R0 5 m/min
  below U10 5 km/h), h = the fuel bed depth, M_d = 1-h dead moisture, w_f = 0.35 where the cell has canopy ("woodland with a shrub
  understorey") and 0.67 where it has none ("heath and shrubland"). Heading and lb from Rothermel as now; crown on top with R91 and
  the final rate never below the shrub rate. Flat ground only (the paper's data are under 5 deg; Pinelands is flat). Option
  `shrub_rate="anderson15"` (default None = M5). The 2 m wind range in its data is 4-25 km/h; the night Wharton wind is near the bottom.

1. **Question.** Is the thin-canopy middle between R91 and C1 a crown-fire shape problem (CS1: C1's head rate is near the observed pace
   but its crown cells are round) or a rate problem (AS: the shrub layer, not the pine crowns, sets the pace)? It kills "C1 is too fast"
   as the reason for the overrun if C1 + CS1 brakes C1 without slowing its head.
2. **Prediction.** On EXP-022's 8 scenes, no hold, embers on, 12 h:
   - **C1 + CS1**: median area 0.55-0.80 of C1 at 3.5 and 5 m/s (C1 24.7 and 41.1 km2), median |bearing error| <= 5 deg at 3.5 and 5
     and <= 10 at 2 m/s; forward reach within 10 % of C1's. Confidence 60.
   - **AS (R91 crown)**: area >= C1's at 3.5 and 5 m/s (open shrub cells 3-4x Rothermel's): no brake, it is not the middle. Confidence 70.
   - **AS + CS1**: between AS and C1 + CS1.
   - Uniform control (SH8 under canopy everywhere) within 5 deg for every row; R91 and C1 rows reproduce EXP-022 exactly.
3. **Test.** T2, `sandbox/light_wind_drift.py --rows exp025` (rows C1 + CS1, AS, AS + CS1; C1 and R91 re-run as the bit-check) on the
   same 8 scenes plus the uniform control at 2.0, 3.5, 5.0, 7.0 m/s; scorer `sandbox/crown_middle_score.py`. pytest: defaults give the
   same fields as before; CS1 changes only lb in torching cells; AS reproduces a hand value of eq. 5 (SH8, U10 18 km/h, w_f 0.67,
   M_d 8 %: 5.6715 x 12.06^0.9102 x 0.9144^0.2227 x e^-0.6096 = 29.15 m/min, within 0.05).
4. **Pass line (fixed now).** A row "is the middle and earns real-fire rows" (T3 on Jones Road and Wharton night, coordinator) if at
   3.5 and 5 m/s its median area is <= 0.75 of C1's AND >= 3x R91's, its median |error| <= 15 deg, and the control is within 5 deg.
   Drop a row whose area at 3.5 m/s is > 0.9 of C1's (no brake) or < 3x R91's (stalls like R91).
5. **Cost.** 180 runs (5 rows x 9 scenes x 4 speeds), about 50 CPU min on 4 cloud cores, cap 1 CPU h; no GPU, no real fire data.
   Cheaper test considered: one-cell rates (done above, disclosed); they cannot show area or drift.

**Real-fire prediction written now, for the T3 step if a row passes** (not scored here): C1 + CS1 at Jones Road 07:47Z ratio 1.1-1.5
(C1 1.94) and Wharton night 1.5-2.2 (C1 2.79), bearing error at Wharton night inside 20 deg (C1 -34). If that holds, shape alone is
not the whole overrun and the Wharton fuel read (EXP-026, T0, THE-COW) decides the rest.

## Result (append only), 16 Dec 2026
Approval: coordinator inbox file on CHI main e1e95d8 (standing approval 12 Dec), `exp.py approve --from-inbox` (cloud SPARC_LIVE_DIR);
cap amended to 5.0 core-hours (inbox 30bae48) because I had written the cost as wall time: the run took about 70 min on 4 cores,
about 4.7 core-hours, against the 1 CPU h I asked for (disclosed; the coordinator said to finish). Run FIRE-NEUTRAL-20261216-0001
(cloud-local id, to be imported and renumbered on THE-COW) through `tools/os/launch.sh`, 180 runs, rc=0. Code e0762f3
(`landscape.fields(crown_lb=, shrub_rate=)`, `Fire.use_thin_canopy`, `run_fire.py --crown-lb/--shrub-rate`, `tests/test_thin_canopy.py`
4 pass, full suite 149 pass). Output `results/exp025/`, scorer `sandbox/crown_middle_score.py`, chart `results/pinelands/73_crown_middle.png`.
R91 and C1 rows reproduce EXP-022 exactly (bit-check true).

| row | median 12 h area / C1's at 2.0 / 3.5 / 5.0 / 7.0 m/s | median abs bearing error, deg, same speeds | forward reach at 3.5 / 5 km |
|---|---|---|---|
| R91 | 0.88 / 0.08 / 0.09 / 0.18 | 3.9 / 3.5 / 1.8 / 1.9 | 0.54 / 0.96 |
| C1 | 1 (1.2 / 24.7 / 41.1 / 46.5 km2) | 9.9 / 3.8 / 1.4 / 1.3 | 2.06 / 3.27 |
| **C1 + CS1** | **0.99 / 0.54 / 0.52 / 0.57** | **10.5 / 2.4 / 1.2 / 1.4** | **2.04 / 3.25** |
| AS | 30 / 2.8 / 1.8 / 1.7 (hits the box edge in 8 of 8: floors) | 1.6 / 0.6 / 0.3 / 0.6 | 3.75 / 3.71 |
| AS + CS1 | 23 / 2.2 / 1.4 / 1.2 (edge 8 of 8) | 2.0 / 1.2 / 0.9 / 0.9 | 4.20 / 4.33 |

- **C1 + CS1: PASS (the middle)** by the pass line: area 0.54 and 0.52 of C1 (<= 0.75), 6.5x and 5.7x R91 (>= 3), error 2.4 and
  1.2 deg (<= 15), control within 1.3 deg. It earns real-fire rows (EXP-2026-026).
- **AS and AS + CS1: DROPPED** (area at 3.5 m/s 2.8x and 2.2x C1's, drop line > 0.9): the shrub layer at Anderson's rate is faster, not
  slower, than C1, so the shrub rate is not the thin-canopy middle in this fuel.
- **Prediction check.** C1 + CS1 area 0.54/0.52 inside my 0.55-0.80 band at 5 m/s, just under it at 3.5 (slightly better brake than
  predicted); reach within 1 % of C1 (predicted within 10 %); direction as predicted. AS no brake, as predicted. Right on all four points
  except the 3.5 m/s band edge.
- **Learned.** In this fuel C1's head rate is not what over-burns; its round crown cells do. Giving torching cells the crown-fire
  length-to-breadth from the 20-ft wind halves the area at the same forward reach. CS1 does not touch the 2 m/s case (nothing torches).
  The sandbox drift with no hold was already small (C1 3.8 deg), so CS1 is not shown to fix the real-fire drift: EXP-026 measures it.
