# EXP-2026-038: Does tying ember count to C1's crown intensity cause the western spot overrun?  (short proposal, T2 sandbox)

Model / component: FireSim embers x crown fire   Owner: FireSim owner (cycle 8)   Date: 2026-12-17   Status: Proposed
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
