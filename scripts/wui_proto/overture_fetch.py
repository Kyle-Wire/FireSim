"""Overture features in a lon/lat box. Usage: overture_fetch.py <release> <theme/type path> <w> <s> <e> <n> <out.parquet>

Provenance: written fresh for FireSim, 11 Dec 2026 (WUI fuel map research, docs/research/WUI_FUEL_MAP.md). No third-party
code or model. """
import sys, os
import pyarrow.dataset as ds, pyarrow.parquet as pq, pyarrow.compute as pc
from pyarrow import fs

rel, tt, w, s, e, n, out = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7]), sys.argv[7]
proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
kw = dict(anonymous=True, region="us-west-2")
if proxy:
    kw["proxy_options"] = proxy
s3 = fs.S3FileSystem(**kw)
d = ds.dataset(f"overturemaps-us-west-2/release/{rel}/{tt}/", filesystem=s3, format="parquet")
f = lambda k: pc.field(("bbox", k))
flt = (f("xmin") <= e) & (f("xmax") >= w) & (f("ymin") <= n) & (f("ymax") >= s)
cols = [c for c in ("id", "geometry", "bbox", "subtype", "class", "height", "num_floors", "names", "sources", "surface") if c in d.schema.names]
t = d.to_table(columns=cols, filter=flt)
pq.write_table(t, out)
print(tt, t.num_rows)
