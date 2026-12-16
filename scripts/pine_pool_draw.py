"""Draw DEV/TEST/SEALED buckets for the NJ Pinelands fire pool (FireSim/EXP-2026-011).

Reads fires/pinelands/pool.json only (names, dates, reported acres). Reads no detection, perimeter, damage or weather
file. Seed 7011, fixed in the proposal before the draw. Written fresh, 16 Dec 2026.

    python scripts/pine_pool_draw.py            # prints and writes fires/pinelands/buckets.json
"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 7011
N = {"DEV": 2, "TEST": 3, "SEALED": 2}   # besides the fixed DEV fire


def draw(pool):
    rng = random.Random(SEED)
    fixed = {f["id"]: f["bucket_fixed"] for f in pool if f.get("bucket_fixed")}
    rest = [f for f in pool if f["id"] not in fixed]
    never = [f["id"] for f in rest if f.get("never_dev")]
    ids = sorted(f["id"] for f in rest)
    rng.shuffle(ids)
    # held-out buckets first, so a never_dev fire can always be placed outside DEV
    out = dict(fixed)
    held = [i for i in ids if i in never] + [i for i in ids if i not in never]
    held_n = N["TEST"] + N["SEALED"]
    held_ids, dev_ids = held[:held_n], held[held_n:]
    rng.shuffle(held_ids)
    for i in held_ids[:N["TEST"]]:
        out[i] = "TEST"
    for i in held_ids[N["TEST"]:]:
        out[i] = "SEALED"
    for i in dev_ids:
        out[i] = "DEV"
    return dict(sorted(out.items()))


if __name__ == "__main__":
    pool = json.loads((ROOT / "fires/pinelands/pool.json").read_text())["fires"]
    b = draw(pool)
    assert sum(v == "DEV" for v in b.values()) == 1 + N["DEV"]
    assert all(b[f["id"]] != "DEV" for f in pool if f.get("never_dev"))
    rec = {"experiment": "FireSim/EXP-2026-011", "seed": SEED, "buckets": b,
           "names": {f["id"]: f["name"] for f in pool}}
    (ROOT / "fires/pinelands/buckets.json").write_text(json.dumps(rec, indent=1) + "\n")
    for k, v in b.items():
        print(k, v, rec["names"][k])
