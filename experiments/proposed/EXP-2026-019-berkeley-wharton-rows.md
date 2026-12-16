# EXP-2026-019: M5, C1 and C1 + H2 rows on Berkeley 2014 and Wharton 2022 (the other DEV Pinelands fires)  (short proposal, T0 + T3)

Model / component: FireSim spread (M5; switches C1, H2)   Owner (thread): FireSim owner (Pinelands cycle)   Date: 2026-12-16   Status: Proposed (needs the coordinator: T3)
Champion commit: M5   Candidates: C1, C1 + H2 (existing switches). Region coastal-nj / burlington-nj, hazard fire, bucket DEV.

1. **Question.** On Jones Road, R91 is about 8x short and C1 + H2 gets the size right but not the shape (EXP-014, 017, 018). Does the same
   order hold on the other two DEV fires, so that a crown-rate proposal (blend or calibrated) can rest on three fires, not one?
2. **Prediction.** On both fires: M5 area ratio under 0.4 at the first night pass; C1 over 1.5 by the end; C1 + H2 between 0.6 and 2.0.
   If either fire breaks that order, the Jones Road reading is that fire's weather, not the crown rate.
3. **Test.** T0 first (standing approval): observed outlines for Berkeley 2014 and Wharton 2022 by EXP-012's method (Sentinel-2 or
   Landsat dNBR scar plus VIIRS 375 m passes; Landsat 8 for 2014 if Sentinel-2 is missing), with their own pass lines (scar 0.7-1.3 of the
   reported acres; 90 % of detections on or within 400 m of it), fixed in an amendment before any scar is read. Then inputs by
   `scripts/pine_inputs.py` (LANDFIRE version before each fire), then T3: three rows each, seeds 0-2, run ids from `tools/os`, scored as EXP-014.
4. **Pass line.** "C1 + H2 is the Pinelands lead" if on at least 2 of the 3 DEV fires the scored night outline has Jaccard >= 0.45 and area
   ratio 0.6-1.6, and the final ratio is <= 2.0. Otherwise no crown-rate change is proposed from the Pinelands until the pool grows (EXP-011 A1).
5. **Cost.** T0 outlines about 1 h CPU (scene search and scar); T3 runs about 40 CPU min for both fires. No GPU, no TEST/SEALED fire.

## Result (append only, never edit the lines above)
