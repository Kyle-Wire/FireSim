# EXP-2026-013: HRRR wind and humidity against stations during the Jones Road run  (short proposal, T0)

Model / component: FireSim weather input (HRRR)   Owner (thread): Build the NJ Pinelands fire case   Date: 2026-12-16   Status: Proposed
Champion commit: M5 (unchanged)   Candidate: none (input check). Region coastal-nj, hazard fire, bucket DEV. Inputs before physics.

1. **Question.** Is HRRR (M5's wind and humidity source) good enough at Jones Road, on flat coastal-plain ground, to drive the case without a wind fix? At Almeda HRRR ran 10-15 deg clockwise of stations and under-read gusts. If HRRR fails here too, the wind input is the first lever for the region, before any fuel work.
2. **Prediction (written before any data is read).** On flat ground the bias is smaller than at Almeda: hour-matched vector-mean direction within 15 deg at inland stations, mean speed bias within ±25 %, 2 m RH bias within ±10 points; HRRR gusts under station gusts by 15-35 %. A sea-breeze turn at the coast station (Barnegat Light) that HRRR times within 2 h.
3. **Test.** T0, DEV. Window 16Z 22 Apr - 12Z 23 Apr 2025 (the main run). HRRR analysis hours (f00) 10 m wind, 2 m RH, surface gust from `noaa-hrrr-bdp-pds` byte ranges, nearest grid cell, against NOAA Global Hourly stations within ~50 km of the fire (Miller Air Park, Lakehurst, McGuire, Atlantic City and others the station list has; the list is fixed by distance before reading values) and CO-OPS Barnegat Light met. Script `scripts/pine_weather.py`.
4. **Pass line.** HRRR passes if at least 3 of 4 nearest inland stations meet both direction (within 20 deg) and speed (within ±30 %) on hours with station wind >= 2 m/s. Fail = a wind-input proposal comes first for the region.
5. **Cost.** About 0.2-0.4 CPU h, 20 HRRR hours x ~3 small fields by byte range.

## Result (append only, never edit the lines above)
2026-12-16 02:20-02:22Z. Script `scripts/pine_weather.py`, chart `scripts/pine_weather_chart.py` -> `results/pinelands/58_jones_road_weather.png`
(project files `fire-pinelands/58-jones-road-hrrr-vs-stations.png`), tables `exp013_result.json`, `exp013_hours.csv`.
Stations were fixed by distance before reading: KMJX, KNEL, KWRI, KBLM inland and JCNERR on the coast. KNEL has only 4 usable hours. HRRR U/V are grid-relative (uvRelativeToGrid = 1) and were rotated by sin(38.5)·(lon+97.5).
- **PASS, 4 of 4 inland stations** (the line was 3 of 4). Direction difference (HRRR minus observed, vector mean, hours >= 2 m/s): KMJX -3°, KNEL +4°, KWRI -17°, KBLM -8°. Speed bias: -25 %, -13 %, -4 %, -24 %.
- HRRR runs slow by about a quarter at the two stations nearest the fire.
- **Prediction scorecard.**
  - Direction within 15° was right at 3 of 4 (KWRI 17°).
  - Speed within ±25 % was right at all 4, with two at the edge.
  - RH within ±10 points was right on average (-7, -6, -3, +6). But at night HRRR runs 10-25 points drier than KMJX from 03Z to 08Z, while the fire was still growing.
  - Gusts under by 15-35 % was right: the HRRR/observed ratio was 0.77-0.89.
  - The sea-breeze timing could not be scored. The flow was westerly offshore all afternoon; only the coastal marsh station (JCNERR) shows SW winds that HRRR misses by 44°.
- **Learned.** On flat ground, HRRR is fine for direction (unlike Almeda's 10-15° clockwise lean). It is a little slow and too dry at night.
  - The main run happened under moderate wind (4-7 m/s observed) and 30-45 % RH: a drought-and-fuel fire, not a wind-event fire.
  - Valley wind (WS-1) does not apply here.
  - Next weather item for the region: a night-RH check against the fire's own night growth, after the fuel map.
- Approval: standing approval (T0, CPU < 1 h, DEV only), about 0.2 CPU h.
