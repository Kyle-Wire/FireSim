"""EXP-2026-008 (V1b): score the Almeda town fuel map (978325d) against the second blind label set. Pushed before the key was opened.

python scripts/wui_v1b_score.py <key.csv>      (labels: results/wui/v1b/labels.csv as committed at 4b7e787)
Fixed here, before any score was seen (amendment A1 of the proposal):
- Weight of a point = cells of its stratum / points of that stratum that are not X (can't tell). Points on the two unknown map classes are then
  left out of every score. The pass line reads the area-weighted figures; plain counts stand beside them.
- Merged set: trees and shrub are one woody class on both sides, so WOODY, S2, S3, S4 and forest are right when the photo shows T or S; orchard is
  not woody. B (bare/other) has no map class and is a miss. The 7-class version keeps T and S apart.
- Woody group users: map WOODY (S1) or S2, right when the photo shows T or S. Photo-shrub producers (map S1 or S2 | photo S) is reported only.
- Grass/turf and orchard: users and producers, each on the pass line.
- Green/dry: points of any stratum with built_up (NLCD 22-24) = 1, map grass or S1/S2, photo G or S with g or d; the map's green = map_green. Under 30
  points the check is void, and a void check is not a pass.
- Strip: the points of the strip stratum, merged set.
- PASS needs every line. Intervals: 95 %, 4000 bootstrap draws within strata, seed 7008; they are not part of the pass line.
"""
import csv, hashlib, json, os, sys
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); V = os.path.join(REPO, "results", "wui", "v1b")
KEY_SHA, LAB_SHA = "28b4a477bb072ec397258ac936fb8e641cef5535a0089cb1210e44b86ef3d374", "54db3a46bc0df3d821c55ecfa673834291b81d84135bf3329ca3c6efd0e7ee41"
CODE = {"roof": "R", "pavement": "P", "water": "W", "trees": "T", "woody": "S", "grass/turf": "G", "orchard/vineyard": "O"}; C = list("RPWTSGO")
NAME = dict(R="Roof", P="Pavement", W="Water", T="Trees", S="Woody / shrub", G="Grass / turf", O="Orchard / vineyard", B="Bare / other")


def weights(strata, cells, seen):
    """Cells each point stands for: stratum cells / points of the stratum that could be labelled."""
    w = np.zeros(len(strata)); strata = np.asarray(strata)
    for s in np.unique(strata): i = strata == s; w[i & seen] = cells[i][0] / max((i & seen).sum(), 1)
    return w


def merged(a): return np.where(np.asarray(a) == "S", "T", a)


def rate(ok, w): return float((ok * w).sum() / w.sum()) if w.sum() else float("nan")


def main():
    raw = open(sys.argv[1], "rb").read(); assert hashlib.sha256(raw).hexdigest() == KEY_SHA, "key changed"
    lab = open(os.path.join(V, "labels.csv"), "rb").read().replace(b"\r\n", b"\n"); assert hashlib.sha256(lab).hexdigest() == LAB_SHA, "labels changed"
    K = {r["id"]: r for r in csv.DictReader(raw.decode().splitlines())}; L = {r["id"]: r for r in csv.DictReader(lab.decode().splitlines())}; assert set(K) == set(L) and len(K) == 390
    ids = sorted(K); col = lambda k: np.array([K[i][k] for i in ids]); st, fine = col("stratum"), col("map_class"); m = np.array([CODE.get(s, "?") for s in col("coarse_class")])
    y, g = (np.array([L[i][k] for i in ids]) for k in ("cover", "green")); assert set(y) <= set("RPWTSGOBX")
    built, lid, mg, strip = (col(k).astype(int) == 1 for k in ("built_up_nlcd22_24", "has_lidar", "map_green", "bear_creek_50m")); seen = y != "X"; w = weights(st, col("stratum_cells").astype(float), seen); use = seen & (m != "?")
    ok7 = m == y; okm = merged(m) == merged(y); rng = np.random.default_rng(7008); groups = [np.flatnonzero((st == s) & seen) for s in np.unique(st)]
    draws = [np.concatenate([rng.choice(i, len(i)) for i in groups]) for _ in range(4000)]

    def both(sel, good):
        if not sel.any(): return dict(points=0)
        B = [rate(good[j], w[j]) for j in (d[sel[d]] for d in draws) if len(j)]
        return dict(points=int(sel.sum()), right=int((good & sel).sum()), area_weighted=round(rate(good[sel], w[sel]), 3), ci95=[round(float(v), 3) for v in np.percentile(B, [2.5, 97.5])], plain=round(float(good[sel].mean()), 3))
    tab = lambda sel: {str(a): int(n) for a, n in zip(*np.unique(y[sel], return_counts=True))}
    gd = use & built & np.isin(m, ["G", "S"]) & np.isin(y, ["G", "S"]) & np.isin(g, ["g", "d"]); gok = mg == (g == "g")
    R = {"overall, trees and shrub merged": (both(use, okm), 0.75), "woody group users": (both(use & (m == "S"), okm), 0.60), "grass/turf users": (both(use & (m == "G"), ok7), 0.60), "grass/turf producers": (both(use & (y == "G"), ok7), 0.60),
         "orchard users": (both(use & (m == "O"), ok7), 0.60), "orchard producers": (both(use & (y == "O"), ok7), 0.60), "green/dry, built-up grass and woody": (both(gd, gok), 0.70), "Bear Creek strip, merged": (both(use & (st == "strip"), okm), 0.70)}
    void = int(gd.sum()) < 30; line = []
    for k, (b, n) in R.items():
        v = void and k.startswith("green"); line.append(dict(check=k, need=n, **b, void=v, passes=bool(not v and b["area_weighted"] >= n), plain_count_agrees=bool((b["plain"] >= n) == (b["area_weighted"] >= n))))
    cnt = lambda q: [[float(q[use & (y == a) & (m == b)].sum()) for b in C] for a in C + ["B"]]; town = use & built & (m == "G"); one = np.ones(len(y)); M = cnt(one)
    res = dict(experiment="EXP-2026-008", map_commit="978325d", key_sha256=KEY_SHA, labels_sha256=LAB_SHA, verdict="PASS" if all(x["passes"] for x in line) else "FAIL", pass_line=line, cant_tell=int((~seen).sum()),
               overall_7_class=both(use, ok7), photo_shrub_producers=both(use & (y == "S"), ok7), per_class_7={NAME[c]: dict(users=both(use & (m == c), ok7), producers=both(use & (y == c), ok7)) for c in C},
               town_grass=dict(users=both(town, ok7), photo=tab(town), pavement=both(town, y == "P")), lidar=dict(with_lidar=both(use & lid, okm), without_lidar=both(use & ~lid, okm)), built_up=both(use & built, okm), not_built_up=both(use & ~built, okm),
               strip=dict(seven_class=both(use & (st == "strip"), ok7), by_map_class={k: dict(points=int((use & (st == "strip") & (fine == k)).sum()), photo=tab(use & (st == "strip") & (fine == k))) for k in sorted(set(fine[use & (st == "strip")]))}),
               green_dry=dict(photo_green_map_dry=int((gd & (g == "g") & ~mg).sum()), photo_dry_map_green=int((gd & (g == "d") & mg).sum()), both_green=int((gd & (g == "g") & mg).sum()), both_dry=int((gd & (g == "d") & ~mg).sum())),
               by_fine_map_class={k: dict(points=int((use & (fine == k)).sum()), photo=tab(use & (fine == k))) for k in sorted(set(fine[use]))}, unknown={k: tab(fine == k) for k in sorted(set(fine[m == "?"]))},
               confusion=dict(rows="photo label, then B", columns="map", order=C, counts=M, km2=[[round(v, 2) for v in r] for r in cnt(w * 1e-4)]))
    json.dump(res, open(os.path.join(V, "score.json"), "w"), indent=1); print(json.dumps(res)); plot(np.array(M), res)


def plot(M, R):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    cm = LinearSegmentedColormap.from_list("b", ["#f7f9fc", "#86b6ef", "#2a78d6", "#0d366b"]); sh = M / np.maximum(M.sum(0), 1)
    f = plt.figure(figsize=(16, 8.6), dpi=130, facecolor="#fcfcfb"); a = f.add_axes([0.11, 0.13, 0.43, 0.7]); a.imshow(sh, cmap=cm, vmin=0, vmax=1, aspect="auto")
    for r in range(M.shape[0]):
        for c in range(M.shape[1]):
            if M[r, c]: a.text(c, r, f"{int(M[r, c])}", ha="center", va="center", fontsize=14, weight="bold" if r == c else "normal", color="white" if sh[r, c] > 0.45 else "#0b0b0b")
    a.set_xticks(range(7), [NAME[c].replace(" / ", " /\n") for c in C], fontsize=10.5); a.set_yticks(range(8), [NAME[c].replace("Woody / shrub", "Shrub") for c in C + ["B"]], fontsize=11)
    a.set_xlabel("What the map says", fontsize=12, labelpad=8); a.set_ylabel("What the July 2020 photo shows (blind label)", fontsize=12); a.set_xticks(np.arange(-.5, 7), minor=True); a.set_yticks(np.arange(-.5, 8), minor=True)
    a.grid(which="minor", color="#fcfcfb", lw=2); a.tick_params(which="both", length=0); [s.set_visible(False) for s in a.spines.values()]; a.set_title("Points in each pair (darker = larger share of that map class)", fontsize=11.5, loc="left")
    b = f.add_axes([0.73, 0.13, 0.17, 0.7]); P = R["pass_line"][::-1]
    for i, x in enumerate(P):
        v = x["area_weighted"]; b.plot(x["ci95"], [i, i], color="#b5b3ab", lw=2, solid_capstyle="round", zorder=1); b.plot([x["need"]] * 2, [i - .3, i + .3], color="#0b0b0b", lw=2, zorder=2)
        b.plot(v, i, "o", ms=10, mfc="#2a78d6" if x["passes"] else "#fcfcfb", mec="#2a78d6", mew=2, zorder=3); b.text(1.03, i, f"{v:.3f} " + ("void" if x["void"] else "pass" if x["passes"] else "FAIL"), va="center", fontsize=11, weight="normal" if x["passes"] else "bold")
    b.set_yticks(range(len(P)), [f"{x['check']}\n({x['points']} points)" for x in P], fontsize=10.5); b.set_xlim(0, 1); b.set_ylim(-.6, len(P) - .4); b.tick_params(length=0); [b.spines[k].set_visible(False) for k in ("top", "right", "left")]; b.grid(axis="x", color="#e8e6df", lw=.8); b.set_axisbelow(True)
    b.set_title("Share right by area. Black tick = needed, grey = 95% range", fontsize=11.5, loc="left", x=-0.95)
    f.suptitle(f"Almeda fuel map, second blind label check: {R['verdict']} ({sum(x['passes'] for x in P)} of {len(P)} checks pass)", fontsize=16, weight="bold", x=0.02, ha="left", y=0.955); f.savefig(os.path.join(V, "confusion.png")); plt.close(f)


if __name__ == "__main__":
    main()
