# A36 step (1): blind-fire inputs under A37

Pre-fire inputs only. No run has been made. No perimeter, progression, VIIRS detection or damage record was opened.
Configs: `fires/blind/<fire>.json`. Per-file sha256: `inputs_manifest.json`. Load checks through the frozen M5 code
(52a2c69 model code, unchanged): `input_check.json` (`scripts/blind_input_check.py`). Boxes: `boxes_a37.json`
(`scripts/blind_box.py`).

Every config: 72 h window (provisional, see Q1); live moisture L1 [0.30, 0.60]; Overture 2026-11-18.0 building
points at 150 m² each, no label field; `perimeters: []`; F1 with ADS.

| Fire | Ready | Box (60 km, blowing to) | Wind | Buildings | F1 | Missing |
|---|---|---|---|---|---|---|
| Almeda 2020 | yes | 326.8°, HRRR 12.0 m/s | HRRR | 159,398 | 1,037 ADS polygons; 11,903 cells with a rule, 23,787 without | none |
| Lahaina 2023 AM (06:35 HST) | yes | 223.8°, stations 8.8 m/s | stations | 27,072 | no ADS for Hawaii | none |
| Lahaina 2023 PM (14:55 HST) | yes | 215.3°, stations | stations | 28,941 | no ADS for Hawaii | none |
| Smokehouse Creek 2024 | yes | 81.3°, HRRR 8.8 m/s | HRRR | 18,028 | 0 ADS polygons in the box | none |
| Eaton 2025 | yes | 200.9°, HRRR 15.5 m/s | HRRR | 2,184,775 | 50 ADS polygons; 3,453 cells, none with a rule | none |
| Palisades 2025 | yes | 198.1°, HRRR 11.5 m/s | HRRR | 1,349,402 | 0 ADS polygons in the box | none |
| Chimney Tops 2 2016 | **no** | 350.8°, HRRR 5.9 m/s | — | 107,451 (written) | — | pre-fire LANDFIRE (LF 1.4.0) |

## Rule questions

1. **Run window.** A36 and A37 do not give the blind run length. The configs say 72 h (the weather windows, ignition
   −3 h to +72 h, set before any outcome), marked provisional. The calibration fires used the wind-event cut; its
   hour per fire is in `input_check.json` (Almeda 29, Lahaina AM 63, PM 53, Smokehouse 72, Eaton 56, Palisades 35).
2. **Lahaina: AM or PM fire, or both.** Both configs are ready; same ignition point (WFIGS 2023-HIMAUX-000775).
3. **Eaton and Palisades building count.** 2.18 M and 1.35 M Overture points in the 60 km Los Angeles boxes, against
   about 30 k in the calibration fires. The load works (Eaton checked); run time against the 115-minute cap is
   untested. Options: run as is and keep partial results, or a rule fixed now for which buildings are scored.
4. **F1 rules cover only the calibration map zones (3, 5, 6, 28, 33).** Almeda has 23,787 disturbed cells with no
   rule; Eaton has 3,453, none with a rule. F1 also applies LF2016 rules to LF2022–2024 fuels. Run as is (F1 changes
   what it can), or say otherwise.
5. **Chimney Tops 2: no pre-fire fuels.** A1 and A36 say it runs only with LF 1.4.0, which needs a LANDFIRE help-desk
   request. HRRR wrfsfcf00 has only 14 of 75 hours for its window (wrfprsf00 has all 75); if it runs later, the
   choice is wrfprs or stations.
6. **Smokehouse Creek will reach the box edge.** A37 keeps the box; the result will say so.
7. **Palisades box centre is offshore** (10 km downwind of the ignition point toward 198°). That is A37 as written.

## Disclosures

- **Station choice used the perimeter centroid.** Each fire folder's `weather/stations.json` (fetched 23 Nov) picked
  stations by distance from the final perimeter's centroid. The configs reuse those stations and say so. Lahaina's box
  direction comes from those stations' winds.
- **I saw Lahaina's centroid** (`centroid_lat/lon` in its `stations.json`) when listing that file's keys. It is a
  point, not a perimeter; nothing was computed from it.
- Ignition points are incident points (WFIGS/IRWIN, CAL FIRE), not surveyed origins. Almeda's time is rounded to the
  hour in the record; Chimney Tops 2's is a report time.
- Overture 2026-11-18.0 postdates every fire: buildings destroyed and not rebuilt are missing.
- A config bug found and fixed before commit: station kinds were written as "ASOS/AWOS" and "RAWS (...)", which the
  frozen reader treats as RAWS, so ASOS rows came out empty. Now "asos" / "raws".
- HRRR vs station ratios with no value are stations outside the box; Smokehouse BPC's huge ratio is a station
  reporting near-zero wind.

## A38 applied (30 Nov, gridzip-lab 139a17e)

- Stations re-picked by distance from the ignition point, same rule as the calibration fires (3 nearest ASOS/AWOS with
  data, within 400 km; 3 nearest RAWS, within 150 km), by `data/_scripts/fetch_weather_ignition.py` into
  `data/<fire>/a38/<config>/weather/`. The 23 Nov lists are kept as `stations_a36_unused` in each config and in
  `input_check.json`, not used. Changes: Almeda ARFO3 for PRFO3; Lahaina PHOG, PHNY, PHMK, KPDH1, LNIH1, MLKH1;
  Smokehouse BGD, BPC, E42, CEDT2, WHRT2, CRWO2; Palisades SMO, VNY, LAX, MBUC1, TPGC1, BVRC1; Eaton unchanged.
- Run length 72 simulated hours, every fire. Lahaina runs twice (AM, PM); its gate reads the union (A38).
- Wind-event cut hours with the new stations: Almeda 29, Lahaina AM 63, PM 72 (no cut), Smokehouse 72 (no cut),
  Eaton 56, Palisades 35.
- Chimney Tops 2 stays out until LF 1.4.0 is in hand.
