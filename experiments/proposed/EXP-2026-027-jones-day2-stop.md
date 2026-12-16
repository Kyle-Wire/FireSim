# EXP-2026-027: Why did Jones Road stop on day 2? Observed edge, weather and spotting read  (5-line proposal, T0)

Model / component: FireSim day-2 spread (FR-E4/FR-E5 follow-up)   Owner: FireSim owner (Pinelands cycle 5)   Date: 2026-12-16   Status: Proposed
Champion: M5 (no model change)   Candidate: C1 + CS1 (`--crown-rate cruz05 --crown-lb r91c`, EXP-026)   Bucket: DEV (Jones Road 2025, already spent on every row).

**Seen before this proposal (disclosed).** EXP-012 progress: VIIRS outline 4,951 ha at 07:47Z 23 Apr, 5,012 ha by 18:17Z 23 Apr and
5,015 ha at the end (so about 1 % growth after 07:47Z by detections; the Sentinel-2 scar is 5,525 ha). NJFFS acres 11,500 at 11:51Z 23 Apr,
13,250 by evening, 15,000 at 14:20Z 24 Apr (Wikipedia list; containment 30 % at 11:51Z, 50 % at 23Z 23 Apr). EXP-026 Jones run summary:
C1 + CS1 grows 45 km2 at 07:47Z to 173 km2 at 40 h, 3,800-4,400 spot fires and 794-924 building points lit per seed (real: 1 building);
H3 hold starts at hour 35 and the ember cut at hour 35 (both from the HRRR box-wind cut). HRRR RH at the fire centre in the run's weather
table is 25-33 % on 23 Apr daytime (hours 20-30). No observed-edge, road, water or building read has been made.

1. **Question.** The real fire nearly stopped after 07:47Z 23 Apr while every model row keeps running (C1 + CS1 3.8x growth on day 2).
   Which of four causes fits the observed stop: **W** day-2 weather (wind or RH) was weaker than night 1; **B** the day-2 edge sat on
   barriers (Garden State Parkway, Route 9, Route 532, water, wetland, towns) that the model crosses; **S** suppression on open fuel
   (crews and burnouts on free edges); **F** the fuel beyond the edge was different (older burns, wetter ground). This decides the next
   model lever: weather is already in the model, B points to the road rule R1 (A8) and ember landing on non-burnable ground, S to a
   suppression term (not physics), F to the fuel map (THE-COW).
2. **Prediction.** W fails: the day-2 afternoon box wind at the fire (HRRR, 15-22Z 23 Apr) is at least 0.8 of the night-1 mean
   (17Z 22 Apr - 07Z 23 Apr) and the RH minimum is under 35 %. B is the largest share: at least 50 % of the 07:47Z outline's length
   lies within 150 m of a major road (Overture class motorway/trunk/primary/secondary), open water or a built-up area (>= 10 Overture
   buildings per hectare in a 150 m radius); and on the downwind half of the outline (the day-2 mean wind direction +/- 90 deg) at least
   60 %. Day-2 VIIRS detections (after 07:47Z) fall at least 70 % inside the 07:47Z outline (interior burnout and mop-up, not a moving
   head). Confidence 55.
3. **Test.** T0, cloud CPU, no model run. Rebuild the 07:47Z outline and the final scar exactly as `scripts/pine_m5_score.py` does
   (D = 375 m). New `scripts/pine_day2_stop.py`: (a) HRRR f00 at the fire centre 16Z 22 Apr - 08Z 24 Apr with the EXP-013 functions,
   plus the 4 inland ASOS stations; (b) Overture transportation segments and buildings (release used by EXP-014) and Sentinel-2 water
   (B8 NIR < 0.05 on the 9 Apr scene) in the box; (c) the 07:47Z outline edge sampled every 30 m, each edge point labelled
   road / water / built / open, with its bearing from the ignition and whether the scar grew past it after 07:47Z (final scar cells
   within 300 m outward). The edge table is written in the gridzip-lab `physlib/residuals.py` sidecar format (group = 2 km map tile)
   so the compressor gate can read it.
4. **Pass line (fixed now).** "B is a lead" if barrier share >= 50 % of all edge points AND the scar grew past barrier points less
   often than past open points by at least 15 points (tile-grouped bootstrap 90 % interval excluding zero). "W is a lead" if day-2
   afternoon wind < 0.8 of night 1 OR day-2 RH minimum >= 40 %. If neither passes, S is the working hypothesis (free edges stopped
   under drought weather) and the next step is a suppression or burnout read, not physics.
5. **Cost.** Under 0.3 core-hours on the cloud (about 30 HRRR fields with byte ranges, one Overture bbox query). No GPU, no TEST or
   SEALED fire. Run id from `tools/os/runs.py` (coastal-nj).
