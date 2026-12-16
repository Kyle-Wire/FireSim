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
