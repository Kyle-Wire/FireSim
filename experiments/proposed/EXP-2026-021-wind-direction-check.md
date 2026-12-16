# EXP-2026-021: is the wrong-side lobe the wind?  (5-line proposal, T0, standing approval 12 Dec)

Model / component: FireSim wind input (HRRR f00)   Owner: FireSim owner (Pinelands cycle 2)   Date: 2026-12-16   Status: Proposed
Bucket DEV only (Jones Road 2025, Wharton 2022). No model run: reads existing inputs, outlines and EXP-018/020 arrival files. CPU < 5 min.

1. **Question.** On both DEV fires the model's second lobe is on the wrong side (EXP-018, EXP-020). Is that because HRRR's wind direction
   at the fire differs from what drove the real fire?
2. **Prediction.** (a) The model's spread bearing (centroid of new burned cells, pass to pass) follows the HRRR 10 m wind at the ignition
   within 20 deg. (b) The observed spread bearing departs from HRRR by more than 30 deg in the hours that built the wrong-side lobe.
   (c) ASOS and HRRR agree within 30 deg on hourly mean direction (so a station blend alone will not fix it). Confidence 45.
3. **Test.** Hourly HRRR 10 m vector-mean direction within 5 km of the ignition; the same for the ASOS stations in each config; observed
   spread bearing = bearing from the burned centroid at one VIIRS pass to the centroid of cells newly added by the next pass (scar cells
   within 375 m of detections, as the scorer); model bearing the same from the C1 + H2 seed 0 arrival times at the same pass times.
   Downwind direction = wind "from" + 180.
4. **Pass line.** "Wind is the lead" if (a) and (b) both hold on both fires. "Not the wind" if the observed bearing is within 30 deg of
   HRRR downwind in every pass interval. Anything else: mixed, stop and report.
5. **Cost.** Under 5 CPU min, no GPU, no TEST/SEALED. Chart: hourly wind roses and the bearing series, observed vs modelled marked.
