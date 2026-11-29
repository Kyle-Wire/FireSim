# East Troublesome input checks (after A31)

Read-only: no model run, no setting or gate changed. Made 29 Nov 2026.

## Fuel map: `fuel_map.json`, `fuel_map.png`

```
python scripts/input_check_fuel.py fires/east_troublesome_2020.json ../data results/east_troublesome_2020/input_checks
```

- FireSim reads LF 2016 Remap (LF 2.0.0) FBFM40, CC, CH, CBH, CBD. LANDFIRE says these "reflect circa 2016 ground conditions". Their fuel rules cover disturbances from 2010 to 2016. `landfire/VERSION.md` marks this version as a fallback: LF 2019 is archived, and LF 2020 already includes 2020.
- Two areas are measured:
  - **Run growth** (618 km²): the FEDS outline passed at 23 Oct 10:00Z, minus the start outline at 21 Oct 21:10Z.
  - **Final perimeter** (784 km²).
- Fuel groups in the run growth:

  | Group | Share | Main FBFM40 |
  |---|---|---|
  | TL | 45 % | almost all TL3 (183), with canopy |
  | TU | 37 % | TU5 (165) 20 %, TU1 (161) 16 % |
  | GS | 9 % | |
  | GR | 5 % | |
  | NB | 3 % | |
  | SH | 1 % | |

  - Cells with canopy: 87 %.
  - Medians where canopy is present: CBD 0.08 kg/m³, CBH 1.0 m, CC 45 %, CH 15 m.
- Vegetation type (LF2016 EVT): lodgepole (7050) makes up 50 % of the run growth and spruce-fir (7055) 20 %.
- Insect and disease, from LANDFIRE annual disturbance 1999–2020 (codes read with LANDFIRE's legend CSVs, kept in `data/<fire>/landfire/legends`):
  - From 1999 to 2016 the layers mark no insect or disease cell anywhere in the 81 × 40 km box. The mountain pine beetle epidemic of the 2000s is not in LANDFIRE's disturbance record here.
  - From 2017 to 2019: 14,673 cells (13 km², 2.1 %) in the run growth. These years are outside the LF2016 fuels. Most of the cells lie north-east, in spruce-fir.
  - LF2016 FDist has no type-5 (insects/disease) cell in either area.
- Lodgepole fuels in LF2016:
  - Undisturbed lodgepole is 79 % TL3 and 19 % TU5. Almost every cell has canopy: CBD 0.08, CBH 1.0 m, CC 45 %.
  - Lodgepole marked as insect-hit in 2017–2019 (1,570 cells) is 66 % TL3 and 34 % TU5. Its CBD is 0.11 and its CC 55 %. These are live-crown values, at least as dense as undisturbed lodgepole.
  - So any beetle-killed lodgepole appears as **live crown over TL3 litter**. No fuel model or canopy value marks dead crowns.
- Data fetched for this check with `data/_scripts/fetch_landfire_dist.py`, all recorded in the data manifest under licence USGS public domain:
  - LF2016 FDist and EVT
  - the annual Dist layers for 1999–2020

## Wind: `wind.json`, `wind.png`, `wind_21Oct18Z_22Oct18Z.{csv,txt}`

```
python scripts/wind_check.py fires/east_troublesome_2020.json ../data ../data/east_troublesome_2020/weather_wide/stations.json ../data/east_troublesome_2020/weather/hrrr_f00_pad0.75.npz --start 2020-10-21T18:00:00Z --hours 24 --out results/east_troublesome_2020/input_checks/wind_21Oct18Z_22Oct18Z.csv
python scripts/input_check_wind.py results/east_troublesome_2020/input_checks/wind_21Oct18Z_22Oct18Z.csv ../data/east_troublesome_2020/weather_wide/stations.json 2020-10-21T18:00:00Z results/east_troublesome_2020/input_checks/wind 2020-10-22T06:00:00Z
```

- Window: 21 Oct 12:00 to 22 Oct 12:00 MDT (18Z to 18Z).
- FireSim's HRRR file starts at 21:00Z, so the first 3 hours have no HRRR. The check covers 21 hours.
- The HRRR wind is the f00 analysis at 10 m, at mid-hour, from the nearest 3 km lattice point. FireSim reads the same fields, interpolated linearly, and divides by 1.15 to get the wind at 20 ft.
- RAWS readings at 20 ft are multiplied by 1.15. Every ratio is therefore the same at 10 m and at 20 ft.
- The padded HRRR file gives the same values at the five stations inside FireSim's crop.
- Each station's numbers are split into 21 Oct 18Z – 22 Oct 06Z and 22 Oct 06Z – 18Z.

## USFS aerial detection survey (mountain pine beetle): `ads_beetle.json`, `ads_beetle.png`

```
Z=/vsizip/<FireSim>/data/_national/usfs_ids
python scripts/input_check_ads.py results/east_troublesome_2020/input_checks $Z/CONUS_Region2_AllYears.gdb.zip@fires/east_troublesome_2020.json@2020-10-23T10:00:00Z $Z/CONUS_Region5_AllYears.gdb.zip@fires/camp_2018.json $Z/CONUS_Region5_AllYears.gdb.zip@fires/tubbs_2017.json $Z/CONUS_Region2_AllYears.gdb.zip@fires/marshall_2021.json
```

- Source: USDA Forest Service, Forest Health Protection and its partners, IDS damage areas, all years for Region 2 and Region 5. The download is described in `data/_national/usfs_ids/README.md`, and both files are in the data manifest.
- Mortality polygons are burned onto the 30 m fuel grid, one raster per survey year. Where polygons overlap, the highest severity is kept.
- Severity is taken as ADS records it:
  - LEGACY_TPA: dead trees per acre, in the sketch-map surveys.
  - PERCENT_MID: percent of trees affected, in the digital surveys from about 2016.
- Sketch-map polygons are coarse. They include unaffected trees inside them, and the dataset carries no accuracy assessment.
