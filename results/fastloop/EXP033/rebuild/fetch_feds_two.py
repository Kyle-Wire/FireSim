"""NASA FEDS (Fire Event Data Suite) 12-hourly VIIRS-derived fire perimeters, archive 2018-2021 CONUS.
Source: NASA VEDA OGC API Features, collection public.eis_fire_lf_perimeter_archive (no key)."""
import json
import sys
import urllib.parse
from pathlib import Path

import requests

sys.path.insert(0, "C:/Users/kylew/Desktop/FireSim/data/_scripts")
from common import bbox, fire_dir, record  # noqa: E402

B = "https://openveda.cloud/api/features/collections/public.eis_fire_lf_perimeter_archive/items"
WIN = {
    "camp_2018": "2018-11-07T00:00:00Z/2018-12-15T00:00:00Z",
    "almeda_2020": "2020-09-07T00:00:00Z/2020-10-15T00:00:00Z",
    "east_troublesome_2020": "2020-10-13T00:00:00Z/2020-12-15T00:00:00Z",
    "marshall_2021": "2021-12-29T00:00:00Z/2022-01-15T00:00:00Z",
}
WIN = {k: v for k, v in WIN.items() if k in ("almeda_2020", "marshall_2021")}  # rebuild 16 Dec 2026: these two fires only
for slug, win in WIN.items():
    w, s, e, n = bbox(slug)
    p = {"bbox": f"{w},{s},{e},{n}", "datetime": win, "limit": 1000}
    url = B + "?" + urllib.parse.urlencode(p)
    r = requests.get(B, params=p, headers={"Accept": "application/geo+json"}, timeout=180)
    r.raise_for_status()
    d = r.json()
    feats = d["features"]
    assert d.get("numberMatched", len(feats)) == len(feats), "paging needed"
    out = fire_dir(slug) / "perimeters" / "progression_NASA_FEDS_archive.geojson"
    out.write_text(json.dumps({"type": "FeatureCollection", "features": feats}))
    ids = sorted({f["properties"]["fireid"] for f in feats})
    record("perimeters", out, url, "NASA-FEDS-PD",
           f"VIIRS-derived 12-hourly perimeters (field t = time, UTC); fireids {ids}; whole box and window, not filtered to one fire")
    print(slug, len(feats), ids)
