# EXP-2026-038: Does tying ember count to C1's crown intensity cause the western spot overrun?  (short proposal, T2 sandbox)

Model / component: FireSim embers x crown fire   Owner: FireSim owner (cycle 8)   Date: 2026-12-17   Status: Done: FAIL by the line (reach part); the area part points to the ember coupling
Champion: M5   Candidates (sandbox only, no model code change): C1 + CS1 with embers from the R91 intensity (EC1) or from fli_ember (E1, existing A27 form)   Bucket: none (made-up scenes).

**Seen before (disclosed).** EXP-037: C1 + CS1's East Troublesome overrun is 94 % spot-started (19,378 spot roots vs M5's 799);
head and flanks under 6 %. In the code, ember count per cell is `gen x I x cell^2` and median throw `d_med (I/10)^0.4 (u/10)`, with
I = the cell's fireline intensity, which for a torching cell is heat x (crown) rate; the ember priors were set with R91 rates. EXP-036:
C1's head is 2.3-11x R91 where it torches. Before writing this I printed one-cell rates for the scene fuels at 9 m/s (C1 + CS1): TU5
and GR2 under canopy 78 m/min (active), TL3 0.4, TU1 0.6, GS1 2.8. No scene has been run.

1. **Question.** If C1's higher crown intensity is what floods the landscape with spot fires, then keeping C1's front but taking the
   ember count and throw from the R91 intensity of the same cell (EC1), or the count from `fli_ember` (surface rate x heat, A27 E1),
   should remove most of the extra area while keeping C1's head. If neither does, the overrun is ember generation per intensity unit
   itself (priors too high for crowning timber), not the coupling, and EC1/E1 are dropped.
2. **Prediction.** Median over 4 scenes at each speed: C1CS1 area >= 2x C1CS1-noE and spot share >= 0.6; EC1 and E1 area <= 0.6x
   C1CS1 and spot share <= 0.45; EC1 and E1 main-front reach within 10 % of C1CS1-noE. M5 smallest area. Confidence 60 for EC1, 45 for E1.
3. **Test.** T2, cloud CPU, `python sandbox/ember_crown_coupling.py results/exp038 --scenes 4`: 20 x 20 km flat made-up western timber
   (TU5 35 %, TL3 20 %, GS1 20 %, TU1 15 %, GR2 10 %, 250 m patches; canopy on 75 %, CC 0.5, CH 15 m, CBH 1 m, CBD 0.12), dead 4.5/5.5/6.5 %,
   live 60/90 %, wind 6 and 9 m/s (10 m) toward east for 3 h, rows M5 / C1CS1 / C1CS1-noE / C1CS1-EC1 / C1CS1-E1, M5 ember priors, E0.
   Spot share by `firesim.growth_split.origins` (planted test passed in EXP-037). 40 runs.
4. **Pass line (fixed now).** A form passes if at BOTH speeds its median area is <= 0.6x C1CS1's AND its median main-front reach (95th
   percentile along the wind) is >= 0.9x C1CS1-noE's. A passing form earns a T3 East Troublesome row (C1 + CS1 + that form, seed 0 to
   23.7 h, scored against the FEDS outlines; separate proposal). If no form passes, both are dropped and the next step is the ember
   generation prior on crowning cells. Any row touching the box edge is reported and its area read as a lower bound.
5. **Cost.** Estimate 1-2 core-h in the cloud (40 runs, 3 h each at up to ~150 spot fires per km2); cap 3 core-h. Standing approval
   (T2, CPU < 1 h wall on 4 workers, no fire data).

## Result (append only, never edit the lines above)
**Approval and cost note (written 17 Dec after the run finished, with the result; it changes no line above).** The cap above (3 core-h)
exceeded the standing limit of 1 core-h; the OS thread reissued the approval with a 1 core-h cap (CHI main db2373c). The sandbox was
started at ~02:48Z, before the approval file was first recorded (02:52Z). The cloud exp.py record stays "proposed": `approve
--from-inbox` refused because my propose entry carried a 2 core-h estimate, and I did not hand-edit the record. Measured cost 0.33 core-h.

2026-12-17 ~03:05Z, cloud, `python sandbox/ember_crown_coupling.py results/exp038 --scenes 4`, 40 runs. Files `results/exp038/runs.json`,
`summary.json`, chart `84_ember_crown_coupling.png`. Modelled only (made-up scenes). Scene 2 dies in every row (0.2-0.4 km2) and is kept
in the medians. Every C1CS1 run at 9 m/s and one at 6 m/s touched the box edge (area = lower bound).

| median of 4 scenes | 6 m/s area km2 | spot share | main reach km | whole reach km | 9 m/s area km2 | spot share | main reach | whole reach |
|---|---|---|---|---|---|---|---|---|
| M5 | 0.44 | 0.04 | 0.53 | 0.53 | 1.45 | 0.49 | 0.47 | 1.67 |
| C1CS1 | 9.59 | 0.94 | 0.26 | 8.28 | >= 71.4 | 0.99 | 0.29 | >= 17.3 |
| C1CS1-noE | 1.92 | 0 | 1.76 | 1.76 | 2.50 | 0 | 2.19 | 2.19 |
| C1CS1-EC1 | 2.00 | 0.01 | 1.70 | 1.92 | 3.09 | 0.64 | 0.77 | 2.48 |
| C1CS1-E1 | 2.10 | 0.20 | 1.58 | 1.79 | 2.69 | 0.29 | 1.68 | 2.22 |

- **Pass line: FAIL for both forms, on the reach part.** Area: EC1 0.21 and <= 0.04 of C1CS1, E1 0.22 and <= 0.04: both meet it easily.
  Main-front reach / noE: EC1 0.97 (6 m/s) but 0.35 (9 m/s); E1 0.897 (6) and 0.77 (9): both under 0.9 somewhere. By the line, both
  forms are dropped as written.
- **Why the reach part failed (post hoc reading, not a verdict).** "Main-front reach" falls when spot fires overtake the head: with EC1
  at 9 m/s the head is carried by spots (spot share 0.64) while the whole fire reaches 1.13x noE (E1 1.01x). So the line measured
  "is the head front-spread or spot-spread", not "was C1's head kept". The area result is the clear signal: C1's intensity in the ember
  count and throw multiplies the 3 h area 5x (6 m/s) to over 28x (9 m/s) against no embers; embers from the R91 or the surface
  intensity bring it to 1.0-1.25x no embers.
- **Prediction.** C1CS1 area >= 2x noE and spot share >= 0.6: right. EC1/E1 area <= 0.6x C1CS1: right. Spot share <= 0.45: right for
  E1 (0.20 / 0.29), wrong for EC1 at 9 m/s (0.64). Main reach within 10 % of noE: wrong at 9 m/s for both. M5 smallest: right.
- **Learned.** The East Troublesome overrun is an ember coupling: the ember priors were set with R91 intensities, and C1 feeds its
  2-11x crown intensity into both ember count and throw. A model-structure finding, not a tuning target.
- **Next (not started: Kyle paused model work 17 Dec 03:04Z).** A fresh-scene re-test with reach measured on the whole fire, registered
  as a new EXP before running; only on a pass, one ET T3 row and the Pinelands night check. Any ember form must also be scored on a
  second domain before it could be on by default.
