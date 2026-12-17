"""EXP-2026-036 (T1): crown head rates by wind and canopy density against the 10 % wind rule.

One-cell `landscape.fields` values, flat ground, crown_lb r91c. Rows: R91 (M5), C1 (Cruz et al. 2005, A25), C1w (C1 with the 10-m
wind held at the top of its fitted range, 32 km/h, never below R91). Reference: forward rate = 0.10 x U10 (Cruz and Alexander 2019,
Ann. For. Sci. 76:44), valid for fine dead moisture <= 7.5 %. Proposal: experiments/active/EXP-2026-036-crown-rate-range.md (pushed
before this was written). Written fresh, 17 Dec 2026.

    python sandbox/crown_rate_range.py results/exp036
"""
import json, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from firesim.landscape import fields  # noqa: E402

FUELS = {"SH8": (148, 1.5), "TU1": (161, 3.0), "TU5": (165, 3.0)}     # code, CBH m
CBDS = (0.05, 0.09, 0.15, 0.20, 0.30)
M1 = (0.04, 0.055, 0.07)
U10 = np.arange(20, 81, 5.0)                                           # km/h
CC, CH = 0.5, 12.0
EDGE = 32.0                                                            # km/h, Cruz et al. 2005 fitted wind top


def cell(code, cbh, cbd, m1, u10_kmh, rate):
    moist = (m1, m1 + 0.01, m1 + 0.02, 0.6, 0.9)
    F = fields(np.array([[code]]), moist, u10_kmh / 3.6 / 1.15, 0.0, 0.0, 0.0, CC, CH, cbh, cbd, crown_rate=rate, crown_lb="r91c")
    return float(F["rate"][0, 0]), int(F["kind"][0, 0])


def main(out):
    os.makedirs(out, exist_ok=True)
    rows = []
    for fname, (code, cbh) in FUELS.items():
        for cbd in CBDS:
            for m1 in M1 + (0.08,):
                for u in U10:
                    r91, k91 = cell(code, cbh, cbd, m1, u, "r91")
                    c1, kc = cell(code, cbh, cbd, m1, u, "cruz05")
                    c1e, _ = cell(code, cbh, cbd, m1, min(u, EDGE), "cruz05")
                    c1w = max(r91, c1e) if kc >= 2 else c1
                    rule = 0.10 * u * 1000 / 60                                  # m/min
                    rows.append(dict(fuel=fname, cbd=cbd, m1=m1, u10=u, rule=rule, R91=r91, C1=c1, C1w=c1w, kind_r91=k91, kind_c1=kc,
                                     zone=bool(m1 <= 0.075 and u >= 30 and kc >= 2)))
    z = [r for r in rows if r["zone"]]
    summ = {}
    for f in ("R91", "C1", "C1w"):
        q = np.array([r[f] / r["rule"] for r in z])
        med = float(np.median(q)); p10, p90 = (float(v) for v in np.percentile(q, [10, 90]))
        summ[f] = dict(n=len(q), median=round(med, 3), p10=round(p10, 3), p90=round(p90, 3),
                       agrees=bool(0.74 <= med <= 1.35 and p10 <= 1.0 <= p90))
        for fuel in FUELS:
            qq = np.array([r[f] / r["rule"] for r in z if r["fuel"] == fuel])
            summ[f][fuel] = round(float(np.median(qq)), 3) if len(qq) else None
    # CBD sensitivity of C1 in the zone: rate at CBD 0.30 over CBD 0.05, same fuel/moisture/wind, both torching
    key = lambda r: (r["fuel"], r["m1"], r["u10"])
    by = {}
    for r in z:
        by.setdefault(key(r), {})[r["cbd"]] = r["C1"]
    sens = [v[0.30] / v[0.05] for v in by.values() if 0.30 in v and 0.05 in v]
    summ["C1_cbd30_over_cbd05_median"] = round(float(np.median(sens)), 3) if sens else None
    # report-only: Pinelands night (1-h 8 %), SH8 CBD 0.09, U10 <= 30
    night = [r for r in rows if r["m1"] == 0.08 and r["fuel"] == "SH8" and r["cbd"] == 0.09 and r["u10"] <= 30]
    summ["pinelands_night_report_only"] = [{k: (round(v, 1) if isinstance(v, float) else v) for k, v in r.items() if k in ("u10", "rule", "R91", "C1", "C1w", "kind_c1")} for r in night]
    json.dump(dict(experiment="FireSim/EXP-2026-036", summary=summ, rows=rows), open(os.path.join(out, "exp036_result.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))
    chart(rows, summ, out)


def chart(rows, summ, out):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(16, 5.4), sharey=True)
    col = {"R91": "#1f77b4", "C1": "#d62728", "C1w": "#2ca02c"}
    for a, fuel in zip(ax, FUELS):
        a.fill_between(U10, 0.10 * U10 * 1000 / 60 * 0.74, 0.10 * U10 * 1000 / 60 * 1.35, color="0.85", label="10 % rule, ±35 % (reference)")
        a.plot(U10, 0.10 * U10 * 1000 / 60, color="k", lw=1.2, label="10 % of U10 (Cruz & Alexander 2019)")
        for f in ("R91", "C1", "C1w"):
            for cbd, ls in ((0.09, "-"), (0.20, "--")):
                rr = [r for r in rows if r["fuel"] == fuel and r["cbd"] == cbd and r["m1"] == 0.055]
                y = [r[f] if r["kind_c1"] >= 2 else np.nan for r in rr]
                a.plot([r["u10"] for r in rr], y, color=col[f], ls=ls, lw=1.6, label=f"{f}, CBD {cbd}" if fuel == "SH8" else None)
        a.axvline(32, color="0.5", lw=0.8, ls=":"); a.text(33, 5, "Cruz 2005\nfitted wind top", fontsize=7.5, color="0.4")
        a.set_title(f"{fuel} under canopy, 1-h moisture 5.5 % (modelled, one cell)", fontsize=10)
        a.set_xlabel("10-m open wind U10 (km/h)")
    ax[0].set_ylabel("crown head rate (m/min)"); ax[0].legend(fontsize=7.5, loc="upper left")
    fig.suptitle("EXP-2026-036: crown head rate vs wind. Zone medians (rate / rule): " +
                 ", ".join(f"{f} {summ[f]['median']:.2f}" for f in ("R91", "C1", "C1w")), fontsize=11)
    fig.text(0.01, 0.01, "Modelled one-cell values, FireSim 0.1.0 landscape.fields (flat, CC 0.5, CH 12 m). Reference: observed-fire rule of thumb, "
             "Cruz & Alexander 2019 Ann. For. Sci. 76:44 (n = 118, MAPE 42-54 % in dry fuel). Gaps = no torching.", fontsize=7.5)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    fig.savefig(os.path.join(out, "82_crown_rate_vs_wind_rule.png"), dpi=130)


if __name__ == "__main__":
    main(sys.argv[1])
