# A36 blind score of M5 (one time)

Overall: **fail**. Rules: `SCORING.md`. Per-fire detail: `score/<fire>.json`. Chart: `gates.png`.

## Gates

| Gate | Rule | Result | Status |
|---|---|---|---|
| G1 | pooled bits per building (population B) below each of B0, B1, B2, and below each on at least two-thirds of scored fires | B0: M5 1.283 vs 0.711 bits, below on 0/3; B1: M5 1.359 vs 0.669 bits, below on 0/2; B2: M5 1.283 vs 0.685 bits, below on 0/3 (would fail) | not scored |
| G2 | median AUC (population A) >= 0.70 and >= B1's median + 0.05 | M5 median AUC 0.460; B1 median 0.435 (eaton_2025, palisades_2025) (would fail) | not scored |
| G3 | median Jaccard >= 0.51 (A38 window: last outline inside 24 h, else first up to 72 h) | median 0.208 over 5 fires | **fail** |
| G4 | count ratio within a factor of 1.5 on at least two-thirds of scored fires | almeda_2020 0.23, eaton_2025 1.12, palisades_2025 0.62 (would fail) | not scored |
| G5 | buildings with p in 20-80 % (population A, pooled): |observed destroyed fraction - mean p| <= 0.15 | n 23345, observed 0.529, mean p 0.616 (would pass) | not scored |

## Area (G3 outline)

| Fire | Outline (source, h) | Observed km² | Area ratio | Jaccard M5 | Sørensen M5 | Jaccard circle | Jaccard no spread | Final km² | Jaccard at 72 h vs final |
|---|---|---|---|---|---|---|---|---|---|
| almeda_2020 | NASA_FEDS_archive, 17.25 h (last outline inside 24 h) | 23.1 | 3.10 | 0.013 | 0.026 | 0.000 | 0.0000 | 11.1 | 0.003 |
| eaton_2025 | Operational_Data_Archive_2025, 20.87 h (last outline inside 24 h) | 38.5 | 2.29 | 0.324 | 0.489 | 0.255 | 0.0000 | 56.7 | 0.111 |
| lahaina_2023 | WFIGS_Daily_Perimeters_Public, 13.42 h (last outline inside 24 h) | 8.6 | 0.51 | 0.208 | 0.344 | 0.072 | 0.0001 | 8.6 | 0.097 |
| palisades_2025 | Operational_Data_Archive_2025, 20.03 h (last outline inside 24 h) | 11.8 | 2.68 | 0.250 | 0.401 | 0.420 | 0.0001 | 97.3 | 0.569 |
| smokehouse_creek_2024 | WFIGS_Daily_Perimeters_Public, 6.0 h (last outline inside 24 h) | 297.4 | 0.11 | 0.070 | 0.131 | 0.053 | 0.0000 | 4266.0 | 0.482 |

## Houses

| Fire | Pop. | n | destroyed | M5 bits | B0 | B1 | B2 | no spread | own rate | M5 AUC | B1 AUC | B2 AUC | count ratio | no footprint 15 m |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| almeda_2020 | A | 4034 | 2396 | 2.371 | 1.274 | n/a (pre-2021) | 1.822 | 4.543 | 0.974 | 0.399 | n/a (pre-2021) | 0.387 | 0.23 (548/2396) | 3.9% |
| almeda_2020 | B | 14976 | 2402 | 0.808 | 0.696 | n/a (pre-2021) | 0.720 | 1.232 | 0.635 | 0.428 | n/a (pre-2021) | 0.370 |  | 3.9% |
| eaton_2025 | A | 18428 | 9419 | 1.369 | 1.163 | 1.236 | 1.444 | 3.910 | 1.000 | 0.460 | 0.529 | 0.558 | 1.12 (10516/9419) | 7.6% |
| eaton_2025 | B | 65285 | 9419 | 1.458 | 0.675 | 0.609 | 0.561 | 1.109 | 0.595 | 0.413 | 0.753 | 0.680 |  | 7.6% |
| palisades_2025 | A | 12137 | 6845 | 2.143 | 1.234 | 1.340 | 1.902 | 4.314 | 0.988 | 0.503 | 0.341 | 0.334 | 0.62 (4212/6845) | 18.6% |
| palisades_2025 | B | 28700 | 6845 | 1.134 | 0.800 | 0.806 | 0.950 | 1.829 | 0.793 | 0.621 | 0.511 | 0.385 |  | 18.6% |

Lahaina and Smokehouse Creek: houses not scored (no open damage record). E0: not run. Arrival-time score: not computed (no calibration-fit sd).

## Disclosures

- Stations were re-picked from the ignition point (A38). The 23 Nov lists, picked from the perimeter centroid, are kept unused, and Lahaina's centroid point was seen once.
- Almeda seeds 1 and 2 were rerun after a memory-watchdog stop. The stopped run's arrival files were deleted, so the check that the rerun matches them was lost (RUNLOG.md).
- Smokehouse Creek reached the box edge in all 8 seeds, at 23.5-24.5 h. The box was not changed (A37).
- F1 cells with no rule were left at their pre-fire fuel: Almeda 23,787 (21.4 km²), Eaton 3,453 (3.1 km²).
- A3: Almeda's USGS destroyed total was known before any run. It is printed beside G4.
- Damage records with no Overture point within 15 m got p = 0.7121 × the share of seeds reaching their cell (shares above). Scores on joined records only are in score/<fire>.json.
- Overture 2026-11-18.0 postdates every fire. B1 is scored on 2021+ fires only (A1). Chimney Tops 2 was not run (no pre-fire fuels).
- No address, parcel or value from any damage record appears in these outputs.
