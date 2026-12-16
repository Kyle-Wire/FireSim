"""EXP-2026-007 (V1): score the Almeda town fuel map against the blind hand labels. Written and committed before the key was opened.

python scripts/wui_v1_score.py <key.csv>      (labels: results/wui/v1/labels.csv as committed at a3a718b)
Fixed here, before any score was seen:
- Overall agreement = share of points whose photo cover equals the map's coarse class, on R P W T S G O. Points labelled X (can't tell)
  and the two unknown map classes are left out; label B (bare/other) has no map class and counts as a miss. The pass line reads the
  area-weighted figure (amendment A1): each point weighs stratum cells / usable points in its stratum. The plain count stands beside it.
- Users accuracy = right / points the map calls the class (strata are the map classes, so weighting does not change it). Producers
  accuracy = right / points the photo calls the class; the pass line reads it area-weighted, as A1 does for the overall figure.
- Green/dry: points with built_up (NLCD 22-24) = 1 where map and label both say vegetation (T S G O). Map green = the key's map_green, the
  map's GREEN flag, which green lawn always carries. "Trees over shrubs" never carries it, by rule. The pass line reads the area-weighted figure.
- Intervals: 95 %, 4000 bootstrap draws within strata, seed 7007. They are not part of the pass line.
- If a figure passes one way (weighted) and fails the other (count), the score file says so.
"""
import csv, hashlib, json, os, sys
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); V = os.path.join(REPO, "results", "wui", "v1")
KEY_SHA, LAB_SHA = "41dd944e0f489df3fca198c3ba9cf517a31117c08ca8b952f943fac2e58ec8d6", "292b3f101cf990d76d407e706c47f9367baf2ff3909bd2f04676f58d02c762dd"
CODE = {"roof": "R", "pavement": "P", "water": "W", "trees": "T", "shrub": "S", "grass/turf": "G", "orchard/vineyard": "O"}; C = list("RPWTSGO"); VEG = set("TSGO")
NAME = dict(R="Roof", P="Pavement", W="Water", T="Trees", S="Shrub", G="Grass / turf", O="Orchard / vineyard", B="Bare / other")


def weights(strata, cells, usable):
    """Cells each point stands for: stratum cells / usable points of that stratum (0 for points left out)."""
    w = np.zeros(len(strata))
    for s in set(strata):
        i = np.array([x == s for x in strata]); n = (i & usable).sum(); w[i & usable] = cells[i][0] / n if n else 0
    return w


def rate(ok, w): return float((ok * w).sum() / w.sum()) if w.sum() else None


def main():
    raw = open(sys.argv[1], "rb").read(); assert hashlib.sha256(raw).hexdigest() == KEY_SHA, "key changed"
    lab = open(os.path.join(V, "labels.csv"), "rb").read().replace(b"\r\n", b"\n"); assert hashlib.sha256(lab).hexdigest() == LAB_SHA, "labels changed"
    K = {r["id"]: r for r in csv.DictReader(raw.decode().splitlines())}; L = {r["id"]: r for r in csv.DictReader(lab.decode().splitlines())}; assert set(K) == set(L) and len(K) == 300
    ids = sorted(K); st = np.array([K[i]["coarse_class"] for i in ids]); m = np.array([CODE.get(s, "?") for s in st]); y = np.array([L[i]["cover"] for i in ids]); g = np.array([L[i]["green"] for i in ids])
    cells = np.array([float(K[i]["stratum_cells"]) for i in ids]); num = lambda k: np.array([int(K[i][k]) for i in ids]); lid, built, mg = num("has_lidar") == 1, num("built_up_nlcd22_24") == 1, num("map_green") == 1
    fine = np.array([K[i]["map_class"] for i in ids]); use = (m != "?") & (y != "X"); w = weights(list(st), cells, use); one = use.astype(float); ok = (m == y) & use
    vv = use & built & np.isin(m, list(VEG)) & np.isin(y, list(VEG)) & np.isin(g, ["g", "d"]); gok = vv & (mg == (g == "g"))
    rng = np.random.default_rng(7007); idx = [np.flatnonzero((st == s) & use) for s in CODE]

    def both(sel, good):
        B = []
        for _ in range(4000):
            j = np.concatenate([rng.choice(i, len(i)) for i in idx]); j = j[sel[j]]
            if len(j): B.append(rate(good[j], w[j]))
        return dict(points=int(sel.sum()), right=int((good & sel).sum()), area_weighted=round(rate(good[sel], w[sel]), 3), ci95=[round(float(v), 3) for v in np.percentile(B, [2.5, 97.5])],
                    plain=round(rate(good[sel], one[sel]), 3)) if sel.any() else dict(points=0)
    per = {NAME[c]: dict(users=both(use & (m == c), ok), producers=both(use & (y == c), ok)) for c in C}; over = both(use, ok); gd = both(vv, gok)
    mat = lambda q: [[float(q[use & (y == a) & (m == b)].sum()) for b in C] for a in C + ["B"]]; cnt = mat(one); wt = mat(w * 1e-4)
    tab = lambda sel, k: {str(a): int(n) for a, n in zip(*np.unique(k[sel], return_counts=True))}
    yard = use & built & (fine == "Dry short grass / vacant")
    need = [("overall agreement", over, 0.75)] + [(f"{NAME[c]} {u}", per[NAME[c]][u], 0.60) for c in "SG" for u in ("users", "producers")] + [("green/dry, built-up vegetation", gd, 0.70)]
    line = [dict(check=a, need=n, area_weighted=b["area_weighted"], plain=b["plain"], passes=b["area_weighted"] >= n, plain_count_agrees=(b["plain"] >= n) == (b["area_weighted"] >= n)) for a, b, n in need]
    res = dict(experiment="EXP-2026-007", map_commit="7524c01", key_sha256=KEY_SHA, labels_sha256=LAB_SHA, verdict="PASS" if all(x["passes"] for x in line) else "FAIL", pass_line=line, overall=over, per_class=per,
               cant_tell=int((y == "X").sum()), confusion=dict(rows="photo label, then B", columns="map", order=C, counts=cnt, km2=[[round(v, 2) for v in r] for r in wt]),
               green_dry=dict(all=gd, trees=both(vv & (m == "T"), gok), grass=both(vv & (m == "G"), gok), photo_green_map_dry=int((vv & (g == "g") & ~mg).sum()), photo_dry_map_green=int((vv & (g == "d") & mg).sum()),
                              by_map_class={k: dict(points=int((vv & (fine == k)).sum()), right=int((gok & (fine == k)).sum())) for k in sorted(set(fine[vv]))}),
               yard_worry=dict(map_dry_short_grass_built_up_points=int(yard.sum()), photo_cover=tab(yard, y), of_grass_labels_green=int((yard & (y == "G") & (g == "g")).sum()), of_grass_labels=int((yard & (y == "G")).sum())),
               lidar=dict(with_lidar=both(use & lid, ok), without_lidar=both(use & ~lid, ok)), built_up=both(use & built, ok), not_built_up=both(use & ~built, ok),
               by_fine_map_class={k: dict(points=int((use & (fine == k)).sum()), right=int((ok & (fine == k)).sum()), photo=tab(use & (fine == k), y)) for k in sorted(set(fine[use]))},
               unknown={s: dict(points=int((st == s).sum()), photo=tab(st == s, y), green=tab(st == s, g)) for s in sorted(set(st)) if s not in CODE})
    json.dump(res, open(os.path.join(V, "score.json"), "w"), indent=1); print(json.dumps(res, indent=1)); plot(np.array(cnt), res)


def plot(M, R):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    cm = LinearSegmentedColormap.from_list("b", ["#f7f9fc", "#86b6ef", "#2a78d6", "#0d366b"]); sh = M / np.maximum(M.sum(0), 1)
    f, a = plt.subplots(figsize=(10.4, 9), dpi=150, facecolor="#fcfcfb"); a.imshow(sh, cmap=cm, vmin=0, vmax=1)
    for r in range(M.shape[0]):
        for c in range(M.shape[1]):
            if M[r, c]: a.text(c, r, f"{int(M[r, c])}", ha="center", va="center", fontsize=14, weight="bold" if r == c else "normal", color="white" if sh[r, c] > 0.45 else "#0b0b0b")
    a.set_xticks(range(7), [f"{NAME[c]}\n{100 * R['per_class'][NAME[c]]['users']['plain']:.0f}% right".replace(" / ", " /\n") for c in C], fontsize=10.5); a.set_yticks(range(8), [NAME[c] for c in C + ["B"]], fontsize=11)
    a.set_xlabel("What the map says", fontsize=12, labelpad=8); a.set_ylabel("What the July 2020 photo shows (blind label)", fontsize=12)
    a.set_xticks(np.arange(-.5, 7), minor=True); a.set_yticks(np.arange(-.5, 8), minor=True); a.grid(which="minor", color="#fcfcfb", lw=2); a.tick_params(which="both", length=0); [s.set_visible(False) for s in a.spines.values()]
    o = R["overall"]; miss = [x["check"] for x in R["pass_line"] if not x["passes"]]; f.suptitle(f"Almeda fuel map label check: {R['verdict']}" + (" on shrub and green/dry" if any("Shrub" in x for x in miss) and any("green" in x for x in miss) else "") + f"; {100 * o['area_weighted']:.0f}% right by area", fontsize=15, weight="bold", x=0.02, ha="left")
    a.set_title(f"{o['points']} points, {o['right']} right ({100 * o['plain']:.0f}% by plain count). Darker = larger share of that map class.\nUnknown map classes and can't-tell points left out.", fontsize=10.5, loc="left", color="#52514e")
    f.tight_layout(); f.savefig(os.path.join(V, "confusion.png")); plt.close(f)


if __name__ == "__main__":
    main()
