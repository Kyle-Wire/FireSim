"""PROTOCOL-FIRE A45: M5's burned area at a timestamped observed area near 24 h after the start (disclosure only, not a gate).

python scripts/a45_area24.py <runs_root> results/a45/area24.json
Observed figures: official or relayed incident numbers, each page opened 4 Dec 2026 (URL, time as stated, short quote).
Model: the saved M5 8-seed runs A41 scored against (scripts/a45_cell_tables.py setup), area burned by the observed time
(seed mean, 30 m cells). Where the run is shorter than that time, the area at the run's end is given and said.
"""
import glob, json, os, re, sys
from datetime import datetime, timezone
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
AC = 0.40468564224 / 100.0          # km2 per acre
OBS = {
    "marshall_2021": dict(acres=6000, time="31 Dec 2021 10:00 MST", utc="2021-12-31T17:00:00Z", status="official",
                          source="Boulder Office of Disaster Management, press conference summary", url="https://boulderodm.gov/press-conference-summary-12-31-21-at-10-a-m/",
                          quote="approximately 6,000 acres"),
    "east_troublesome_2020": dict(acres=170000, time="22 Oct 2020 17:45 MDT", utc="2020-10-22T23:45:00Z", status="relayed (KUNC quoting the incident team's briefing)",
                                  source="KUNC", url="https://www.kunc.org/2020-10-22/latest-updates-estes-parks-evacuates-as-winds-stoke-extreme-activity-east-troublesome-fire",
                                  quote="now estimated at 170,000 acres",
                                  before=dict(acres=19000, note="20 Oct night mapping flight, reported 21 Oct 08:33 MDT by Wildfire Today (https://wildfiretoday.com/?p=78845)")),
    "tubbs_2017": dict(acres=25000, time="9 Oct 2017, CAL FIRE page captured 17:49 PDT (update time not shown; at or before)", utc="2017-10-10T00:49:00Z",
                       status="relayed (Wikipedia containment table citing a CAL FIRE page capture; the capture itself could not be opened)",
                       source="Wikipedia, Tubbs Fire", url="https://en.wikipedia.org/wiki/Tubbs_Fire", quote="25,000 (Oct 9 row)"),
    "camp_2018": dict(acres=70000, time="9 Nov 2018 06:03 PST", utc="2018-11-09T14:03:00Z", status="relayed (situation report quoting the North Ops 209 summary)",
                      source="California Resiliency Alliance situation report", url="https://www.cagrocers.com/wp-content/uploads/2018/11/2018.11.09-Sit-Rep-Camp-Fire.pdf",
                      quote="70,000"),
    "almeda_2020": dict(acres=2750, acres_range=[2500, 3000], time="9 Sep 2020 about 00:15 PDT", utc="2020-09-09T07:15:00Z",
                        status="relayed (Wildfire Today quoting ODF); none found near 24 h", source="Wildfire Today", url="https://wildfiretoday.com/?p=77811",
                        quote="estimated the blaze had burned 2,500 to 3,000 acres"),
    "eaton_2025": dict(acres=10600, time="8 Jan 2025 16:48 PST", utc="2025-01-09T00:48:00Z", status="official", source="CAL FIRE incident update",
                       url="https://www.fire.ca.gov/incidents/2025/1/7/eaton-fire/updates/b7cbfec1-6aee-4146-bb8a-bec0ce5a4cc2", quote="Size 10,600"),
    "palisades_2025": dict(acres=11802, time="8 Jan 2025 11:45 PST", utc="2025-01-08T19:45:00Z", status="official (a re-map: the page held 2,921 ac until then)",
                           source="CAL FIRE incident update", url="https://www.fire.ca.gov/incidents/2025/1/7/palisades-fire/updates/6508d8bf-8842-4f55-9219-92857af743b1",
                           quote="Size 11,802"),
}
CAL = ["marshall_2021", "east_troublesome_2020", "tubbs_2017", "camp_2018"]
u = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))

runs, outp = sys.argv[1:3]; res = {}
for fz, o in OBS.items():
    if fz in CAL:
        cfg = json.load(open(os.path.join(REPO, "fires", f"{fz}.json")))
        m = json.loads(str(np.load(os.path.join(runs, "a35_tables", f"{fz}.npz"))["meta"])); run = os.path.join(runs, m["run"])
    else:
        cfg = json.load(open(os.path.join(REPO, "fires", "blind", f"{fz}.json"))); run = os.path.join(runs, f"{fz}_M5_72h_ens")
    hrs = float(json.load(open(os.path.join(run, "result.json")))["hours"])
    h = (u(o["utc"]) - u(cfg["ignition_utc"])).total_seconds() / 3600.0; hm = min(h, hrs)
    files = sorted(glob.glob(os.path.join(run, "arrival_seed[0-9].npz")), key=lambda p: int(re.findall(r"seed(\d+)", p)[0]))
    Z = [np.load(p) for p in files]; km2 = float(Z[0]["res"]) ** 2 / 1e6
    mk = [float((np.isfinite(z["arrival_min"]) & (z["arrival_min"] <= hm * 60)).sum()) * km2 for z in Z]
    ob = o["acres"] * AC
    res[fz] = dict(o, observed_km2=ob, hours_after_start=round(h, 2), model_hours=round(hm, 2), run_hours=hrs,
                   model_km2=float(np.mean(mk)), model_km2_seeds=mk, area_ratio=float(np.mean(mk)) / ob,
                   note=("run ends before the observed time: model area at the run's end" if hm < h else None))
    print(fz, round(h, 2), round(np.mean(mk), 1), round(ob, 1), round(np.mean(mk) / ob, 2))
json.dump(dict(note="Disclosure only, not a gate (A45). Observed: incident figures in acres (1 ac = 0.0040469 km2), each page opened 4 Dec 2026; "
                    "start = the run's start (East Troublesome: the start outline, 21 Oct 2020 21:10Z, not the 14 Oct ignition). Incident acres are "
                    "operational estimates, not mapped outlines.", fires=res), open(outp, "w"), indent=1)
