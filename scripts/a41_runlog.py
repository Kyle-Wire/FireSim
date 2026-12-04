"""PROTOCOL-FIRE A41: RUNLOG.md, every N1 seed that failed and was rerun (cause, simulated hour at the 115-minute cap),
beside whether any M5 seed on the same fire was capped. Also writes runlog.json for a41_report.py.

python scripts/a41_runlog.py <runs_root> results/a41

run.sh reruns a seed whole when it ends without result.json, a cap included; the M5 runs it is compared with kept a
capped seed as a partial result. A rerun uses the same seed number, so the same random draws: only the time it took
differs. Kept beside the result (coordinator note, 2 Dec 2026).
"""
import glob, json, os, re, sys

runs, d = sys.argv[1:3]
ORDER = ["marshall_2021", "east_troublesome_2020", "almeda_2020", "tubbs_2017", "camp_2018", "eaton_2025", "palisades_2025"]
CAL_M5 = None
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def m5_capped(fz):
    out = []
    if fz in ("almeda_2020", "eaton_2025", "palisades_2025"):
        for p in sorted(glob.glob(os.path.join(REPO, "results", "a38", fz, "runs", f"{fz}_M5_72h_s[0-9]", "result.json"))):
            r = json.load(open(p))
            if r.get("stopped_early"):
                out.append(dict(seed=os.path.basename(os.path.dirname(p)), stopped_early=r["stopped_early"]))
        return dict(source=f"results/a38/{fz}/runs (8 one-seed runs)", capped=out, checked=len(glob.glob(os.path.join(REPO, "results", "a38", fz, "runs", f"{fz}_M5_72h_s[0-9]"))))
    import numpy as np
    m = json.loads(str(np.load(os.path.join(runs, "a35_tables", f"{fz}.npz"))["meta"]))
    r = json.load(open(os.path.join(runs, m["run"], "result.json")))
    if r.get("stopped_early"):
        out.append(dict(seed="ensemble", stopped_early=r["stopped_early"]))
    return dict(source=f"runs/{m['run']} (one 8-seed run)", capped=out, checked=1)


LOGS = "".join(open(os.path.join(d, f), errors="replace").read() for f in ("run.log", "run_resume.log", "run_resume2.log", "run_resume3.log") if os.path.exists(os.path.join(d, f)))
R = {}
for fz in ORDER:
    rr = []
    for p in sorted(glob.glob(os.path.join(runs, f"{fz}_M5N1_s[0-9]_failed[0-9]"))):
        k, t = re.findall(r"_s(\d)_failed(\d)$", p)[0]
        txt = open(os.path.join(p, "stdout.txt"), errors="replace").read() if os.path.exists(os.path.join(p, "stdout.txt")) else ""
        cap = re.findall(r"stopped by --max-minutes ([0-9.]+) at simulated hour ([0-9.]+)", txt)
        rr.append(dict(seed=int(k), try_=int(t), cause=("115-minute cap" if cap else ("memory watchdog stop (WSL MemAvailable under 3 GB; run.sh kills the seed)"
                                                                if f"{fz} seed {k}: memory watchdog stop" in LOGS else "no result.json (see stdout.txt)")),
                       simulated_hour_at_stop=float(cap[0][1]) if cap else None,
                       kept_try_seconds=(json.load(open(os.path.join(runs, f"{fz}_M5N1_s{k}", "result.json")))["seconds"]
                                         if os.path.exists(os.path.join(runs, f"{fz}_M5N1_s{k}", "result.json")) else None)))
    R[fz] = dict(n1_reruns=rr, m5=m5_capped(fz))
json.dump(R, open(os.path.join(d, "runlog.json"), "w"), indent=1)
L = ["# A41 run log: N1 seeds rerun, and M5 seeds capped", "",
     "run.sh reruns a seed whole when it ends without a result (the 115-minute cap included); the M5 runs kept a capped seed as a partial result. "
     "A rerun uses the same seed number, so the same random draws: only wall time differs. Written by `scripts/a41_runlog.py`.", "",
     "| Fire | N1 seed | Try | Cause | Simulated hour at stop | Kept try, seconds | Any M5 seed capped on this fire |", "|---|---|---|---|---|---|---|"]
for fz in ORDER:
    m = R[fz]["m5"]; mc = ("none" if not m["capped"] else "; ".join(f"{c['seed']}: {c['stopped_early']}" for c in m["capped"])) + f" ({m['source']})"
    if not R[fz]["n1_reruns"]:
        L.append(f"| {fz} | none | - | - | - | - | {mc} |")
    for r in R[fz]["n1_reruns"]:
        h = "-" if r["simulated_hour_at_stop"] is None else f"{r['simulated_hour_at_stop']:.1f}"
        L.append(f"| {fz} | {r['seed']} | {r['try_']} | {r['cause']} | {h} | {r['kept_try_seconds'] or 'not yet'} | {mc} |")
L += ["", "## Pauses", "",
      "- 1 Dec 2026 21:58Z to about 2 Dec 01:47Z: WSL disk compaction. `pause_at_boundary.sh` wrote the shared hold after Camp seed 5 was saved; the chain was relaunched after (log `run_resume.log`). No seed was cut.",
      "- 2 Dec 2026 17:07Z: Eaton seed 6 stopped by the memory watchdog when another session's WindSim benchmark took WSL memory; run.sh waited at its gate for 21 GB free and reruns the seed.",
      "- 3 Dec 2026 09:00Z to 21:00Z (planned, coordinator note 2 Dec 19:04Z): no new seeds while an InSAR run needs about 18 GB. `pause_window.sh` lets a running seed finish "
      "(or the memory watchdog stop it, preferred over InSAR), stops run.sh before the next seed, and relaunches it at 21:00Z (log `run_resume2.log`). The shared no-wsl hold is not used, so InSAR is not blocked.",
      "- 3 Dec 2026 21:00Z: the relaunch refused at run.sh's own seal (\"model code moved beyond A41\", run_resume2.log): HEAD now carries the A43/A44 U1 option code "
      "(firesim/urban.py, real.py, rothermel.py, data/urban_fuels.csv; defaults unchanged), and run.sh allows only firesim/structures.py to differ from FREEZE. "
      "Nothing has run since; Eaton seeds 6-7 and Palisades 0-7 wait for a decision (owner made flood the single priority on 3 Dec).",
      "- 4 Dec 2026 (coordinator note 13:01Z): seal widened to allow firesim/urban.py, real.py, rothermel.py, data/urban_fuels.csv and scripts/run_fire.py. Checked first: "
      "run.sh passes no --urban-fuel; since the last A41 seed's commit (b2ba7e9) these files only add the --urban-fuel option (use_urban_fuel, applied only when the flag is given), "
      "the result fields that record it, and FM9 as fuel number 9 in the fuel table, a number no LANDFIRE FBFM40 cell carries (codes 91-99 and 101-204). "
      "So the command's path is unchanged; nothing was rerun to show it. Chain relaunched the documented way (log run_resume3.log)."]
open(os.path.join(d, "RUNLOG.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n"); print("\n".join(L))
