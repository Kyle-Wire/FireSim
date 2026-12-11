"""Fetch all EPT points inside a UTM box. Usage: ept_fetch.py <ept_base_url> <xmin> <ymin> <xmax> <ymax> <out.npz> <cache_dir>

Provenance: written fresh for FireSim, 11 Dec 2026 (WUI fuel map research, docs/research/WUI_FUEL_MAP.md). No third-party
code or model. """
import json, os, sys, urllib.request, concurrent.futures as cf
import numpy as np, laspy

base, x0, y0, x1, y1, out, cache = sys.argv[1], *map(float, sys.argv[2:6]), sys.argv[6], sys.argv[7]
os.makedirs(cache, exist_ok=True)

def get(url, path):
    if not os.path.exists(path):
        with urllib.request.urlopen(url, timeout=120) as r: data = r.read()
        with open(path, "wb") as f: f.write(data)
    return path

meta = json.load(open(get(base + "/ept.json", os.path.join(cache, "ept.json"))))
B = meta["bounds"]

def nb(key):
    d, x, y, z = key
    s = (B[3] - B[0]) / 2 ** d
    return B[0] + x * s, B[1] + y * s, B[0] + (x + 1) * s, B[1] + (y + 1) * s

def hits(key):
    a, b, c, e = nb(key)
    return not (c < x0 or a > x1 or e < y0 or b > y1)

nodes = []
def walk(hfile_key):
    k = "-".join(map(str, hfile_key))
    h = json.load(open(get(f"{base}/ept-hierarchy/{k}.json", os.path.join(cache, f"h_{k}.json"))))
    keys = {tuple(map(int, s.split("-"))): v for s, v in h.items()}
    stack = [hfile_key]
    while stack:
        key = stack.pop()
        if key not in keys or not hits(key): continue
        v = keys[key]
        if v == -1:
            walk(key); continue
        if v > 0: nodes.append(key)
        d, x, y, z = key
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    stack.append((d + 1, 2 * x + dx, 2 * y + dy, 2 * z + dz))
walk((0, 0, 0, 0))
print("nodes", len(nodes), flush=True)

def load(key):
    k = "-".join(map(str, key))
    p = get(f"{base}/ept-data/{k}.laz", os.path.join(cache, f"d_{k}.laz"))
    las = laspy.read(p)
    X, Y = np.asarray(las.x), np.asarray(las.y)
    m = (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
    return (X[m], Y[m], np.asarray(las.z)[m], np.asarray(las.classification)[m].astype(np.uint8),
            np.asarray(las.return_number)[m].astype(np.uint8), np.asarray(las.number_of_returns)[m].astype(np.uint8))

parts = []
with cf.ThreadPoolExecutor(16) as ex:
    for i, r in enumerate(ex.map(load, nodes)):
        parts.append(r)
cols = [np.concatenate([p[j] for p in parts]) for j in range(6)]
np.savez_compressed(out, x=cols[0], y=cols[1], z=cols[2], cls=cols[3], rn=cols[4], nr=cols[5])
print("points", len(cols[0]), "classes", dict(zip(*np.unique(cols[3], return_counts=True))))
