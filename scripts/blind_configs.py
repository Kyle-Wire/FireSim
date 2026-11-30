"""Protocol A36 step (1) under A37: run configs for the blind fires, from pre-fire inputs only.

python scripts/blind_configs.py <data_root>

Writes fires/blind/<fire>.json. Each config has no perimeters, no detections and buildings with no label field, so a
run reads no outcome; the scoring configs (perimeters, damage records) are written only after the runs are committed
(A36 step 3). Box: data/_blind/boxes_a37.json (scripts/blind_box.py). Inputs: data/<fire>/a37/ (data/_scripts/
blind_a37_inputs.py) and the fire folder's station files. A fire whose fuels are missing gets a config marked
"runnable": false with the reason.
"""
import json, os, sys

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
UNITS = {"cc": 0.01, "ch": 0.1, "cbh": 0.1, "cbd": 0.01}
L1 = [0.30, 0.60]
IGN = "docs/sources/ignition/"
FIRES = {
    "almeda_2020": dict(name="Almeda Drive 2020", fuels="LF2016", t="2020-09-08T18:00:00Z", lon=-122.702236, lat=42.200561,
                        t_src="NIFC WFIGS Incident Locations, 2020-OR711S-025921 FireDiscoveryDateTime (" + IGN + "wfigs_incident_locations_blind.json); a reported time, rounded to the hour in the record",
                        p_src="WFIGS Incident Locations point (IRWIN point of origin), 2020-OR711S-025921: an incident point, not a surveyed origin",
                        live="September, end of the dry season after a dry summer (cured grass): assumption, not a measurement"),
    "smokehouse_creek_2024": dict(name="Smokehouse Creek 2024", fuels="LF2023", t="2024-02-26T20:16:05Z", lon=-101.433064, lat=35.848339,
                        t_src="NIFC WFIGS Incident Locations, 2024-TXTXS-240317 FireDiscoveryDateTime (" + IGN + "wfigs_incident_locations_blind.json)",
                        p_src="WFIGS Incident Locations point (IRWIN point of origin), 2024-TXTXS-240317: an incident point, not a surveyed origin",
                        live="late February, dormant plains grass: assumption, not a measurement"),
    "eaton_2025": dict(name="Eaton 2025", fuels="LF2024", t="2025-01-08T02:18:00Z", lon=-118.069155, lat=34.203483,
                       t_src="CAL FIRE incident API, Started 2025-01-08T02:18:00Z (" + IGN + "calfire_incidents_2025_eaton_palisades.json)",
                       p_src="CAL FIRE incident API Latitude/Longitude: an incident point, not a surveyed origin",
                       live="January after a record-dry autumn and no winter rain (chaparral live moisture low): assumption, not a measurement"),
    "palisades_2025": dict(name="Palisades 2025", fuels="LF2024", t="2025-01-07T18:30:00Z", lon=-118.54453, lat=34.07022,
                           t_src="CAL FIRE incident API, Started 2025-01-07T18:30:00Z (" + IGN + "calfire_incidents_2025_eaton_palisades.json)",
                           p_src="CAL FIRE incident API Latitude/Longitude: an incident point, not a surveyed origin",
                           live="January after a record-dry autumn and no winter rain (chaparral live moisture low): assumption, not a measurement"),
    "lahaina_2023_am": dict(name="Lahaina 2023 (06:35 HST fire)", folder="lahaina_2023", fuels="LF2022", t="2023-08-08T16:35:00Z", lon=-156.665846, lat=20.88316,
                            t_src="UL FSRI Lahaina Fire Comprehensive Timeline Report, 17 Apr 2024: the 'LahainaAM' fire 'broke out' at 06:35 HST (" + IGN + "FSRI_Lahaina_Timeline_2024.pdf)",
                            p_src="WFIGS Incident Locations point, 2023-HIMAUX-000775 ('Lahaina'): an incident point, not a surveyed origin",
                            live="August, non-native guinea grass after a dry spring and summer (cured): assumption, not a measurement"),
    "lahaina_2023_pm": dict(name="Lahaina 2023 (14:55 HST fire)", folder="lahaina_2023", fuels="LF2022", t="2023-08-09T00:55:00Z", lon=-156.665846, lat=20.88316,
                            t_src="UL FSRI timeline, Points of Reference: 'Lahaina PM fire (Ku'ialua fire)' from 14:55 HST 8 Aug (" + IGN + "FSRI_Lahaina_Timeline_2024.pdf)",
                            p_src="WFIGS Incident Locations point, 2023-HIMAUX-000775 (the PM fire restarted in the same area, per FSRI): an incident point, not a surveyed origin",
                            live="August, non-native guinea grass after a dry spring and summer (cured): assumption, not a measurement"),
    "chimney_tops_2_2016": dict(name="Chimney Tops 2 2016", fuels=None, t="2016-11-23T22:30:00Z", lon=-83.477782, lat=35.63084,
                                t_src="National Park Service, Chimney Tops 2 Fire page: reported 'at approximately 5:30 p.m.' EST 23 Nov 2016 (" + IGN + "nps_chimney_tops_2_fire.html); a report time, not an ignition",
                                p_src="WFIGS Incident Locations point (IRWIN point of origin), 2016-TNGSP-016062, near the Chimney Tops: an incident point, not a surveyed origin",
                                live="late November after the 2016 Southeast drought, hardwoods leafless: assumption, not a measurement"),
}


def main(data):
    boxes = json.load(open(os.path.join(data, "_blind", "boxes_a37.json")))
    out_dir = os.path.join(REPO, "fires", "blind"); os.makedirs(out_dir, exist_ok=True)
    for key, f in FIRES.items():
        folder = f.get("folder", key); fd = os.path.join(data, folder); lf = "a37/landfire"
        kind = lambda s: "asos" if s["kind"].lower().startswith("asos") else "raws"
        old = json.load(open(os.path.join(fd, "weather", "stations.json")))["stations"]          # 23 Nov, from the perimeter centroid: not used (A38)
        stations_a36_unused = [dict(id=s["id"], kind=kind(s), lat=s["lat"], lon=s["lon"], file="weather/" + s["windows"]["main"]["file"]) for s in old]
        wd = f"a38/{key}/weather"; sp = os.path.join(fd, wd, "stations.json"); st = json.load(open(sp))["stations"] if os.path.exists(sp) else []   # A38: from the ignition point
        stations = [dict(id=s["id"], kind=kind(s), lat=s["lat"], lon=s["lon"], distance_km=s["distance_km"], file=f"{wd}/" + s["windows"]["main"]["file"]) for s in st
                    if os.path.exists(os.path.join(fd, wd, s["windows"]["main"]["file"]))]
        b = boxes[key]
        c = dict(name=f["name"], role="blind", folder=folder, ignition_utc=f["t"], ignition_source=f["t_src"],
                 ignition=dict(lat=f["lat"], lon=f["lon"], radius_m=15.0, source=f["p_src"]),
                 hours=72, hours_note="PROTOCOL-FIRE A38: every blind fire runs 72 simulated hours from ignition under the frozen --max-minutes 115 cap",
                 box=b["box"], box_note=f"PROTOCOL-FIRE A37: 60 km square centred 10 km downwind ({b['blowing_to_deg']} deg) of the ignition point by the first-12-hour mean 10 m wind ({b['mean_wind_ms']} m/s, {'stations' if 'stations' in b['source'] else 'HRRR f00 at the ignition point'}); no perimeter used (data/_blind/boxes_a37.json)",
                 live_moisture=L1, live_moisture_note="Scott and Burgan 2005 live scenario L1 (fully cured herbaceous 30 %, woody 60 %), as every calibration fire: " + f["live"] + ". Protocol amendment A5; chosen by the run session before any run of this fire.",
                 stations=stations, stations_note=f"PROTOCOL-FIRE A38: stations re-picked by distance from the ignition point, same rule as the calibration fires (nearest 3 ASOS/AWOS with data within 400 km, nearest 3 RAWS within 150 km; window ignition - 3 h to + 72 h): data/{folder}/{wd}/stations.json (data/_scripts/fetch_weather_ignition.py). The 23 Nov lists, picked from the perimeter centroid, are not used (stations_a36_unused)", stations_a36_unused=stations_a36_unused,
                 buildings=dict(file="a37/buildings/overture_points_2026-11-18.0.gpkg", layer="buildings", area_m2=150.0,
                                note="PROTOCOL-FIRE A37: Overture buildings release 2026-11-18.0 (after the fire: buildings destroyed and not rebuilt are missing), one point per footprint; no damage record is a model input, so there is no label field"),
                 perimeters=[], perimeters_note="none in the run config (A36 order of work): the scoring config adds them after the runs are committed")
        if f["fuels"]:
            v = f["fuels"]
            c["landfire"] = dict(fbfm40=f"{lf}/{v}_FBFM40.tif", cc=f"{lf}/{v}_CC.tif", ch=f"{lf}/{v}_CH.tif", cbh=f"{lf}/{v}_CBH.tif", cbd=f"{lf}/{v}_CBD.tif",
                                 elev=f"{lf}/LF2020_Elev.tif", units=UNITS, units_source=f"data/{folder}/landfire/VERSION.md: CC %, CH m x 10, CBH m x 10, CBD kg/m3 x 100")
            need = [os.path.join(fd, p) for k, p in c["landfire"].items() if isinstance(p, str) and k != "units_source"] + \
                   [os.path.join(fd, lf, f"LF2016_{L}.tif") for L in ("EVT", "EVC", "EVH")] + [os.path.join(fd, c["buildings"]["file"])]
            miss = [os.path.relpath(p, data).replace(os.sep, "/") for p in need if not os.path.exists(p)]
            c["runnable"] = not miss
            if miss:
                c["missing"] = miss
        else:
            c["runnable"] = False
            c["missing"] = ["pre-fire LANDFIRE fuels (LF 1.4.0, archived; LANDFIRE help-desk request): A1, A36 say it runs only with them"]
        c["wind"] = "stations (outside HRRR CONUS; A37)" if key.startswith("lahaina") else "hrrr (weather/hrrr_f00.npz, scripts/fetch_hrrr.py on this box)"
        json.dump(c, open(os.path.join(out_dir, f"{key}.json"), "w"), indent=1)
        print(key, "runnable" if c["runnable"] else "NOT runnable", c.get("missing", ""))


if __name__ == "__main__":
    main(sys.argv[1])
