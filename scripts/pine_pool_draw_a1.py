"""EXP-2026-034 (EXP-011 amendment A1): draw the new Pinelands pool fires (P09 on) into DEV/TEST/SEALED.

Rule fixed in experiments/active/EXP-2026-034-pool-a1.md (dfbb166) before any list was searched. Reads
fires/pinelands/pool.json only (names, dates, counties, reported acres). Existing buckets (EXP-011, seed 7011) stay.
Written fresh, 17 Dec 2026.

    python scripts/pine_pool_draw_a1.py         # prints and writes fires/pinelands/buckets.json
"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 7111


def draw(new):
    ids = sorted(f["id"] for f in new)
    random.Random(SEED).shuffle(ids)
    never = {f["id"] for f in new if f.get("never_dev")}
    first = next(i for i in ids if i not in never)          # Camden fires move behind the first non-Camden id
    order = [first] + [i for i in ids if i != first]
    out = {order[0]: "DEV"}
    for k, i in enumerate(order[1:]):
        out[i] = "TEST" if k < 2 else ("SEALED" if (k - 2) % 2 == 0 else "TEST")
    return out, order


if __name__ == "__main__":
    pool = json.loads((ROOT / "fires/pinelands/pool.json").read_text())["fires"]
    new = [f for f in pool if f.get("amendment") == "A1"]
    rec = json.loads((ROOT / "fires/pinelands/buckets.json").read_text())
    assert not any(f["id"] in rec["buckets"] for f in new), "A1 fires already drawn: never redraw"
    b, order = draw(new)
    rec["buckets"].update(b); rec["buckets"] = dict(sorted(rec["buckets"].items()))
    rec["names"].update({f["id"]: f["name"] for f in new})
    rec["amendment_A1"] = {"experiment": "FireSim/EXP-2026-034", "seed": SEED, "order": order}
    (ROOT / "fires/pinelands/buckets.json").write_text(json.dumps(rec, indent=1) + "\n")
    for i in order:
        print(i, b[i], rec["names"][i])
    n = {k: sum(v == k for v in rec["buckets"].values()) for k in ("DEV", "TEST", "SEALED")}
    print("totals", n, "test-size check", "PASS" if n["TEST"] >= 5 else "FAIL")
