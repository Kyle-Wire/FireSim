"""PROTOCOL-FIRE A42 + A52 section 4: list the pool and draw the TEST and SEALED fire sets, before any of their data
is downloaded or opened.

    python scripts/a42_draw.py <usgs summary table .csv|.xlsx> --out-dir <gridzip-lab>/physics/fire [--list-columns]

Reads ONLY the columns for fire identifier, name, ignition date, state and destroyed count (auto-matched by name; the
match is printed, and the script stops if any column is ambiguous or missing: then pass --cols id,name,date,state,destroyed).
Nothing else in the release is opened. Writes A42_POOL.csv and A42_DRAW.json; commit both in one commit.
"""
import csv, hashlib, json, re, sys
from datetime import date
from pathlib import Path

import numpy as np

SEED = 20261201
HRRR_START = date(2016, 8, 23)
SECTION1 = [("camp", 2018), ("tubbs", 2017), ("marshall", 2021), ("east troublesome", 2020), ("almeda", 2020),
            ("lahaina", 2023), ("eaton", 2025), ("palisades", 2025), ("chimney tops", 2016), ("smokehouse creek", 2024)]
PATTERNS = {"id": r"(fire_?id|^id$|event_?id|incid)", "name": r"(fire_?name|^name$|incident_?name)",
            "date": r"(ig_?date|ignition|start_?date|disc|alarm)", "state": r"(^state|st_abbr|^st$)",
            "destroyed": r"(destroy|burned_?bldg|bldg_?burn|n_?burned)"}


def read_table(p):
    p = Path(p)
    if p.suffix.lower() in (".xlsx", ".xls"):
        import pandas as pd
        df = pd.read_excel(p, dtype=str)
        return list(df.columns), df.fillna("").to_dict("records")
    with open(p, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f); rows = list(r)
    return r.fieldnames, rows


def match_cols(cols, forced=None):
    if forced:
        return dict(zip(["id", "name", "date", "state", "destroyed"], forced.split(",")))
    out = {}
    for k, pat in PATTERNS.items():
        hits = [c for c in cols if re.search(pat, c, re.I)]
        if len(hits) != 1:
            sys.exit(f"column '{k}': matches {hits}; pass --cols explicitly (columns: {cols})")
        out[k] = hits[0]
    return out


def parse_date(s):
    s = str(s).strip()[:10]
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d"):
        try:
            from datetime import datetime
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    sys.exit(f"unparsed date {s!r}")


def draw(pool, seed=SEED, k=10, min_out=3):
    perm = [int(i) for i in np.random.default_rng(seed).permutation(len(pool))]
    taken, swaps, sets = set(), [], {}
    for name in ("TEST", "SEALED"):
        chosen = [i for i in perm if i not in taken][:k]
        rest = [i for i in perm if i not in taken and i not in chosen]
        while sum(pool[i]["state"] != "CA" for i in chosen) < min_out:
            out_rest = [i for i in rest if pool[i]["state"] != "CA"]
            ca_in = [i for i in chosen if pool[i]["state"] == "CA"]
            if not out_rest or not ca_in:
                break
            drop, add = ca_in[-1], out_rest[0]
            chosen[chosen.index(drop)] = add; rest.remove(add); swaps.append(dict(set=name, out=pool[drop]["id"], into=pool[add]["id"]))
        taken.update(chosen); sets[name] = [pool[i] for i in chosen]
    return perm, sets, swaps


def main():
    a = sys.argv[1:]
    cols, rows = read_table(a[0])
    if "--list-columns" in a:
        print(cols); return
    m = match_cols(cols, a[a.index("--cols") + 1] if "--cols" in a else None)
    print("columns read:", m)
    out = Path(a[a.index("--out-dir") + 1]); out.mkdir(parents=True, exist_ok=True)
    pool, excluded = [], []
    for r in rows:
        f = dict(id=str(r[m["id"]]).strip(), name=str(r[m["name"]]).strip(), date=parse_date(r[m["date"]]).isoformat(),
                 state=str(r[m["state"]]).strip().upper()[:2], destroyed=int(float(r[m["destroyed"]] or 0)))
        y = int(f["date"][:4])
        if any(n in f["name"].lower() and y == yr for n, yr in SECTION1):
            excluded.append(f); continue
        if f["destroyed"] >= 50 and date.fromisoformat(f["date"]) >= HRRR_START:
            pool.append(f)
    pool.sort(key=lambda f: f["id"])
    with open(out / "A42_POOL.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "name", "date", "state", "destroyed"]); w.writeheader(); w.writerows(pool)
    h = hashlib.sha256((out / "A42_POOL.csv").read_bytes()).hexdigest()
    perm, sets, swaps = draw(pool)
    res = dict(protocol="gridzip-lab PROTOCOL-FIRE A42 + A52 section 4", seed=SEED, pool_n=len(pool), pool_sha256=h,
               section1_excluded=excluded, perm=perm, swaps=swaps,
               TEST=sets["TEST"], SEALED=sets["SEALED"],
               note="Nothing but id, name, date, state and destroyed count was read. TEST opens only after M6 FREEZE.json; "
                    "SEALED only for a release claim.")
    json.dump(res, open(out / "A42_DRAW.json", "w"), indent=1)
    print(f"pool {len(pool)}; TEST {[f['name'] for f in sets['TEST']]}; SEALED {len(sets['SEALED'])} fires (names in the file)")


if __name__ == "__main__":
    main()
