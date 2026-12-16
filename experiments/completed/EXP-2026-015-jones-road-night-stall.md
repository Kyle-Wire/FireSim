# EXP-2026-015: why M5 stalls on the Jones Road first night: fuel moisture input or fuel map  (short proposal, T0-T2)

Model / component: FireSim spread inputs (M5, unchanged)   Owner (thread): FireSim owner (Pinelands cycle)   Date: 2026-12-16   Status: Proposed
Champion commit: M5   Candidate: none (diagnosis). Region coastal-nj, hazard fire, bucket DEV (Jones Road only).

1. **Question.** EXP-014 failed by about 8x at 07:47Z: M5 stalls after hour 2, while the real fire made its run at night. Inputs before physics:
   is it (a) the dead fuel moisture (M5 takes it from the stations' humidity, IDW at the ignition; EXP-013 found HRRR 10-25 RH points drier
   at night) or (b) the LANDFIRE LF 2024 fuel models and canopy inside the burned area (crown fire never starts)? Kills "moisture is the lever"
   or "fuels are the lever" for the first Pinelands candidate.
2. **Prediction.** (a) HRRR humidity lowers the night 1-h moisture by 3-5 points and raises the night head-fire rate 1.5-2.5x: not enough
   alone. (b) Inside the 07:47Z outline, most cells are timber-litter or timber-understory models (TL/TU) with little or no active crown fire
   at M5's wind, so the fuel map (pitch pine and scrub oak as LANDFIRE codes them) is the larger lever.
3. **Test.** T0 + T2, DEV, CPU on THE-COW, `scripts/pine_night.py` (written after this file is pushed). On the EXP-014 inputs, no new run:
   - T0 fuel table inside the 07:47Z D375 outline: FBFM40 shares, CC, CH, CBH, CBD medians.
   - T0 moisture table, hours 0-16: station IDW (M5) vs HRRR 2 m T and RH at the ignition, through the same `dead_moisture`.
   - T2 head-fire reach: for hours 0-15, M5's own head rate (`Fire.coarse`, crown on) on the burnable outline cells, median and 90th
     percentile, and the active/passive crown share, under (i) M5 moisture, (ii) HRRR moisture, (iii) (ii) with the outline's fuel cells
     all set to the top-3 code mix's fastest code (a bound, not a candidate). Reach = sum over hours of the 90th-percentile head rate x 60 min.
   - Observed reach: the farthest 07:47Z outline cell from the ignition.
4. **Pass line (which lever goes first).** A lever "explains the stall" if its reach is within 0.5-2x the observed reach at 07:47Z while
   M5's is not. If (ii) does, the first candidate is HRRR humidity for fuel moisture; if only (iii) does, the fuel map goes first
   (LANDFIRE vs 2018 lidar and prescribed-burn history, EXP-016); if none does, the gap is the crown/spotting physics and goes through the
   compressor (gridzip-lab) before any tuning. Drop "moisture first" if (ii) moves reach by under 1.5x.
5. **Cost.** Under 10 CPU min; no new fire run, no GPU, no TEST/SEALED fire. Standing approval 12 Dec (T0-T2, CPU < 1 h, DEV).

## Result (append only, never edit the lines above)
2026-12-16, script added in c9f148a (after the proposal eb05401), THE-COW CPU, about 3 min. `scripts/pine_night.py`,
`results/pinelands/exp015_result.json`, chart `results/pinelands/60_jones_road_night.png`. No new fire run.
One fix before reading the verdict: the script's first lever logic did not match line 4 ("only (iii)"); it was corrected to the
written line and rerun (same numbers, commit 08c4b8f).

- **Fuels inside the 07:47Z outline (41.3 km2).** LANDFIRE LF 2024 codes: SH8 (148, humid-climate shrub, high load) 66 %, GR5 (105) 11 %,
  SH9 (149) 9 %, SH4 (144) 6 %, TL6 (186) 2.5 %. Canopy on 70 % of cells: CC 45 %, CH 11 m, CBH 1.5 m, CBD 0.09 kg/m3 (medians).
  **Prediction (b) was wrong:** the burned ground is shrub under a thin pine canopy, not timber litter.
- **Moisture.** M5's 1-h moisture (stations, IDW at the ignition) runs 6-8 % in the afternoon and climbs to 13-16 % by 04-07Z; HRRR's
  stays 6-11 % (HRRR is 12-25 RH points drier at night, as EXP-013 found). Early on HRRR is the wetter one (12 % at 16:15Z).
- **Head-fire reach bound (90th-percentile M5 head rate x time, 0-15.5 h).** (i) M5 6.71 km, (ii) HRRR moisture 6.70 km, (iii) (ii) with
  all outline cells SH9: 7.39 km. Observed reach (farthest outline cell from the ignition): 10.66 km. The M5 run itself reached 2.5 km.
- **Crown fire.** Active crown share 0.000 in every hour, every variant; passive 13-59 %.
- **Verdict by line 4: no lever shown.** M5's own bound is already 0.63 of the observed reach (inside 0.5-2x), so the measure cannot
  separate the levers: a bad operationalisation (an upper bound that ignores how the solver actually propagates). Read as data:
  **moisture-first is dropped** (HRRR moves the bound by 1.00x, under the 1.5x line); swapping the fuel code moves it 1.10x.
- **Learned.** Neither dead fuel moisture nor the fuel code explains the shortfall. The two real gaps are (1) the head rate itself:
  the fire averaged about 27 m/min to Route 9 (10.7 km by about 22:45Z), against an M5 90th-percentile surface rate of 10-12 m/min and no
  active crown fire; and (2) the run reaches only 2.5 km of that 6.7 km bound. Also: the divergence starts in the afternoon (hours 3-6), not
  only at night. Next: EXP-2026-016, can M5's crown fire reach that pace at all.
