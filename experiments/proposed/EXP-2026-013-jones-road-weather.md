# EXP-2026-013: HRRR wind and humidity against stations during the Jones Road run  (short proposal, T0)

Model / component: FireSim weather input (HRRR)   Owner (thread): Build the NJ Pinelands fire case   Date: 2026-12-16   Status: Proposed
Champion commit: M5 (unchanged)   Candidate: none (input check). Region coastal-nj, hazard fire, bucket DEV. Inputs before physics.

1. **Question.** Is HRRR (M5's wind and humidity source) good enough at Jones Road, on flat coastal-plain ground, to drive the case without a wind fix? At Almeda HRRR ran 10-15 deg clockwise of stations and under-read gusts. If HRRR fails here too, the wind input is the first lever for the region, before any fuel work.
2. **Prediction (written before any data is read).** On flat ground the bias is smaller than at Almeda: hour-matched vector-mean direction within 15 deg at inland stations, mean speed bias within ±25 %, 2 m RH bias within ±10 points; HRRR gusts under station gusts by 15-35 %. A sea-breeze turn at the coast station (Barnegat Light) that HRRR times within 2 h.
3. **Test.** T0, DEV. Window 16Z 22 Apr - 12Z 23 Apr 2025 (the main run). HRRR analysis hours (f00) 10 m wind, 2 m RH, surface gust from `noaa-hrrr-bdp-pds` byte ranges, nearest grid cell, against NOAA Global Hourly stations within ~50 km of the fire (Miller Air Park, Lakehurst, McGuire, Atlantic City and others the station list has; the list is fixed by distance before reading values) and CO-OPS Barnegat Light met. Script `scripts/pine_weather.py`.
4. **Pass line.** HRRR passes if at least 3 of 4 nearest inland stations meet both direction (within 20 deg) and speed (within ±30 %) on hours with station wind >= 2 m/s. Fail = a wind-input proposal comes first for the region.
5. **Cost.** About 0.2-0.4 CPU h, 20 HRRR hours x ~3 small fields by byte range.

## Result (append only, never edit the lines above)
