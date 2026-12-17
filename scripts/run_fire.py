"""Run one real fire and score it against its perimeters and building record.

python scripts/run_fire.py fires/camp_2018.json <data_root> <out_dir> [--candidate M1|M3] [--seeds N] [--hours H]
                           [--wind-scale 1.0] [--cell 10]

Candidates (gridzip-lab physics/PROTOCOL-FIRE.md): M1 = spread only (no embers, houses lit by flame only);
M3 = embers, house ignition and house-to-house spread. Ember and house numbers are the uncalibrated starting guesses
unless --params file.json gives others. Building labels are read only after the model has finished.
"""
import argparse, json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from firesim import __version__
from firesim.levelset import arrival
from firesim.embers import Spot
from firesim.structures import Structures
from firesim.real import Fire, overlap

ap = argparse.ArgumentParser()
ap.add_argument("cfg"); ap.add_argument("data"); ap.add_argument("out")
ap.add_argument("--candidate", default="M1"); ap.add_argument("--seeds", type=int, default=1); ap.add_argument("--seed-start", type=int, default=0, help="protocol A33: first seed (a long ensemble split into two runs, scored together by scripts/merge_seeds.py)"); ap.add_argument("--hours", type=float)
ap.add_argument("--max-minutes", type=float, default=110.0, help="wall-clock cap for the whole script; it stops itself")
ap.add_argument("--wind", default="stations"); ap.add_argument("--gust-share", type=float, default=0.0)
ap.add_argument("--wind-scale", type=float, default=1.0); ap.add_argument("--cell", type=float, default=10.0); ap.add_argument("--params")
ap.add_argument("--ember-wind", default="surface", choices=["surface", "80", "850", "blend"], help="protocol A10: wind that carries embers (HRRR only for 80 m and 850 hPa)")
ap.add_argument("--loft-mw", type=float, default=20.0, help="protocol A11, with --ember-wind blend: fireline intensity (MW/m) at which embers ride the 850 hPa wind fully")
ap.add_argument("--windsim", nargs="+", help="protocol A15, wind option W3: WindSim terrain_wind.npz files (one per inflow bearing); needs --wind hrrr")
ap.add_argument("--crown-lb", default="surface", choices=("surface", "r91c"), help="EXP-2026-025 CS1: r91c = crown-fire length-to-breadth 1 + 0.125 V (RP-438 eq. 10) in torching cells; surface = M5")
ap.add_argument("--shrub-rate", default=None, choices=("anderson15",), help="EXP-2026-025 AS: Anderson et al. 2015 shrubland rate in SH1-SH9 cells; default off = M5")
ap.add_argument("--crown-rate", default="r91", choices=("r91", "cruz05", "cruz05c"), help="protocol A25: crown fire rate once a cell torches; r91 = Rothermel 1991 with Scott and Reinhardt (default), cruz05 = Cruz, Alexander and Wakimoto 2005 (setting C1); cruz05c = A26 setting C2, conifer timber only, inputs held to the fitted range")
ap.add_argument("--ember-source", default="fli", choices=("fli", "fuel", "mass", "fuel-after-event"), help="protocol A27/A28/A31: what sets how many embers a burned cell throws; fli = its fireline intensity (default), fuel = the fuel it consumes at the surface rate (E1), mass = the heat per area it releases at the fixed rate --r-ref (E2), fuel-after-event = fli before the wind-event cut hour (A17/A24 rule), fuel from it on (E3)")
ap.add_argument("--r-ref", type=float, help="protocol A28 setting E2: the reference rate (m/min) that turns heat per area into the ember-count intensity")
ap.add_argument("--hold-flame", type=float, help="protocol A22 held-edge rule H2: flame length (m) under which a cell does not carry fire in that hour; omitted = rule off")
ap.add_argument("--hold-form", default="cell", choices=("cell", "flank"), help="EXP-2026-024: cell = M5's H2/H3 (a held cell does not burn); flank = H2f (a held cell keeps its head rate, loses flanks and back)")
ap.add_argument("--hold-op", type=float, help="EXP-2026-029 H3o: with --hold-after-event, the hold starts at the earlier of the wind-event cut and the first local mean solar time of this hour (e.g. 6) at least --hold-op-min hours after ignition (the next operational period); omitted = A24 cut only (M5)")
ap.add_argument("--hold-op-min", type=float, default=12.0, help="EXP-2026-029: hours after ignition before the operational-period start can apply")
ap.add_argument("--hold-after-event", action="store_true", help="protocol A24 rule H3: --hold-flame only from the end of the wind event (A17's cut on the HRRR box wind)")
ap.add_argument("--fuel-disturbance", choices=("ads",), help="protocol A32 setting F1: ads = LANDFIRE's insect-and-disease fuel rules (Fuel Rulesets Database, LF 2016 Remap) on cells the USFS aerial detection survey maps as mountain pine beetle mortality; omitted = fuels as LANDFIRE maps them")
ap.add_argument("--urban-fuel", choices=("fm9", "fm9n"), help="protocol A43 setting U1: fm9 = FBFM 91 cells on LANDFIRE Developed-Low/-Medium/-Open Space burn as Anderson FM9; A44 setting U1b: fm9n = the same, but embers cannot light those cells (FlamMap's convention, Moran et al. 2025); omitted = towns non-burnable (M5)")
ap.add_argument("--neighbour-kernel", choices=["exp", "nist"], default="exp", help="protocol A41: house-to-house step; exp = M5, nist = setting N1")
ap.add_argument("--house-survival", type=float, help="protocol A35 setting S1: P(loss | lit) = s for every house (M5: 0.7121, fitted on the four calibration fires); omitted = every lit house lost")
ap.add_argument("--tg1", action="store_true", help="protocol A52 fix F1 (A49 TG1): a lit house lights burnable cells within 15 m")
ap.add_argument("--curing", help="protocol A52 fix F2 (C1 + LF1b): npz with key curing (%%) on the fire's 30 m grid; grass rate x phi_C, embers do not light cells under 20 %%")
ap.add_argument("--lb-form", default="r91", choices=("r91", "anderson", "fbp_grass"), help="FAST-LOOP LB1 (sandbox LB-S1): fire length-to-breadth; r91 = Rothermel 1991 (M5); anderson = Anderson 1983 / Finney 1998 eq. 13, U in m/s, cap 8; fbp_grass = Canadian FBP grass on open 10 m wind, no cap")
ap.add_argument("--cr1", action="store_true", help="protocol A52 fix F3 (CR1): torching canopy 30-100 m from a house adds embers to it")
ap.add_argument("--creek-fuel", type=float, help="FAST-LOOP FL3: FBFM 91 cells within this many metres of a DEM channel (>= 30 km2) burn as SH5/TU5 where the EVT in or beside them is riparian or shrub; omitted = off")
ap.add_argument("--creek-lines", default="nhd", choices=("nhd", "dem"), help="FAST-LOOP FL3: stream lines for --creek-fuel: nhd = named NHD streams (default), dem = D8 channels >= 30 km2")
ap.add_argument("--ag-green", help="FAST-LOOP FL9 AG1: A47 npz; agricultural EVT cells that A47 calls green (curing < 20 %%) get live-green moisture 1.2/1.2 and no ember ignitions; omitted = off")
ap.add_argument("--ign-snap", type=float, help="FAST-LOOP FL2: start at the nearest cell of a >= 20-cell burnable patch within this many metres when the ignition cell is not burnable or in a smaller patch; omitted = off")
ap.add_argument("--road-cross", type=float, help="protocol A8 road rule R1: flame length (m) at which thin road lines burn; omitted = rule off")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=os.path.dirname(os.path.abspath(__file__))).stdout.strip()
dirty = bool(subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, cwd=os.path.dirname(os.path.abspath(__file__))).stdout.strip())
t_start = time.time()
fire = Fire(a.cfg, a.data, a.cell)
T = (a.hours or fire.hours) * 60.0
fuel_dist = None
if a.fuel_disturbance:                                          # A32: before the road rule and everything that reads the fuels
    fuel_dist = fire.use_fuel_disturbance(a.fuel_disturbance, a.data)
    print("fuel disturbance F1:", json.dumps(fuel_dist), flush=True)
urban = None
if a.urban_fuel:                                                # A43: after A32's fuels, before the road rule
    urban = fire.use_urban_fuel(a.urban_fuel, a.data)
    print("urban fuel U1:", json.dumps(urban), flush=True)
creek = None
if a.creek_fuel:                                                # FAST-LOOP FL3: after A43's fuels, before the road rule
    creek = fire.use_creek_fuel(a.creek_fuel, a.data, a.creek_lines)
    print("creek fuel FL3:", json.dumps(creek), flush=True)
ag = None
if a.ag_green:                                                  # FAST-LOOP FL9 AG1
    ag = fire.use_ag_green(a.ag_green, a.data)
    print("ag green AG1:", json.dumps(ag), flush=True)
ign_snap = None
if a.ign_snap:                                                  # FAST-LOOP FL2: after every fuel change
    ign_snap = fire.use_ign_snap(a.ign_snap)
    print("ignition snap FL2:", json.dumps(ign_snap), flush=True)
wind_check = None
if a.wind == "hrrr":
    fire.use_hrrr(gust_share=a.gust_share)
    wind_check = fire.hrrr_vs_stations()
    for r in wind_check:
        print("HRRR against station:", r, flush=True)
if a.windsim:
    fire.use_windsim(a.windsim)
if a.ember_wind != "surface":
    fire.use_ember_wind("850" if a.ember_wind == "blend" else a.ember_wind)
if a.road_cross is not None:
    fire.use_roads(a.road_cross)
    print(f"road rule R1 on: {int(fire.thin.sum())} thin cells, L_cross {a.road_cross} m", flush=True)
if a.curing:
    fire.use_curing(a.curing)
    print(f"curing C1 on: {a.curing}, cells under 20 %: {int((fire.curing < 20).sum())}", flush=True)
params = json.load(open(a.params)) if a.params else {}
print(f"grid {fire.ny} x {fire.nx} at {fire.cell} m, grid north is {fire.convergence:.1f} deg clockwise of true north", flush=True)
for h in range(0, fire.hours, 3):
    sp, to = fire.wind(h); t, rh, stick = fire.met[h]; m = fire.moist[h]
    print(f"hour {h:2d}: wind 20 ft mean {sp.mean():.1f} max {sp.max():.1f} m/s, temp {t:.0f} F, RH {rh:.0f} %, dead moisture {m[0]*100:.1f}/{m[1]*100:.1f}/{m[2]*100:.1f} %", flush=True)
bx, by, barea, label, extra = fire.buildings()
print(f"buildings {len(bx)}", flush=True)
kw = dict(wind_scale=a.wind_scale)
prov = fire.provider(**kw)
burnable = (fire.slice(0, **kw)["rate"] > 0) & ~np.repeat(np.repeat(fire.thin, fire.k, 0), fire.k, 1)   # embers cannot light a road
if a.urban_fuel == "fm9n":                                      # A44 U1b: embers cannot light a town cell
    burnable &= ~np.repeat(np.repeat(fire.fuel == 9, fire.k, 0), fire.k, 1)
if a.lb_form != "r91":
    fire.lb_form = a.lb_form; fire._cache = {}; fire._coarse = {}
    print(f"fire shape: {a.lb_form} (FAST-LOOP LB1)", flush=True)
if a.crown_lb != "surface" or a.shrub_rate is not None:
    fire.use_thin_canopy(a.crown_lb, a.shrub_rate); prov = fire.provider(**kw)
    print(f"thin canopy: crown_lb {a.crown_lb}, shrub_rate {a.shrub_rate} (EXP-2026-025)", flush=True)
if a.crown_rate != "r91":
    fire.use_crown_rate(a.crown_rate); prov = fire.provider(**kw)
    print(f"crown rate: {a.crown_rate} (protocol A25 C1)", flush=True)
if a.hold_flame is not None:                                   # after `burnable`: embers may still light a held cell
    hold_from = 0
    if a.hold_after_event:                                     # A24: H3, the rule waits for the end of the wind event
        from wind_event import cut_hour
        hold_from = cut_hour([float(fire.wind(h)[0].mean()) for h in range(fire.hours)])[0]
        if a.hold_op is not None:                              # EXP-2026-029 H3o: crews hold weak edges from the next operational period
            from firesim.suppression import op_start_hour
            op = op_start_hour(fire.t0, float(fire.cfg["ignition"]["lon"]), a.hold_op, a.hold_op_min)
            print(f"H3o: wind-event cut hour {hold_from}, operational-period start hour {op}", flush=True)
            hold_from = min(hold_from, op)
    fire.use_hold(a.hold_flame, hold_from, a.hold_form); prov = fire.provider(**kw)
    print(f"held-edge rule {'H3' if a.hold_after_event else 'H2'} on: flame under {a.hold_flame} m does not carry fire from hour {fire.hold_from}", flush=True)
lost = np.zeros(len(bx)); t_sum = np.zeros(len(bx)); causes = np.zeros(5); arr0 = None; stats = []
pers = fire.perimeters()
pers = [p for p in pers if p[0] <= T + 1e-6]                  # only outlines inside the run window
sat = [p for p in pers if p[2] != "GeoMAC"] or pers          # A7: the latest satellite (else incident) perimeter in the window
fit_per = max(sat, key=lambda p: p[0]) if sat else None
share = np.zeros((fire.ny30, fire.nx30))
blend = a.ember_wind == "blend"
ewind = (fire.lookup("wind", **kw), fire.lookup("wind_to", **kw)) if blend else (fire.lookup("ewind", **kw), fire.lookup("ewind_to", **kw))
ekw = dict(aloft=(fire.lookup("ewind", **kw), fire.lookup("ewind_to", **kw)), i_loft=a.loft_mw) if blend else {}
stopped = None
if a.ember_source == "mass" and not a.r_ref:
    raise SystemExit("--ember-source mass needs --r-ref (protocol A28)")
def ember_n():
    """The intensity field that sets how many embers a cell throws (A27 E1, A28 E2), or None (E0: fli itself)."""
    if a.ember_source == "fuel":
        return fire.lookup("fli_ember", **kw)
    if a.ember_source == "mass":
        base = fire.lookup("hpa_ember", **kw); k_ = a.r_ref / 60.0
        class _Sc:
            def __init__(self, o): self.o = o
            def __getitem__(self, rc): return self.o[rc] * k_
        return lambda s: _Sc(base(s))
    if a.ember_source == "fuel-after-event":
        from firesim.embers import switch_at
        return switch_at(ember_cut, fire.lookup("fli", **kw), fire.lookup("fli_ember", **kw))
    return None
ember_cut = None
if a.ember_source == "fuel-after-event":                     # A31: the same cut H3 uses (scripts/wind_event.py)
    from wind_event import cut_hour
    ember_cut = int(cut_hour([float(fire.wind(h)[0].mean()) for h in range(fire.hours)])[0])
    print(f"ember source E3: by fireline intensity before hour {ember_cut}, by fuel consumed from it on", flush=True)
phi0 = fire.start_phi()
lit_seed = []                                              # A33: each seed's lit houses, for per-seed scores
for seed in range(a.seed_start, a.seed_start + a.seeds):
    t1 = time.time()
    if a.candidate == "M1":
        st = Structures(bx, by, barea, fire.cell, seed=seed, k_s=0.0, brands=0.0, **params.get("houses", {}))
        sp = Spot(fire.cell, fire.lookup("fli", **kw), *ewind,
                  burnable, seed=seed, structures=st, gen=0.0, **ekw)
    else:
        st = Structures(bx, by, barea, fire.cell, seed=seed, **{**params.get("houses", {}), "kernel": a.neighbour_kernel,
                                                              **({"veg_r": 15.0} if a.tg1 else {})})
        up = lambda a_: np.repeat(np.repeat(a_, fire.k, 0), fire.k, 1)
        fx = {}
        if a.curing:
            fx.update(green=up(fire.curing < 20.0), p_ign_green=0.0)
        if a.ag_green:                                         # FL9 AG1: LF1b on the green fields (with --curing too)
            g = up(fire.ag_green); fx["green"] = (fx["green"] | g) if "green" in fx else g; fx["p_ign_green"] = 0.0
        if a.cr1:
            fx.update(cr1=dict(kind=fire.lookup("kind", **kw), cbd=up((fire.cbd > 0).astype(np.float32))))
        sp = Spot(fire.cell, fire.lookup("fli", **kw), *ewind,
                  burnable, seed=seed, structures=st, **ekw, **params.get("embers", {}),
                  fli_n=ember_n(), gate_fli=a.ember_source == "mass", **fx)
    live = {}                                              # the arrival so far, kept for a partial result if the cap stops seed 0
    def watched(t0_, t1_, arr_, phi_, r_, c_, sp=sp, state={"h": -1}):
        live.update(arr=arr_, t=t1_, embers=int(sp.n_thrown), spots=int(sp.n_spots))
        if time.time() - t_start > a.max_minutes * 60:
            raise TimeoutError(f"stopped by --max-minutes {a.max_minutes} at simulated hour {t1_ / 60:.1f} of seed {seed}")
        if int(t1_ // 60) > state["h"]:
            state["h"] = int(t1_ // 60)
            km2 = float((arr_ <= t1_).sum() * fire.cell ** 2 / 1e6)
            live.setdefault("hourly", []).append(dict(hour=state["h"], km2=round(km2, 2), embers=int(sp.n_thrown), spot_fires=int(sp.n_spots)))
            print(f"  seed {seed} hour {state['h']:2d}: {time.time() - t1:6.0f} s, area {km2:.1f} km2, embers {sp.n_thrown}, spot fires {sp.n_spots}", flush=True)
        return sp(t0_, t1_, arr_, phi_, r_, c_)
    try:
        if phi0 is None:
            arr, _ = arrival(prov, fire.hours, None, fire.cell, fire.ignitions(), T, spot=watched)
        else:                                              # A18: lit over the whole start outline at minute 0
            arr, _ = arrival(prov, fire.hours, None, fire.cell, [], T, spot=watched, phi0=phi0)
            arr[phi0 <= 0] = 0.0
    except TimeoutError as e:                              # keep the seeds that finished; say so in the result
        print(e, flush=True)
        if seed == a.seed_start:                           # write what the first seed reached: arrival to the stop and the outlines inside it
            if "arr" in live:
                tz = live["t"]; ap = np.where(live["arr"] <= tz, live["arr"], np.inf)
                a30p = ap[fire.k // 2::fire.k, fire.k // 2::fire.k]
                np.savez_compressed(os.path.join(a.out, "arrival_seed0_partial.npz"), arrival_min=a30p.astype(np.float32),
                                    left=fire.left, bottom=fire.bottom, res=fire.res, crs=str(fire.crs), stop_min=tz)
                outl = []
                for mins, mask, name in pers:
                    if mins <= tz:
                        j, _ = overlap(a30p <= mins, mask); mk = float((a30p <= mins).sum() * fire.res ** 2 / 1e6); ok = float(mask.sum() * fire.res ** 2 / 1e6)
                        outl.append(dict(source=name, hours=mins / 60, observed_km2=ok, model_km2=mk, ratio=mk / ok if ok else None, jaccard=j))
                    else:
                        outl.append(dict(source=name, hours=mins / 60, reached=False))
                json.dump(dict(stopped=str(e), stop_hours=tz / 60, seed=0, embers=live["embers"], spot_fires=live["spots"], hourly=live.get("hourly", []),
                               outlines=outl, commit=commit, crown_rate=a.crown_rate, crown_lb=a.crown_lb, shrub_rate=a.shrub_rate, lb_form=a.lb_form, fuel_disturbance=a.fuel_disturbance, fuel_disturbance_stats=fuel_dist, house_survival=a.house_survival, neighbour_kernel=a.neighbour_kernel, urban_fuel=a.urban_fuel, urban_fuel_stats=urban, creek_fuel=creek, ign_snap=ign_snap, ag_green=ag, ember_source=a.ember_source, ember_cut=ember_cut, r_ref=a.r_ref, hold_flame=a.hold_flame, hold_form=a.hold_form, hold_from=getattr(fire, "hold_from", None), cell=fire.cell, wind_source=a.wind, gust_share=a.gust_share, wind_scale=a.wind_scale), open(os.path.join(a.out, "result_partial.json"), "w"), indent=1)
                print("partial result for seed 0 written (result_partial.json, arrival_seed0_partial.npz)", flush=True)
            raise SystemExit("no seed finished; seed 0 partial written")
        stopped = f"{e}; scored on the {seed - a.seed_start} seed(s) that finished, {a.seeds} were asked for"; a.seeds = seed - a.seed_start
        break
    l = np.isfinite(st.t_ign); lit_seed.append(l.copy()); lost += l; t_sum[l] += st.t_ign[l]; causes += np.bincount(st.cause[l], minlength=5)
    stats.append(dict(seed=seed, seconds=round(time.time() - t1, 1), burned_km2=float(np.isfinite(arr).sum() * fire.cell ** 2 / 1e6),
                      houses_lit=int(l.sum()), embers=int(sp.n_thrown), spot_fires=int(sp.n_spots)))
    print(stats[-1], flush=True)
    if fit_per is not None:
        b30 = arr[fire.k // 2::fire.k, fire.k // 2::fire.k] <= fit_per[0]
        share += b30; stats[-1]["jaccard_fit_perimeter"] = overlap(b30, fit_per[1])[0]
        print("  overlap at fit perimeter", stats[-1]["jaccard_fit_perimeter"], flush=True)
    if arr0 is None:
        arr0 = arr
    if True:                                               # every seed's arrival (A19: rescoring needs all seeds)
        np.savez_compressed(os.path.join(a.out, f"arrival_seed{seed}.npz"), arrival_min=arr[fire.k // 2::fire.k, fire.k // 2::fire.k].astype(np.float32),
                            left=fire.left, bottom=fire.bottom, res=fire.res, crs=str(fire.crs))
from firesim.structures import loss_given_lit
p_model = loss_given_lit(lost / a.seeds, a.house_survival)    # A35 S1
# ---- scoring: nothing below feeds back into the model
k = fire.k; a30 = arr0[k // 2::k, k // 2::k]
per = []
for mins, mask, name in pers:
    j, s = overlap(a30 <= mins, mask)
    per.append(dict(source=name, hours=round(mins / 60, 2), observed_km2=float(mask.sum() * fire.res ** 2 / 1e6),
                    model_km2=float((a30 <= mins).sum() * fire.res ** 2 / 1e6), jaccard=j, sorensen=s))
    print(per[-1], flush=True)
det = []
for mins, dr, dc in fire.detections():                     # A11 first-night check, seed 0: detections on or within 190 m of modelled fire
    b = a30 <= mins; w = 6
    pad = np.pad(b, w)
    near = np.array([pad[r:r + 2 * w + 1, c:c + 2 * w + 1].any() for r, c in zip(dr, dc)])
    det.append(dict(hours=round(mins / 60, 2), detections=int(len(dr)), share_on_modelled_fire=float(near.mean()), model_km2=float(b.sum() * fire.res ** 2 / 1e6)))
    print("detections", det[-1], flush=True)
res = dict(fire=fire.cfg["name"], role=fire.cfg["role"], candidate=a.candidate, firesim=__version__, commit=commit, dirty=dirty, seeds=a.seeds, seed_start=a.seed_start, stopped_early=stopped,
           hours=T / 60, cell=fire.cell, wind_scale=a.wind_scale, wind_source=a.wind, gust_share=a.gust_share, road_cross=a.road_cross, hold_flame=a.hold_flame, hold_form=a.hold_form, hold_from=getattr(fire, 'hold_from', None), crown_rate=a.crown_rate, crown_lb=a.crown_lb, shrub_rate=a.shrub_rate, lb_form=a.lb_form, fuel_disturbance=a.fuel_disturbance, fuel_disturbance_stats=fuel_dist, house_survival=a.house_survival, neighbour_kernel=a.neighbour_kernel, urban_fuel=a.urban_fuel, urban_fuel_stats=urban, creek_fuel=creek, ign_snap=ign_snap, ag_green=ag, ember_source=a.ember_source, ember_cut=ember_cut, r_ref=a.r_ref, windsim=[os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(p)))) for p in a.windsim] if a.windsim else None,
           windsim_hours=dict(used=fire._ws.hours_used, kept_hrrr=fire._ws.hours_kept) if a.windsim else None, ember_wind=a.ember_wind, loft_mw=a.loft_mw if blend else None, hrrr_vs_stations=wind_check, params=params, convergence_deg=fire.convergence,
           weather=[dict(hour=h, temp_f=fire.met[h][0], rh=fire.met[h][1], stick=fire.met[h][2], moist=fire.moist[h]) for h in range(fire.hours)],
           runs=stats, perimeters=per, detections=det, seconds=round(time.time() - t_start, 1))
known = label >= 0
if known.any():
    y = label[known]; p = np.clip(p_model[known], 0.005, 0.995)
    bits = float(-(y * np.log2(p) + (1 - y) * np.log2(1 - p)).mean())
    base = float(y.mean()); pb = np.clip(base, 0.005, 0.995)
    bits0 = float(-(y * np.log2(pb) + (1 - y) * np.log2(1 - pb)).mean())
    o = np.argsort(p_model[known], kind="stable"); r = np.empty(len(o)); r[o] = np.arange(1, len(o) + 1)
    # rank AUC with ties averaged
    pm = p_model[known]; u, inv = np.unique(pm, return_inverse=True); mean_rank = np.bincount(inv, r) / np.bincount(inv); r = mean_rank[inv]
    n1 = y.sum(); n0 = len(y) - n1
    auc = float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else None
    res["buildings"] = dict(n=int(known.sum()), destroyed_observed=int(n1), destroyed_model_mean=float(p_model[known].sum()),
                            bits_per_building=bits, bits_same_fire_rate=bits0, auc=auc,
                            cause_share=dict(flame=causes[1] / max(causes.sum(), 1), ember=causes[2] / max(causes.sum(), 1), neighbour=causes[3] / max(causes.sum(), 1)),
                            note="bits_same_fire_rate uses this fire's own destroyed fraction (not baseline B0, which uses the calibration fires' pooled fraction)")
    if fit_per is not None:                                    # protocol A7 fitting score
        q = np.clip(share / a.seeds, 0.005, 0.995); m = fit_per[1]
        area_bits = float(-(np.log2(q[m]).sum() + np.log2(1 - q[~m]).sum()))
        res["fit"] = dict(perimeter=fit_per[2], hours=fit_per[0] / 60, area_bits_per_building=area_bits / int(known.sum()),
                          score=bits + area_bits / int(known.sum()), note="protocol A7: bits per building + area bits / buildings; lower is better")
        fb = float(np.clip(m.mean(), 0.005, 0.995)); cell0 = float(-(m.mean() * np.log2(fb) + (1 - m.mean()) * np.log2(1 - fb)))
        res["fit"].update(bits_per_cell=area_bits / m.size, bits_per_cell_no_skill=cell0, building_ratio=bits / bits0, area_ratio=area_bits / m.size / cell0,
                          score_a8=bits / bits0 + area_bits / m.size / cell0,
                          note_a8="protocol A8: building bits / own-rate bits + cell bits / mapped-share bits; 2.0 = no skill, lower is better")
        print("fit", res["fit"], flush=True)
    print(res["buildings"], flush=True)
np.savez_compressed(os.path.join(a.out, "buildings.npz"), x=bx, y=by, p_model=p_model, label=label, lit_seed=np.array(lit_seed, bool).reshape(-1, len(bx)),
                    t_mean=np.where(lost > 0, t_sum / np.maximum(lost, 1), np.nan), **{k_: v for k_, v in extra.items()})
json.dump(res, open(os.path.join(a.out, "result.json"), "w"), indent=1, default=float)
# ---- chart
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    ext = [0, fire.nx30 * fire.res / 1000, 0, fire.ny30 * fire.res / 1000]
    fig, ax = plt.subplots(1, 2, figsize=(17, 8), dpi=140)
    hrs = np.where(np.isfinite(a30), a30 / 60.0, np.nan)
    ax[0].imshow(np.where(burnable[k // 2::k, k // 2::k], 0.95, 0.8), cmap="gray", vmin=0, vmax=1, extent=ext, origin="lower")
    cf = ax[0].contourf(hrs, levels=np.linspace(0, T / 60, 9), cmap="inferno", extent=ext, origin="lower", alpha=.9)
    if pers:
        mins, mask, name = max([p for p in pers if p[0] <= T + 90] or pers[:1], key=lambda p: p[0])
        ax[0].contour(mask.astype(float), levels=[0.5], colors=["#1e88e5"], linewidths=2, extent=ext, origin="lower")
        ax[0].plot([], [], color="#1e88e5", lw=2, label=f"mapped perimeter at {mins / 60:.0f} h ({name})")
    iy, ix = fire.ignitions()[0][:2]
    ax[0].plot(ix * fire.cell / 1000, iy * fire.cell / 1000, "w*", ms=14, mec="k", label="ignition")
    ax[0].legend(loc="upper left", fontsize=9); ax[0].set_title(f"Modelled fire arrival, first {T / 60:.0f} hours ({a.candidate})"); ax[0].set_xlabel("km"); ax[0].set_ylabel("km")
    fig.colorbar(cf, ax=ax[0], shrink=.7, label="hours after ignition")
    ax[1].imshow(np.where(burnable[k // 2::k, k // 2::k], 0.95, 0.8), cmap="gray", vmin=0, vmax=1, extent=ext, origin="lower")
    cat = np.where(label == 1, np.where(p_model >= 0.5, 0, 1), np.where(p_model >= 0.5, 2, 3))
    for c, col, lab in ((3, "#9e9e9e", "stood, model says stands"), (2, "#fbc02d", "stood, model says lost"), (1, "#1e88e5", "lost, model says stands"), (0, "#c62828", "lost, model says lost")):
        m = (cat == c) & (label >= 0)
        ax[1].scatter(bx[m] / 1000, by[m] / 1000, s=1.5, c=col, label=f"{lab} ({m.sum():,})", linewidths=0)
    ax[1].legend(loc="upper left", fontsize=9, markerscale=6); ax[1].set_title("Buildings: record against model"); ax[1].set_xlabel("km")
    ax[1].set_xlim(ax[0].get_xlim()); ax[1].set_ylim(ax[0].get_ylim()); ax[1].set_aspect("equal")
    fig.suptitle(f"{fire.cfg['name']} ({fire.cfg['role']} fire), FireSim {__version__} {commit[:7]}, {a.candidate}, {a.seeds} run(s). Wind: {a.wind}, gust share {a.gust_share}. No suppression modelled.", fontsize=12)
    fig.savefig(os.path.join(a.out, "map.png"), bbox_inches="tight")
except Exception as e:                                           # the chart never blocks the numbers
    print("chart failed:", repr(e))
print("done", res["seconds"], "s")
