# EXP-2026-014: M5 on Jones Road 2025, scored on open satellite outlines (fast-loop row)  (short proposal, T3)

Model / component: FireSim spread (M5, unchanged)   Owner (thread): Build the NJ Pinelands fire case   Date: 2026-12-16   Status: Proposed (needs THE-COW)
Champion commit: M5   Candidate: none (baseline row). Region coastal-nj, hazard fire, bucket DEV.

1. **Question.** How far is the champion from the first regional fire? This is the baseline every Pinelands candidate is scored against. The western lesson was that timber fire does not RUN (East Troublesome 0.29 of the area at 12 h). Does M5 also fail to make the Pinelands night run in pitch pine and scrub oak?
2. **Prediction.**
   - At 07:47Z 23 Apr, M5 area ratio is 0.3-0.7 and Jaccard 0.25-0.45 (under-spread at night).
   - Against the final scar (5,525 ha), the area ratio is 0.5-1.2.
   - The direction of spread is right: the fire runs east, and HRRR passed EXP-013 on direction.
3. **Test.** T3, DEV, CPU on THE-COW. M5 is run as `scripts/run_fire.py` with these inputs:
   - fuels: LANDFIRE FBFM40, CC, CH, CBH and CBD (latest LF release before April 2025; THE-COW fetch, licence N17 as before);
   - terrain: 3DEP 1/3" DEM;
   - weather: HRRR hourly;
   - ignition: 16:15Z, 22 Apr 2025, at the centroid of the 16:56Z VIIRS detections (EXP-012: GOES first fire pixel 16:16Z at 39.821 N, 74.326 W), radius 150 m;
   - run length: 40 h; seeds: 3.

   **Observed outlines, fixed now.** Each outline is the final scar cells within D of the VIIRS detections up to the pass, scored at 18:36Z 22 Apr, 07:47Z 23 Apr and the final scar.
   - D = 375 m (one VIIRS pixel) is the scored outline.
   - D = 750 m is reported only; it was seen in EXP-012's exploratory table.

   Run id from `tools/os/runs.py new --model firesim --region coastal-nj --exp FireSim/EXP-2026-014 --tier T3`, launched with `tools/os/launch.sh`, with a Live log `Fire--<run_id>.log`.
4. **Pass line (to call M5 a usable regional baseline, not a release claim).**
   - At 07:47Z, the median of 3 seeds has Jaccard >= 0.45 and area ratio 0.6-1.6.
   - On a fail, the first Pinelands lever is the night run in pine and shrub fuels: crown fire and fuel moisture.
   - The fuel map is checked before any physics change (inputs before physics: LANDFIRE fuel vs 2018 lidar canopy and shrub layer, prescribed-burn history).
5. **Cost.** Under 1 CPU h for 3 seeds (about 6,000 ha at 30 m). The fuel download is about 1 GB. No GPU and no TEST/SEALED fire.

## Result (append only, never edit the lines above)
