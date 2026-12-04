# A45 research: why first-day fire size is wrong both ways (4 Dec 2026)

Opened 4 Dec 2026 (web). Quotes are verbatim; numbers relayed second-hand are marked.

| Fire | M5 area ratio | What the record says |
|---|---|---|
| Eaton 2025 | 3.17 | Growth (Cal Fire, relayed by https://en.wikipedia.org/wiki/Eaton_Fire): ~2,227 ac at 6:30 am, over 10,600 ac at 10:36 am 8 Jan, 14,021 ac final. LA County AAR (https://file.lacounty.gov/SDSInter/lac/1192777_AAR_EatonFireSynopsisofFindingsandTimeline.pdf): aircraft grounded 6:45 pm; "90 mph in the Eaton Fire area and 65 mph in Altadena"; wind shift ~3 am; spot fires in west Altadena before the front crossed Lake Ave after 5 am. |
| Palisades 2025 | 0.33 | 2,921 ac at 12:29 am, 11,802 ac at 11:45 am, 15,832 ac at 1:20 pm 8 Jan (Cal Fire via https://en.wikipedia.org/wiki/Palisades_Fire). ERF-LSFIRE (https://egusphere.copernicus.org/preprints/2026/egusphere-2026-5430/egusphere-2026-5430.pdf): level-set Rothermel, LANDFIRE FBFM40, HRRR, no crowning or spotting, final-area bias -4.3 % to -5.9 % when started from an observed perimeter. |
| East Troublesome 2020 | 0.51 | >100,000 ac in a day, beetle mortality 70-90 % (https://en.wikipedia.org/wiki/East_Troublesome_Fire). NCAR WRF-Fire: 2016 LANDFIRE "substantially underpredicted"; 43 % of fuels to dead-tree fuels "improved the burn area forecast by 38%" (https://par.nsf.gov/biblio/10354055). |
| Almeda 2020 | 3.10 (2 of 8 seeds; 6 die) | Talent within 2 h, Phoenix within 4 h; gusts 40-45 mph (https://en.wikipedia.org/wiki/Almeda_Drive_Fire). FireSim diagnosis: ignition in town (results/a43/almeda_diagnosis.md). |

General:
- Hernandez et al., IJWF WF22128 (https://publish.csiro.au/wf/Fulltext/WF22128), 1,853 California fires, WFA-e: timber
  MAPE ~67 % "strong underprediction"; "High winds generally led to overestimation, while low winds led to underestimation".
- Cruz and Alexander (https://research.fs.usda.gov/treesearch/49457): "Under-prediction bias ... in 75 percent of the 49 datasets".
- Cao and Fovell 2018 (https://www.atmos.albany.edu/facstaff/rfovell/NWP/2018-cao-fovell.pdf): roughness is "a principal
  control" of Santa Ana model wind error; gust factor 1.7. Fovell and Capps 2025
  (https://www.atmos.albany.edu/facstaff/rfovell/papers/2025-fovell-capps.pdf): HRRR-era bias +1.42 m/s, 97 % positive.
- Andrews GTR-266 (https://www.fs.usda.gov/rm/pubs/rmrs_gtr266.pdf): sheltered WAF 0.10-0.30 by canopy (already in
  firesim/crown.py).
- Not opened (failed): Li et al. 2026 AGU Advances; npj 2025 LA firestorm paper; NIST TN 2135 (Almeda).

Reading and next step: gridzip-lab physics/PROTOCOL-FIRE.md A45.
