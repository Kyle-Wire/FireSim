"""Protocol A32: what F1 (--fuel-disturbance ads) changes in each fire's box, before any run.

python scripts/fuel_disturbance_check.py <data_root> <out.json> fires/<fire>.json [...]
Writes, per fire, firesim.fuel_disturbance.apply's counts (burnable cells, ADS-mapped, rule found, fuel model changed and
its share of burnable cells, from -> to FBFM40) and the FBFM40 source the fire reads (F1's rules are LF 2016 Remap's).
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firesim.real import Fire  # noqa: E402

data, out, cfgs = sys.argv[1], sys.argv[2], sys.argv[3:]
res = {}
for c in cfgs:
    f = Fire(c, data, 30.0)
    st = f.use_fuel_disturbance("ads", data)
    st["fbfm40_file"] = f.cfg["landfire"]["fbfm40"]
    res[f.cfg.get("name", os.path.basename(c))] = st
    print(os.path.basename(c), json.dumps({k: st[k] for k in ("burnable_cells", "ads_mapped_burnable", "rule_found", "no_rule", "fuel_model_changed", "changed_share_of_burnable", "fbfm40_file")}), flush=True)
json.dump(res, open(out, "w"), indent=1)
