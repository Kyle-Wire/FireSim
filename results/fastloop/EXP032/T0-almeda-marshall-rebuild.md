# T0 (16 Dec 2026): can the missing Almeda and Marshall inputs be rebuilt? (read only, nothing downloaded)

`Desktop/FireSim/data/almeda_2020/` and `data/marshall_2021/` are gone on THE-COW. They are not in the cleanup log, and
`data/`'s own timestamp is 14 Dec 09:46. `data/MANIFEST.json` (generated 30 Nov) still lists every file in both folders, with
source URL, fetch date, bytes, sha256 and licence. So a rebuild can be checked file by file, and then by an off-switch rerun
(M5 seed 0 must match the saved fast-loop seed 0 cell for cell).

| fire | component | files | MB | licence | source | repo fetch script |
|---|---|---|---|---|---|---|
| Almeda | LANDFIRE LF2016 fuels + EVT/EVC/EVH, LF2020 elev | 20 | 51.1 | USGS public domain | lfps.usgs.gov LF2016 ImageServers (export) | data/_scripts/blind_a37_inputs.py landfire (A37 box), fetch_landfire.py |
| Almeda | buildings (Overture 2026-11-18.0) | 2 | 39.9 | ODbL-1.0 (OSM, MS); Esri part CC-BY-4.0 | s3://overturemaps-us-west-2/release/2026-11-18.0 | blind_a37_inputs.py buildings, buildings_overture.py |
| Almeda | 3DEP 1/3" DEM | 1 | 25.0 | USGS PD | prd-tnm.s3 USGS_13 n43w123 | fetch_dem.py |
| Almeda | Wildfire Risk to Communities | 3 | 12.8 | USFS RDS CC-BY-4.0 | RDS-2020-0016-2 | fetch_wrc.py |
| Almeda | HRRR f00 (hrrr_f00.npz) | 2 | 5.2 | NOAA Open Data (AWS) | noaa-hrrr-bdp-pds | FireSim scripts/fetch_hrrr.py (insar env, GRIB driver) |
| Almeda | perimeters (FEDS, WFIGS) | 4 | 0.4 | NASA PD, NIFC open data | openveda FEDS archive, WFIGS | fetch_feds.py, fetch_perimeters.py |
| Almeda | ASOS/RAWS (A38 stations) | 14 | 0.2 | IEM (public) | mesonet.agron.iastate.edu | fetch_weather_ignition.py |
| Almeda | VIIRS | 3 | 0.1 | NASA ESDIS CC0 | FIRMS yearly CSV | fetch_viirs.py |
| Almeda | notes | 5 | 0 | own | written here | write_versions.py |
| Marshall | LANDFIRE LF2020 fuels, LF2016 EVT/EVC/EVH | 11 | 4.5 | USGS PD | lfps.usgs.gov | fetch_landfire.py |
| Marshall | buildings (Overture) | 1 | 23.2 | ODbL-1.0 / CC-BY-4.0 part | Overture 2026-11-18.0 | buildings_overture.py |
| Marshall | DEM | 1 | 17.8 | USGS PD | USGS_13 n40w106 | fetch_dem.py |
| Marshall | WRC | 3 | 6.9 | USFS CC-BY-4.0 | RDS-2020-0016-2 | fetch_wrc.py |
| Marshall | HRRR f00 (+ pad0.75) | 3 | 3.3 | NOAA Open Data | noaa-hrrr-bdp-pds | scripts/fetch_hrrr.py |
| Marshall | ASOS/RAWS | 29 | 0.3 | IEM | IEM | fetch_weather.py |
| Marshall | perimeters, VIIRS, ignition notes | 14 | 0.2 | NASA PD/CC0, NIFC, ODbL (OSM trailhead) | FEDS, FIRMS, Overpass, Boulder County release | fetch_feds.py, feds_pass_times.py, fetch_viirs.py |

Totals: Almeda 54 files, 135 MB; Marshall 62 files, 56 MB; about 0.2 GB together. House outcomes come from the national USGS
building-loss file in `data/_national/`, which is still there. Every licence allows commercial use (CC-BY and ODbL need
attribution, and ODbL needs share-alike on the derived database).

Risks: LANDFIRE ImageServer exports and Overture extracts may not reproduce byte for byte. Overture keeps only recent releases
on S3, so 2026-11-18.0 has to be fetched before it rotates out. A sha256 mismatch is not fatal, but those runs then need a new
M5 baseline, because the saved fast-loop M5 rows would no longer pair.

Storage preflight: `storage.py preflight --need-gb 1` gives OK both on ~ (WSL, 243 GB free) and on Desktop/FireSim/data (35 GB free).
Planned place: `$SPARC_DATA/archive/sources/firesim.fire-inputs.almeda.2020/` and `.marshall.2021/`, registered with
`catalog.py dataset-add`, then linked as `data/almeda_2020` and `data/marshall_2021`. That way `run_fire.py`'s data root is unchanged.
