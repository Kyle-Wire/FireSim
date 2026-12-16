# EXP-2026-016: can M5's crown fire reach the Jones Road pace, and what stops it going active  (short proposal, T2)

Model / component: FireSim crown fire (M5, unchanged; `firesim/crown.py`)   Owner (thread): FireSim owner (Pinelands cycle)   Date: 2026-12-16   Status: Proposed
Champion commit: M5   Candidate: none (sandbox). Region coastal-nj, hazard fire, bucket DEV (Jones Road inputs only).

1. **Question.** EXP-015: M5 never makes an active crown fire on Jones Road (0 % of outline cells in every hour, passive up to 59 %), and its
   90th-percentile head rate is 10-12 m/min in the afternoon. The real fire went about 10.7 km east by roughly 22:45Z (it crossed Route 9 near
   6:45 PM EDT, EXP-012), a mean head pace of about 27 m/min over 6.5 h. Is the block the active-crown threshold (3.0 / CBD with LANDFIRE's CBD),
   or would even M5's active crown rate (Rothermel 1991) be too slow at the observed wind?
2. **Prediction.** M5's active crown rate at the afternoon 20-ft wind (about 3.5-4 m/s median, 5 m/s high) is 8-16 m/min, under 20 m/min, and the
   crowning index at the outline's median CBD (0.09 kg/m3) is above 8 m/s. So even an active crown fire would be too slow: the gap is in the
   wind or the crown-rate physics, not only the threshold.
3. **Test.** T2 sandbox on the EXP-014 inputs, `scripts/pine_crown.py` (written after this file is pushed): hours 0-9, M5 moisture (stations)
   and HRRR moisture; 20-ft wind = median and 90th percentile of M5's own wind on the burnable 07:47Z outline cells, and the station mean wind
   (EXP-013, 10 m divided by 1.15); `crown.active_rate` and `crown.crowning_index` at CBD 0.05, 0.09 (median), 0.15, 0.20. No fire run.
4. **Pass line.** "Threshold is the block" if, for hours 0-6, the active rate at the 90th-percentile wind is >= 20 m/min while it is under
   3.0 / 0.09 = 33 m/min: then the next step is the canopy inputs (LANDFIRE CBD/CBH for pitch pine against open measurements and the
   2018 lidar). Otherwise ("rate is the block"), the shortfall goes through the compressor (gridzip-lab, crown and wind terms) before any tuning.
5. **Cost.** Seconds of CPU. Standing approval 12 Dec (T0-T2, CPU < 1 h, DEV).

## Result (append only, never edit the lines above)
2026-12-16, script fcde657 (after the proposal 08c4b8f), seconds of CPU. `results/pinelands/exp016_result.json`,
chart `results/pinelands/61_jones_road_crown.png`.

- **M5's active crown rate (Rothermel 1991, 3.34 x FM10 at 0.4 x the 20-ft wind)** at the 90th-percentile wind on the outline, hours 0-6:
  6.3, 6.7, 6.1, 7.0, 6.8, 5.9, 4.2 m/min (station moisture); HRRR moisture changes it under 10 %. At the station mean wind (3.9 m/s at 20 ft): 5.5-6.3.
- **Crowning index** (20-ft wind needed to go active): 13.6-14.9 m/s at CBD 0.09, 9.4-10.3 at 0.15, 7.6-8.4 at 0.20, 20.6-22.7 at 0.05.
  The wind was 2.3-4.2 m/s (90th percentile).
- **Verdict: "rate is the block"** (line: active rate >= 20 m/min in hours 0-6). Even if every cell went active, M5's crown rate would be
  4-6 times slower than the observed mean pace (27 m/min) and slower than its own SH8 surface rate. The prediction (8-16 m/min, crowning
  index above 8 m/s) was right on the index and too high on the rate.
- **Learned.** The threshold (CBD) is not what holds M5 back on Jones Road: the Rothermel 1991 crown rate is far too slow at Pinelands
  winds, and so is the SH8 surface rate. M5 already carries the Cruz, Alexander and Wakimoto 2005 crown rate as setting C1 (PROTOCOL-FIRE A25,
  not kept: East Troublesome ran at the right pace for 12 h, then overran, almost all torching cell-hours outside Cruz's fitted range,
  1-h moisture under 7 % and CBD under 0.12). Jones Road's CBD (0.09) is under that range too. Next: EXP-2026-017 (proposed, T3, needs the
  coordinator): C1 on Jones Road, with its fitted-range share reported, and the compressor read of the crown and surface terms first.
