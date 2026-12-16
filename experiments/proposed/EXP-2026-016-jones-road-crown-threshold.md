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
