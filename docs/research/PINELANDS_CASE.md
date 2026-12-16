# NJ Pinelands fire case (from 16 Dec 2026)

Kyle moved FireSim's regional case to the NJ Pinelands on 16 Dec 2026 (first release wave `northeast-1`; the western
fires stay as validation domain `vd-western-fires`). This file is the task contract, the data inventory and the fire pool.

## Task contract (Company Operating Standard 4.3)

```
Objective / value:     a Pinelands fire case FireSim can be scored on, with true time stamps, from open commercial-use data
Repository + owner:    firesim, fire thread ("Build the NJ Pinelands fire case")
Region + hazard:       coastal-nj (Jones Road, Ocean County) and burlington-nj; camden-nj for P03; hazard fire
Capability moved:      none yet; groundwork for camden-nj.fire (gate B data, gate C science plan)
Scope:                 fire pool + buckets (EXP-011), Jones Road timed outlines from satellites (EXP-012),
                       Jones Road weather input check (EXP-013); next-step proposal for the fuel map
Non-goals:             no FireSim fire run, no change to M5, no TEST/SEALED read, no house-loss claim
Dependencies:          cloud-reachable open data only (below); LANDFIRE/WFIGS/MTBS/NJ GIS wait for THE-COW
Data classes + access: SOURCE (open data, not kept in git), CRITICAL (small tables, charts); TEST/SEALED fires unopened
Deliverables:          pool.json, buckets.json, results/pinelands/*, charts in project files fire-pinelands/
Acceptance criteria:   each EXP's pass line, fixed in its proposal before the data is read
Resource estimate:     < 1 CPU h each, cloud container; < 3 GB scratch; no GPU
Approvals needed:      standing approval (T0, CPU < 1 h, DEV only)
EXP id + run ids:      FireSim/EXP-2026-011..013; run ids not minted (catalog and runs.py live on THE-COW; cloud T0 analyses)
Risks + rollback:      nothing in the model changes; delete the branch
```

## Data inventory (checked from the cloud container, 16 Dec 2026)

| Need | Source | Licence | Reach from cloud |
|---|---|---|---|
| Timed fire detections, 375 m, ~4 passes/day | NOAA NESDIS VIIRS Enterprise active fire (EFIRE-VIIRSI), NOAA-20, S-NPP (`noaa-nesdis-n20-pds`, `-snpp-pds`) | NOAA data, no restrictions | yes |
| Timed fire detections, 2 km, 5 min | GOES-19 ABI L2 FDC CONUS (`noaa-goes19`; GOES-19 is GOES-East from April 2025) | NOAA, no restrictions | yes |
| Burn scar (final outline) and a mid-fire SWIR look | Sentinel-2 L2A COGs tile 18TWK (`sentinel-cogs`), scenes 16, 19, 21, 23, 24, 26, 29 Apr and May 2025 | Copernicus Sentinel data licence: free use incl. commercial, attribution "Contains modified Copernicus Sentinel data 2025" | yes |
| Pre-fire lidar (canopy, shrub, roofs) | USGS 3DEP EPT `NJ_South_Jersey_FEMA_2018` (covers -74.55..-74.03, 39.49..40.17) and `ARRA-NJ_3Counties_2010` | USGS 3DEP, public domain (confirm in the project metadata before use) | yes |
| Weather grid | HRRR (`noaa-hrrr-bdp-pds`) | NOAA, no restrictions | yes |
| Weather stations | NOAA ISD/Global Hourly (`noaa-global-hourly-pds`), NOAA CO-OPS met (Barnegat Light, Atlantic City) | NOAA | yes |
| Buildings | USA Structures (FEMA), Overture | FEMA public; Overture parts ODbL (Kyle's earlier share-alike question) | Overture yes |
| Fuel models (FBFM40, canopy) | LANDFIRE | US government, no licence named (N17) | no: THE-COW |
| Official perimeters | NIFC WFIGS, MTBS, NJ Forest Fire Service / NJGIN | WFIGS/MTBS public; NJ state licence not checked (quarantine until checked, rule 13) | no: THE-COW |

The lesson from Almeda/Marshall stands: the 2018 lidar is seven years before Jones Road, and Pinelands prescribed
burns reset the shrub layer every few years, so lidar shrub height is suspect where a burn happened after 2018.

## What the region can and cannot test

- Houses: Jones Road destroyed one commercial building, outbuildings and vehicles (about 1,320 structures threatened);
  Warren Grove 2007 destroyed 5 homes. There is no house-loss ranking test in the region. The Pinelands case tests
  spread, reach and arrival time near homes, not which houses burn.
- Fires: eight large fires since 2014 (pool.json). With one fixed DEV fire, the draw leaves 3 TEST and 2 SEALED.
  A 3-fire TEST cannot reject a coin-flip model on its own (a "2 of 3" rule passes chance half the time), so the regional
  exam must pool fires or use several timed outlines per fire with the fire as the unit. Widening the pool with fires of
  300-1,000 acres from news and state lists (not from detections) is the next amendment, before any TEST look.
- Terrain is flat, so valley wind (WS-1) is a western-fire item; the Pinelands wind questions are sea breeze and gusts.
