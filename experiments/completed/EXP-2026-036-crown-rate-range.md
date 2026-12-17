# EXP-2026-036: Is C1's strong-wind overrun a head-rate extrapolation? Crown head rates by wind and canopy against the 10 % wind rule  (short proposal, T1)

Model / component: FireSim crown fire (R91 = M5, C1 = Cruz 2005, a wind-range form C1w)   Owner: Improve Pinelands fire, cycle 7   Date: 2026-12-17   Status: Done: C1 agrees with the 10 % rule (1.22), C1w does not (0.69): wind-range rate DROPPED
Champion: M5 (no code change; one-cell `landscape.fields` values only)   Bucket: none (no fire data).

**Seen before (disclosed).** EXP-032: C1 + CS1 on East Troublesome cut at h23.9 with area 1.44 and growing (M5 0.45). EXP-017: 26 % of
C1's Jones Road torching cell-hours inside Cruz's fitted range (U10 5-32 km/h, EFFM 7-12 %, CBD 0.12-0.48). Before writing this I printed
one-cell head rates (SH8 and TU5 cells, 1-h moisture 6 %, CBD 0.09-0.20, 20-ft wind 2-20 m/s): C1 is 2.3-11x R91 everywhere it torches,
CBD changes C1 little (exponent 0.19), and at 12-20 m/s C1 gives 85-155 m/min, R91 26-58. The reference was opened 17 Dec: Cruz and
Alexander 2019, Ann. For. Sci. 76:44 (doi 10.1007/s13595-019-0829-8): forward rate about 10 % of the 10-m open wind for high-intensity
fires in shrublands, eucalypt and North American conifer crown fires (n = 118), MAPE 42-54 % when fine dead moisture <= 7.5 %, poor
above that. Limit: its conifer data include Cruz et al. 2005's own fires, so it is not fully independent of C1.

1. **Question.** "A crown rate by wind range" assumes C1's head rate runs away above its fitted wind (32 km/h). If C1's head already sits
   on the 10 % rule at strong wind in dry fuel, that hypothesis dies: East Troublesome's overrun is not the head rate (look at flanks, spotting
   or day length), and no wind-range rate is built. If C1 runs well above the rule there and R91 well below, a range form is worth a sandbox.
2. **Prediction.** In the rule's zone (1-h moisture 4-7 %, U10 30-80 km/h, torching cells): median C1 / rule 0.9-1.3; R91 / rule 0.3-0.6;
   C1w (C1 with U10 held at 32 km/h, never below R91) 0.5-0.8. CBD 0.05-0.30 moves C1 by < 25 %. Confidence 60 that C1 passes.
3. **Test.** T1, cloud, `sandbox/crown_rate_range.py`: one-cell `landscape.fields` (crown_lb r91c, flat) for fuels SH8 (141-149 shrub under pine, Pinelands), TU5 and TU1 (western timber understory), CBH 1.5 m (SH) / 3 m (TU), CC 0.5, CH 12 m,
   CBD 0.05, 0.09, 0.15, 0.20, 0.30; 1-h 4, 5.5, 7 % (10-h +1, 100-h +2, live herb 60 %, woody 90 %); U10 20-80 km/h in 5 km/h steps
   (20-ft = U10 / 1.15). Rule = 0.10 x U10. Torching cells only (kind >= 2). Report-only: Pinelands night (1-h 8 %), outside the rule's zone.
4. **Pass line (fixed now).** A rate form "agrees with the rule" if its median ratio over the zone is 0.74-1.35 (the +/-35 % model standard
   the paper cites, Cruz and Alexander 2013, in log-symmetric form) and its 10-90 % ratio band overlaps 1. If C1 agrees and C1w does not,
   the wind-range idea is dropped. If C1 is above 1.35 and C1w agrees, C1w earns a sandbox (EXP-022 scenes plus a western scene) next cycle.
5. **Cost.** Seconds of CPU. Standing approval (T1, CPU < 1 h, no fire data).

## Result (append only, never edit the lines above)
2026-12-17 ~03:45Z, `python sandbox/crown_rate_range.py results/exp036`, cloud, 2 s CPU. Files `results/exp036/exp036_result.json`,
chart `results/exp036/82_crown_rate_vs_wind_rule.png` (modelled one-cell values against the observed-fire rule).
- **Zone (1-h 4-7 %, U10 30-80 km/h, torching): 325 cells** (SH8 and TU5; TU1 never torches at CBH 3 m, CC 0.5).
- **C1 / rule: median 1.22 (10-90 % 0.85-1.66): AGREES** (line 0.74-1.35). SH8 1.21, TU5 1.23.
- **R91 / rule: 0.35 (0.18-0.43): does not agree** (about 3x slow, as on Jones Road at night).
- **C1w / rule: 0.69 (0.31-1.29): does not agree**; holding the wind at 32 km/h makes the head flat with wind, under the rule above ~45 km/h.
- **Verdict (by the line):** C1 agrees and C1w does not, so **the wind-range rate idea is DROPPED**. C1's head rate is not what runs away on
  a western wind-event fire, as far as an observed-fire rule with ~50 % scatter can say (and the rule's conifer data share fires with C1's fit).
- **Prediction.** C1 0.9-1.3 right (1.22), R91 0.3-0.6 right, C1w 0.5-0.8 right; "CBD moves C1 < 25 %" WRONG: CBD 0.30 vs 0.05 gives 1.41x
  in the zone, through the passive/active switch (CAC = rate x CBD / 3), not the 0.19 exponent. Pinelands night (1-h 8 %, report only):
  C1 12-38 m/min vs rule 33-50 and R91 4-8.
- **Learned.** By canopy density the C1 head moves mostly at the active switch; by wind it tracks the rule. So the East Troublesome overrun
  (EXP-032) should be looked for in how the area grows (flank and back spread of crown cells, spotting, no night slowdown), not the head rate.
- **Next.** T0 on THE-COW's saved EXP-032 partial run (C1 + CS1 ET seed 0, 23.9 h): split its area growth by hour into head-direction reach
  vs flank width and spot-started area, against M5's saved seed 0; no new run. Proposal next cycle.
