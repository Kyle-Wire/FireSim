# Sandbox cases: answers fixed before the code ran (23 Nov 2026)

Closed scenes with known answers. Each case states its expected answer and pass rule here first. Failures are
reported as results in `sandbox/REPORT.md`.

| case | scene | expected answer | pass rule |
|---|---|---|---|
| S1 circle | flat, uniform fuel, no wind, head rate R = 10 m/min, point ignition, 10 m cells | arrival time = distance / R | at 200 points between 300 m and 1500 m, max relative error ≤ 3 %, mean ≤ 1.5 % |
| S2 ellipse | as S1 with wind giving length-to-breadth 3 toward +x | from the ignition point (rear focus) rate at angle θ off the heading is R(1−e)/(1−e cos θ), e = sqrt(LB²−1)/LB | head, flank (90°) and back distances at t = 60 min within 3 % of 600 m, 600(1−e) m and 600(1−e)/(1+e) m; area within 5 % of π a b with a = 600/(1+e), b = a/LB |
| S3 barrier | S1 with a 30 m wide non-burnable strip with one 50 m gap | fire reaches behind the strip only through the gap; arrival at a point behind = shortest path through the gap / R | no cell in the strip burns; arrival at 5 points behind within 3 % |
| S4 wind shift | S2 for 30 min, then wind turns 90° to +y at the same speed | along +x from ignition the head reaches 300 m at 30 min; the old flank becomes the head: the point (0, y) for y beyond the 30-min flank is reached at 30 + (y − y_flank30)/R min | both within 4 % |
| S5 slowness jump | left half R = 10, right half R = 2 m/min, no wind, ignition 300 m left of the line | arrival at a point on the normal through the ignition, 200 m past the line = 30 + 100 min | within 3 % |
| S6 spotting off = S1 | spotting switched on with ember count 0 | bit-identical to S1 | exact |
| S7 ember jump | S3 with no gap (full strip), embers on with a fixed 100 m throw downwind and ignition probability 1 | fire crosses the strip only by embers; first arrival behind the strip = arrival at the launch cell + stated flight delay | strip never burns; crossing time within one ember time step |

## Embers and houses (answers and rules fixed 23 Nov 2026, before `firesim/embers.py` and `firesim/structures.py` ran)

S6 and S7 above are the ember cases. Houses are points with a footprint area; they do not burn by the level set.

| case | scene | expected answer | pass rule |
|---|---|---|---|
| S8 no houses = S1 | S1 with the house layer on and zero houses, embers on with count 0 | bit-identical to S1 | exact |
| S9 house chain | 20 houses in a row on non-burnable ground, 10 m edge to edge, house 0 lit at t = 0; neighbour ignition set certain inside 15 m and impossible beyond, delay 5 min, no embers | house n lights at 5 n min; a second row 60 m away never lights | exact times; second row all unlit |
| S10 neighbour odds | 4,000 separate pairs of houses 12 m edge to edge, one of each pair lit, k_s = 1.5, d_s = 10 m | fraction of second houses lit = 1 - exp(-k_s exp(-12/10)) = 0.3635 | within 3 binomial standard errors (0.0228) |
| S11 flame reach | S1 fuel with a line of 30 houses at 100 m spacing set in a 20 m non-burnable ring, so no house touches flame; flame hazard on (k_f, d_f), embers off | every house has the same chance p = 1 - exp(-k_f E), E summed by the code over the burning cells within reach; the chance printed by the code for one house, checked against 400 runs | lit fraction over 30 houses x 400 seeds within 3 standard errors of p; with k_f = 0 no house lights |
| S12 hardening | a 12 x 12 block of houses 8 m apart downwind of an S2 fire with embers on; all houses at ember factor 1.0, then all at 0.5 (same 200 seeds) | fewer houses lost with the factor at 0.5 | mean houses lost lower at 0.5; with factor 0 and flame and neighbour hazards off, none lost |
| S13 spot window | S7 scene with a random ember throw, 10 seeds, spot fires lit by the local window and by the whole-grid rule | the same fire | burned area within 1 % and arrival at 200 points within 2 % (median), per seed |
| S13b spot window, same spots | added 23 Nov after S13 failed and before S13b ran. What had been seen: in S13 the two rules drew different embers once the fires differed by a cell, so S13 compared two random fires, not two rules (seed 3 was identical, seeds 0 and 2 differed by about 10 % in area). S13b records the spot fires of the window run (place and time) and replays that same list under both rules, 10 seeds | the same fire | burned area within 1 % and arrival at 200 points within 2 % (median), per seed |
| S14 road line | added 24 Nov under protocol A8, before it ran. GR2 grass on a 30 m fuel map, 10 m solver cells, flat, wind 6 m/s toward +x, 90 min. A north-south line of code 91 one 30 m cell wide at x = 300 m and a second line two cells wide at x = 600 m, both across the whole map. Road rule R1 off, on with L_cross = 0, on with L_cross = 50 m (above any grass flame) | off and 50 m: nothing east of the first line burns, and off is bit-identical to a run made without the road code. L_cross = 0: bit-identical to the same scene with the first line removed (fire passes it as GR2), and nothing east of the two-cell line burns | exact |

## Synthetic landscapes (answers and rules fixed 23 Nov 2026, before these ran)

Kyle asked for synthetic simulations "to see how it holds up". Moisture D2L2 (6, 7, 8, 60, 90 %) unless stated.

| case | scene | expected answer | pass rule |
|---|---|---|---|
| Y1 slope | GR2 grass on a plane rising 30 % toward +x, no wind, 5 m cells | head runs upslope at R0 (1 + phi_s) from `rothermel.spread`; back and flank rates follow the ellipse for that effective wind | arrival 300 m upslope within 4 % |
| Y2 wind across slope | GR2, plane rising 30 % toward +y, 20-ft wind 6 m/s toward +x | the farthest burned point from the ignition at 30 min lies along the vector sum of the wind and slope terms, at distance R_head x 30 | direction within 4 degrees, distance within 5 % |
| Y3 cell size | 12 random landscapes (seeds 0-11), 4 km square: fuel in patches on 30 m blocks drawn from GR2, GR4, GS2, SH5, TU5, TL3, TL8 and non-burnable; rolling hills; wind 6 m/s; 60 min. Solver run at 30, 15, 10 and 5 m cells on the same 30 m fuel map | 5 m is the reference | at 10 m: burned area within 5 % (median over landscapes) and 15 % (worst); arrival time at 200 burned points within 5 % (median of medians). 15 m and 30 m are reported, no rule |
| Y4 more wind | the 12 landscapes at 4 and 8 m/s, 10 m cells | stronger wind never burns less | burned area at 8 m/s >= at 4 m/s on all 12; no non-burnable cell ever burns; a rerun is bit-identical |
| Y5 wetter fuel | the 12 landscapes at dead moisture 6/7/8 and 10/11/12 %, 10 m cells | wetter fuel never burns more | area (wet) <= area (dry) on all 12 |

## House-to-house sandbox (answers and rules fixed 1 Dec 2026, before `sandbox/houses.py` ran)

Why: the blind score (gridzip-lab FINDINGS-FIRE A36) and the A39 compressor search found that real house loss follows
whether neighbours burned (r 0.59 to 0.94) while M5's own neighbour signal does not match it (0.04 to 0.53), and that
spacing came out with the opposite sign to the research, which may be a footprint artifact (outlines mapped after the
fires). Research rule (project rule 10): research, compressor, then a small sandbox, then real fires. Sources opened by
the research thread (`/mnt/project-files/model-research/WIND-FIRE-GROUND-RESEARCH.md`): NIST IR 8436 (a burning wall
lights a neighbour by radiation out to 9.6 m, eaves 8.3 m, at 4 m/s wind, embers excluded) and Zamanialaei et al. 2025
(structure separation is the strongest driver of loss). House layer = `firesim/structures.py` with M5's priors
(k_s 1.5, d_s 10 m, r_s 50 m, tau_s 15 min, u_ref 0 so no wind term). No level-set fire and no embers unless stated.

| case | scene | expected answer | pass rule |
|---|---|---|---|
| H1 code check | 4,000 separate pairs at each edge distance 2, 4, 6, 8, 10, 12, 15, 20, 30, 40 m, one of each lit | lit share = 1 - exp(-k_s exp(-d/d_s)) | every distance within 3 binomial standard errors |
| H2 research reach | H1's curve against NIST IR 8436 | radiation lights a close neighbour often and does not reach past about 10 m without embers | **research pass** if share at <= 6 m >= 0.8 and at >= 15 m <= 0.05. Predicted: M5 **fails** both (0.71 at 2 m, 0.56 at 6 m; 0.28 at 15 m, 0.07 at 30 m; arithmetic corrected before any run) |
| H3 wind | H1 at 20-ft wind 0 and 10 m/s (u_ref as M5) | NIST: wind lengthens the reach downwind | **research pass** if share downwind at 10 m rises with wind. Predicted: M5 **fails** (no wind term, u_ref 0) |
| H4 block cascade | 15 x 15 blocks of 150 m2 houses on bare ground at edge spacing 5, 10, 20 and 40 m, centre house lit, 200 seeds, 24 h | research: near-total loss at 5 m, little beyond the first ring at 20 m and none past the first house at 40 m | **research pass** if mean share lost >= 0.9 at 5 m, <= 0.05 at 20 m and <= 0.01 at 40 m. Predicted: 5 m passes; 20 m **fails** (M5's step reaches 20 to 50 m, so blocks near critical); 40 m passes or nearly |
| H5 own neighbour signal | H4's 10 m block with a wind-driven fire from the west edge (S2-type fuel strip, embers on, 100 seeds) | if the house step works as a cascade, M5's own neighbour signal (share of houses within 30 m lit before) tracks its own losses | reported: correlation per seed, median. Predicted >= 0.6: the A39 gap is where M5 lights houses, not the cascade mechanism |
| H6 footprint artifact | 3,000 houses on a random town (spacing 3 to 40 m); truth: loss = logistic(a - 1.0 ln(SSD / 10 m)); then a share q of destroyed houses loses its outline (never rebuilt) and SSD is re-measured as A39 did (record point to nearest remaining outline); logistic refit, 50 towns | the refit slope is near -1.0 at q = 0 and turns positive as q grows | **artifact confirmed** if median slope within 0.2 of -1.0 at q = 0 and > 0 at q = 0.6. Predicted: confirmed |

H2 to H4 compare M5 with research, not code with itself: a research fail is a finding for the next model amendment,
not a code bug. H6 tests the A39 explanation only; it changes no model.

## N1 house step sandbox (answers and rules fixed 1 Dec 2026, under gridzip-lab PROTOCOL-FIRE A41, before N1 ran)

| case | scene | expected answer | pass rule |
|---|---|---|---|
| H7 N1 reach | H1's pairs with `neighbour_kernel="nist"`, wind 0, 4 and 10 m/s, second house downwind and (at 10 m/s) upwind | p = 0.95 exp(-(d/d_r)^4), d_r = 9.6 m at <= 4 m/s and upwind, 9.6 x 2.5 = 24 m downwind at 10 m/s | code: every share within 3 SE of p; research: share >= 0.8 at <= 6 m and <= 0.05 at >= 15 m (wind <= 4 m/s); downwind share at 15 m higher at 10 m/s than at 4 m/s; upwind at 10 m/s same as calm |
| H8 N1 town | H5's town fire with N1, same seeds | the cascade now carries town losses | reported: own-neighbour correlation, mean lost, share lit by neighbours. Predicted correlation >= 0.3 |
| H4b N1 blocks | H4's blocks with N1, calm | 5 m burns out; 20 and 40 m stay at the first house | share lost >= 0.9 at 5 m, beyond-first <= 0.05 at 20 m and <= 0.01 at 40 m |

## Burnable town fuel sandbox (answers and rules fixed 2 Dec 2026, under gridzip-lab PROTOCOL-FIRE A43, before U1 is coded)

Why: N1 failed A41 (worse on 4 of 5 fires). Where the modelled front reaches a town, house AUC is 0.76 to 0.89; where it
does not (East Troublesome, Almeda) it is 0.43 to 0.53, and Almeda's seeds either die at ignition (6 of 8) or run 25 to 36
times too far. Research (A43): Rothermel systems treat towns as nonburnable (FBFM 91); Moran et al. 2025 (IJWF 34,
WF24132) give a burnable urban fuel whose nearest stock match is Anderson FM9 (hardwood litter), against a mean urban
spread of 0.81 km/h over seven fires. U1 burns FBFM 91 cells whose LANDFIRE EVT is Developed-Low, -Medium or -Open Space
as FM9. FM9's parameters are taken only from sources opened and quoted in `docs/sources/fuels/`.

| case | scene | expected answer | pass rule |
|---|---|---|---|
| U1 town rate | flat 6 km x 3 km of U1 town cells, 10 m solver cells, 20-ft wind 17.8 m/s (64 km/h, Moran's very-low case), moisture D1L1 (3, 4, 5, 30, 60 %), line ignition at the upwind edge, no houses, no embers | head rate near Moran's 0.81 km/h target | **pass** if head rate is within 0.40 to 1.22 km/h (target +- 50 %); also reported at 15.6 m/s, low moisture (Moran 56 km/h case). Predicted: pass |
| U2 field next to town | a 90 m square of GR2 grass with the ignition at its centre, surrounded by town cells, 20-ft wind 12 m/s toward +x, D1L1, embers on, 8 seeds, 3 h | M5: the grass burns out and the fire stops at the town edge unless a brand lands in burnable fuel; U1: the fire continues into the town | **pass** if under U1 burned area at 3 h > 1 km2 in >= 7 of 8 seeds. Reported: M5 seeds that die. Predicted: M5 dies in most seeds, U1 passes |
| U3 grass to town | 1 km of GR2 then 3 km of town (houses of 150 m2 at 10 m edge spacing on town cells), line ignition at the grass's upwind edge, 20-ft wind 15 m/s, D1L1, embers and houses on, 8 seeds, 4 h | M5: the front stops at the town edge and the town burns only by brands and the house step; U1: the front crosses the town | **pass** if under U1 the front's median arrival 1 km inside the town comes within 2.5 h of reaching the edge, and houses lost under U1 >= under M5 in every seed. Reported: M5's arrival at the same line (none if it never gets there) |
| U4 nonburnable kept | U1's scene with a 60 m river and a 40 m Developed-High strip across the run | water and Developed-High never burn; a front with no embers stops at them | **pass** if no water or Developed-High cell burns and, with embers off, nothing burns past the strip |

U1 to U3 compare U1 with research and with M5; U4 is a code check. A fail is a finding for A43, written up before step 5.

### What U1 to U4 showed (run 2 Dec 2026, c294598; `sandbox/results_town_u1.json`, chart 29_town_fuel_sandbox.png)

U1 passed (0.86 km/h at 64 km/h, very dry; 0.51 km/h at 56 km/h, dry). U2 **failed**: under U1 the fire survived in 8 of 8
seeds (M5 died in 8 of 8 at 0.008 km2) but reached only 0.66 to 0.69 km2 in 3 h, under the 1 km2 bar; the bar was set
without working out the ellipse at that wind, and it stands. U3 passed its rule, but under U1 the front crossed 1 km of
town in a median 22 min (about 2.7 km/h), three times the research pace of 0.81 km/h, and every house burned in every
seed: embers landing on burnable town cells start spot fires everywhere ahead of the front. U4 passed. U1 does not go
to the fires.

## Town fuel without ember spot fires, U1b (answers and rules fixed 2 Dec 2026 under PROTOCOL-FIRE A44, before U1b ran)

U1b = U1's fuel, but embers cannot light a town (FM9) cell; they still light houses and wildland cells, and a burning
house still lights its cell. This is FlamMap's convention as Moran et al. 2025 describe it (no spotting into urban cells).

| case | scene | expected answer | pass rule |
|---|---|---|---|
| U5 grass to town, U1b | U3's scene and seeds with U1b | the front crosses the town near the research pace: 1 km at 0.81 km/h is 74 min | **pass** if the median time to cross 1 km of town is 37 to 111 min (74 min +- 50 %) and houses lost under U1b >= under M5 in every seed. Predicted: pass, near 70 min (FM9 alone gives 0.86 km/h at 64 km/h; U5's wind is 54 km/h, so a little slower) |
| U6 field in town, U1b | U2's scene and seeds with U1b | the fire does not die at the field's edge | **pass** if burned area at 3 h > 0.1 km2 (over 10 times the field) in >= 7 of 8 seeds. Predicted: pass |

## Fire cycle 1 cases (answers and rules fixed 6 Dec 2026 under gridzip-lab PROTOCOL-FIRE A52, before any of F2-F4 or D1 is coded)

Written in the thread "Run fire cycle 1 triage"; built and run by the FireSim thread. Each fix's switch off must give a
result bit-identical to M5 on its scene. TG-S1 (F1, A49) already passed and is rerun unchanged at integration. Every
case here and above is the regression suite: at integration it runs with all switches on and all off.

| case | fix | scene | expected answer | pass rule |
|---|---|---|---|---|
| LF-S2 cured corridor, green fields, curing gate | F2 (C1 + LF1b) | LF-S1 exactly (A47), with the green tag replaced by a curing map: strip 90 % curing, fields 10 % (green) | fire runs the strip, does not creep into the green fields: φC(10 %) = 0, so green GR cells carry no herbaceous spread and embers cannot light them | **pass** if (1) outside/strip burned area <= 0.25 in >= 7 of 8 seeds; (2) head arrival 5 km down the strip within 10 % of C1-off (strip curing 90 % gives φC 1.03, so near-equal); (3) curing map all 100 % gives a bit-identical arrival grid to M5. Report beside it fields at 30 % curing (φC 0.026: predicted ratio under 0.25) and at 60 % (φC 0.56: predicted above 0.25). Predicted: pass |
| CR-S1 tree ring around a block | F3 (CR1) | TG-S1's 20 m block, g 0.30, embers on; two runs per seed: (a) a 70 m wide ring of TU5 timber understory (CBH 2 m, CBD 0.15) from 30 to 100 m upwind of the first house column, (b) the same ring as GR1 | houses behind torching canopy get more embers and are lost more often | **pass** if (1) houses lost (a) / (b) is between 1.2 and 4 (median over 8 seeds; Knapp et al. 2021's canopy-ring direction, size my choice); (2) CR1 off: (a)/(b) equals M5's on the same seeds bit for bit; (3) with the ring 150 to 220 m away (outside 100 m), CR1 on equals CR1 off on houses lost within 2 %. Predicted: pass, ratio near 1.5 |
| CAL-S1 house calibration recovers a planted map | F4 (S2) | 6 synthetic fires from `firesim.synth` (seeds 40-45, never used) with 2,000 houses each; truth: a house lost with p = σ(a + b·logit(lit share) + c·ln(1 + d_wild/100 m)), a −0.4, b 0.8, c −0.6; M5's lit share per house from 8 seeds | S2 fitted leave-one-fire-out recovers the map and beats one share s | **pass** if (1) refit a, b, c each within 0.15 of truth; (2) held-out bits per house lower than S1's (one share) on >= 5 of 6 fires; (3) S2 off = S1 exactly. Predicted: pass |
| REF-S1 mis-timed outlines (D1 regression) | D1 (R-QA) | the stored A38 outline tables of Eaton and Palisades and A34's of Camp | the rule flags shapes whose stamp is shared with a different-sized outline or that shrink | **pass** if usable outlines are exactly: Eaton the 4.3 h ODA outline only; Palisades the 11.5 h ODA outline only; Camp GeoMAC 3.35 h, 9.45 h and FEDS 20.08 h (FEDS 6.95 h flagged). Matches gridzip-lab `physics/fire/a52_outline_qa.json` |

Fix S2, fixed now (F4): a house's loss probability is p = σ(a + b·logit(clip(lit share, 0.01, 0.99)) + c·ln(1 + d/100 m)),
d = distance from the house to the nearest burnable non-urban fuel cell (B2's reading), fitted by maximum likelihood on
the DEV fires leave-one-fire-out, then on all DEV fires for the frozen candidate. Lit share = share of seeds in which the
model lights the house (S1 uses lit/unlit per seed times s). Off: S1 with s = 0.7121.
Fix CR1, fixed now (F3): when a cell with canopy (CBD > 0) within 100 m of a house torches or crowns, the house's ember
count gains that cell's E3 ember output × exp(−d/50 m) for d in 30-100 m (the ring; under 30 m TG1 and M5 cover it).
The 50 m decay is my choice, stated beside every result.

### LF-S2 amendment (6 Dec 2026, 9:45 AM ET, before LF-S2 runs; FireSim thread's check of the numbers)
- The φC values written above were wrong. With φC = 1.036 / (1 + 103.989 e^(−0.0996 (C − 20))): φC(90) = 0.944 (not
  1.03), φC(60) = 0.353 (not 0.56), φC(30) = 0.026 (right). Rule 2 (head within 10 % of C1-off) stands as written. The
  60 % report line's prediction becomes "uncertain" (was "above 0.25").
- Rule 3 becomes: **no curing map** gives a bit-identical arrival grid to M5. φC(100) = 0.99999, so a 100 % map cannot
  be bit-identical; its difference from M5 is reported beside the result, not scored.
- Recorded choice (FireSim thread): φC multiplies the rate on GR (101-109) and GS (121-124) cells only; LF1b uses
  C < 20 % on any burnable cell.

### F5 CC15 (answers and rules fixed 6 Dec 2026, 10:35 AM ET, under PROTOCOL-FIRE A52c, before CC15 is coded)
Lead: A50 house search, canopy cover within 15 m of the footprint (held out 7/7, sign 5/7, on M5 and U1b offsets).
Kept separate from CR1 because CR-S1's rule was fixed and is running; CR1 stays 30-100 m.
Fix CC15: when a canopy cell (CBD > 0) whose edge lies within 15 m of a house torches or crowns, the house lights if
the edge-to-edge distance is at most that cell's flame length as FireSim already computes it for crown fire; otherwise
the cell adds its E3 ember output to the house unchanged by distance. Off: bit-identical to M5.

| case | scene | expected answer | pass rule |
|---|---|---|---|
| CC-S1 trees at the house | TG-S1's 20 m block, g 0.30, embers on, TG1 off; per seed two runs: (a) every second house column has a 10 m wide TU5 canopy patch (CBH 2 m, CBD 0.15) 3 to 13 m upwind of each house, (b) the same patches as GR1 | houses with a torching tree beside them are lost more | **pass** if (1) houses lost in patched columns (a)/(b) between 1.2 and 4 (median over 8 seeds); (2) CC15 off equals M5 bit for bit on (a); (3) with CBH raised to 20 m (no torching), CC15 on equals off on houses lost within 2 %. Predicted: pass, ratio near 1.6 |

## Fire cycle 2 cases (answers and rules fixed 8 Dec 2026, 7:50 AM ET, under gridzip-lab PROTOCOL-FIRE A55, before F4b or F5b is coded)

| case | fix | scene | expected answer | pass rule |
|---|---|---|---|---|
| CAL-S2 single share recovered | F4b (S1 refit on all DEV fires) | CAL-S1's six synthetic fires (seeds 40-45), with truth replaced by "lost with s = 0.55 if the model lights it, else 0" | the fit recovers s | **pass** if fitted s is within 0.02 of 0.55, and F4b off equals S1 with s 0.7121 exactly. Predicted: pass |
| CC-S2 30 m canopy edge | F5b (CC30) | TG-S1's 20 m block on 30 m fuel cells (each split 3 × 3 on the 10 m solver grid); one 30 m column of TU5 (CBH 2 m, CBD 0.15) 5 m upwind of every second house column, GR1 elsewhere; embers on, TG1 off, 8 seeds | M5 at 30 m underweights a torching edge; CC30 closes the gap | **pass** if (1) CC30 off: houses lost in canopy columns / grass columns < 1.2 (if ≥ 1.2, F5b stays out, no further run); (2) CC30 on: ratio 1.2-4; (3) CBH 20 m: on equals off within 2 %. Predicted: (1) near 1.0, (2) near 1.6 |

## Fast-loop corridor case (answers and rules fixed 10 Dec 2026, 9:40 AM ET, before the scene is coded or run)
Lead: FL0 + docs/research/FL_corridor.md. Almeda's burned houses hug the Bear Creek greenway (a blackberry strip coded as
town by LANDFIRE) and I-5. FL3 (town cells next to named streams as shrub) did nothing on Almeda alone, because the fire
never leaves its in-town start.

| case | scene | expected answer | pass rule |
|---|---|---|---|
| COR-S1 valley corridor | 2.6 km × 5 km valley town (FBFM 91) on 10 m cells, houses on a 10 m-spacing grid (the TG-S1 layout), one 50 m wide strip along the valley axis through the middle, wind 15 m/s along the strip, live L1, embers on, M5 house rules (S1 not applied: lit = lost). Ignition in town 150 m beside the strip near the upwind end. (a) strip = SH7 (147), ignition snapped to the nearest burnable cell (FL2 rule); (b) strip = FBFM 91 (as LANDFIRE codes the greenway), no snap; (c) strip SH7, no snap. 8 seeds | (a) the fire runs the strip and burns the houses next to it, and town far from the strip mostly survives; (b) the fire dies in town; (c) whether it escapes depends on embers | **pass** if, for (a), median over seeds: (1) the strip burns to 4 km downwind within 4 h; (2) houses within 200 m of the strip lost ≥ 25 %; (3) houses beyond 1 km lost ≤ 5 %; and (4) for (b), houses lost ≤ 1 %. Reported, not scored: (c) seeds that escape, and the strip pace. Predicted: (1)(2)(4) pass, (3) uncertain (house-to-house spread may carry it sideways) |

### COR-S2 irrigated valley fields (answers and rules fixed 10 Dec 2026, 12:35 PM ET, before coding)
Lead: FL8. Almeda's runaway burned 24 km2 of agriculture in its first 6 h. The real fire was about 4 km2 at 5.5 h and
13 km2 final, and stayed a narrow valley strip (Wikipedia Almeda Drive Fire; IJPR, 8 Sep 2020 live updates). Rogue
Valley pasture and orchards are irrigated, so they are green in September. M5 burns them as cured grass.
Fix candidate AG1: on cells whose LANDFIRE EVT is agricultural (cropland, pasture, orchard), use the A47 live-green
moisture (fields green=, green_moist 1.2/1.2) and the LF1b ember rule (embers do not light them), only where the
pre-fire Landsat greenness map (A47) says green. Off = bit-identical.

| case | scene | expected answer | pass rule |
|---|---|---|---|
| COR-S2 irrigated fields | COR-S1 (a) (SH7 strip + snap, 15 m/s along the strip), but the land more than 300 m from the strip on both sides is GR2 fields instead of town (houses kept only within 300 m). (a) fields dry (M5); (b) fields green under AG1. 8 seeds, 4 h | dry fields carry the fire sideways out of the corridor; green fields hold it to the strip and the town next to it | **pass** if (1) the burned area more than 500 m from the strip in (b) is at most 10 % of (a)'s; (2) the strip still burns 4 km within 4 h in (b); (3) houses within 200 m of the strip lost in (b) are ≥ 25 %. Predicted: pass |

### LB-S1 fire shape at high wind (answers and rules fixed 10 Dec 2026, 9:00 PM ET, before the switch is coded)
Lead: FL8 reads (7448443). In Almeda's first 6 h, 90 % of the over-burn is flank, on both sides of the corridor. FireSim's
length-to-breadth is LB = 1 + 0.25 U (U = effective midflame wind, mph; Rothermel 1991), capped at 8 (landscape.py). FARSITE
and FlamMap use Anderson 1983: LB = 0.936 e^(0.2566 U) + 0.461 e^(-0.1548 U) - 0.397, capped at 8. That form reaches the
cap near 8.5 mph, where Rothermel's form gives about 3.
Switch LB1: `fields(..., lb_form="anderson")`, keeping the cap of 8. Off (default "r91") must be bit-identical. The real
Almeda shape (L/B about 30, from the triage thread's notes) is beyond either cap, so LB1 can only narrow the fire, not
match the real shape.

| case | scene | expected answer | pass rule |
|---|---|---|---|
| LB-S1 shape and corridor | (1) open GR2, 10 m cells, 15 m/s 20 ft wind, point ignition, 2 h, no embers, M5 vs LB1; (2) COR-S2 (a) (dry fields beside the SH7 strip, snap on), M5 vs LB1, 8 seeds | (1) the burn's L/B follows each formula at the scene's midflame wind; (2) LB1 narrows the sideways escape and leaves the strip pace unchanged | **pass** if (1) the measured L/B at 2 h is within 20 % of each form's value (capped); (2) the burned area more than 500 m from the strip with LB1 is ≤ 0.7 × M5's (median over seeds); (3) the strip's 4 km time with LB1 is within 10 % of M5's; (4) LB1 off is bit-identical to M5 on scene (1). Predicted: pass, (2) about 0.5 |

#### LB-S1 amendment (10 Dec 2026, 9:05 PM ET, before any LB-S1 output was read; the first run was stopped unread)
The CASES text above read Anderson's U as mph. Finney 1998 (RMRS-RP-4, eq. 13), as checked by the triage thread, defines U
as the effective midflame wind in **m/s**. Read in m/s, Anderson gives about 4.1 at scene (1), against M5's 4.4, so it
cannot narrow the fire. LB-S1 now has three arms, each with its expected L/B at scene (1) fixed now:
- `anderson` (U in m/s, as printed): about 4.1. This is the published form and the one that would be kept.
- `anderson_mph` (U in mph, not the printed form): 8, at the cap. It is reported only and cannot be kept.
- `fbp_grass`, Canadian FBP grass (ST-X-3 1992; Wotton et al. 2009): LB = 1.1 U10^0.464, where U10 is the open 10 m wind in
  km/h. It is taken here as the 20 ft wind × 1.15 (stated choice, no cap). Expected at scene (1): about 7.9.

Rule (1) applies to each arm against its own formula. Rules (2) and (3) are scored for `anderson` and for `fbp_grass`. Only
a published form that passes (2)-(4) may go into FL10. The triage thread's caution stands beside the result: no published
ellipse reaches Almeda's L/B of about 30, so any narrowing is partial.

### EM-S1 ember fan width (mechanics only; rules fixed 10 Dec 2026, 9:05 PM ET, before coding)
Lead: LB-S1 reading plus the triage thread's ember notes. sig_theta (0.2 rad) is an unfitted prior with no published anchor.
Scene: COR-S2 (a), dry fields beside the SH7 strip, snap on, 8 seeds; M5 vs sig_theta 0.1 and 0.05 (Spot kwarg).
**Pass (mechanics)** if sig_theta 0.1 gives a far burn (more than 500 m from the strip) ≤ 0.7 × M5's, with the strip's 4 km time within 10 %.
This only shows that the knob can move the sideways escape. Any real value must be tuned on fires (BO on Camp, Tubbs,
Eaton and Palisades), and the fast set decides under the amended rule. Predicted: pass.

## Ember-core calibration (lever 2; Kyle, 10 Dec 2026, 9:04 PM ET: "if the embers have never been tuned, that's a good place to start")
### EC-S1 planted recovery (answers and rules fixed 10 Dec 2026, 9:20 PM ET, before coding)
Can a small BO budget recover known ember settings from a house-loss and burned-area record? This must hold before we
spend CPU tuning on real fires.
- **Scene:** sandbox/town.py's synthetic town, with embers on.
- **Truth:** gen 6e-5, sig_theta 0.35, p_ign 0.15, house brands 8. The M5 priors are 2e-5 / 0.2 / 0.3 / 20.
- **Record:** each house's lost share over 8 truth seeds (100-107), plus the burned-cell share.
- **Score of a setting:** house bits per building of its 4-seed lost share (seeds 0-3, p clipped 0.02-0.98) against the truth shares, plus 1 − Jaccard of the cells burned in ≥ 50 % of seeds.
- **BO:** gridzip physlib bo_loop GP/EI, 24 evaluations, log-scaled gen and brands. Bounds: gen [5e-6, 2e-4], sig_theta [0.05, 0.6], p_ign [0.05, 0.6], brands [2, 60].

**Pass** if all four hold:
1. The M5 priors score worse than the truth settings on seeds 0-3 by at least 0.03. Otherwise the test cannot discriminate and is reported as such.
2. BO's best scores within 0.02 of the truth settings on seeds 0-3.
3. gen × p_ign at the best is within ×1.6 of the truth's 9e-6. The product is what is identifiable.
4. sig_theta at the best is within ±0.12 of 0.35.

Report brands alone, but do not score it.
Predicted: (1)-(3) pass; (4) uncertain.

### WD-S1 wind downscaling over terrain (answers and rules fixed 11 Dec 2026, 02:15Z, before `firesim/winddown.py` was written or run)
Lead: HRRR 3 km cannot see valley channelling, ridge speed-up or lee shelter (ET wind ×1.175 helped, FL1; Almeda's Bear Creek
valley axis runs about 309° while HRRR blows toward 320-330°, and the 4 h burn centroid sits about 16° right of the satellite
outline's on all 4 seeds). Two CPU methods, clean-room (`docs/research/WIND_DOWNSCALE.md`):
- `masscons`: a Sherman-type mass-consistent adjustment (minimum weighted change to the initial wind so that it conserves mass
  over the terrain), terrain-following grid, log initial profile (z0 0.1 m), vertical weight `alpha_v` (1 = neutral, as WindNinja;
  larger = vertical motion costs more = stable, flow goes around rather than over).
- `micromet`: Liston and Elder 2006 slope and curvature weights (gamma_s = gamma_c = 0.5, eta = 1000 m) plus the Ryan diverting angle.
Off (`--wind-down off`) never calls the module, so it is bit-identical.

Grid for every scene: 100 m cells, flat base at 0 m, inflow 8 m/s at 10 m, speeds read at 10 m above ground. Guideline source:
Taylor and Lee 1984 (Climatological Bulletin 18(2)): fractional speed-up at the crest ΔS = B h/L, B = 2 for 2-D ridges (and,
with h negative, the speed-down across valleys), 1.6 for 3-D hills; L = distance from crest to the upwind half-height point;
valid for h/L ≤ 0.5, slopes ≤ 0.35, near-neutral wind above about 6 m/s; valley directions can differ by 20-30° from the
flow above.

| part | scene | expected answer | pass rule (masscons, alpha_v = 1) |
|---|---|---|---|
| A ridge | 2-D Gaussian ridge across the flow, h = 150 m, s = 850 m (L = 1000 m, h/L = 0.15), 30 km box | crest ΔS = 2h/L = 0.30 | crest ΔS in [0.15, 0.375] (0.5-1.25 × guideline; mass-consistent models under-read hilltops, Forthofer et al. 2014) |
| A2 ridge height | A with h = 300 m (h/L = 0.30) | ΔS grows with h/L (linear guideline) | ΔS(300)/ΔS(150) in [1.6, 2.4] |
| B hill | axisymmetric Gaussian hill, h = 150 m, L = 1000 m | crest ΔS = 1.6 h/L = 0.24 | ΔS in [0.12, 0.30] |
| C0 valley, along | two parallel Gaussian ridges, axis along y (bearing 0°), crests at x = ±2 km, h = 450 m, s = 700 m, full height for abs(y) ≤ 8 km, Gaussian ends (s = 2 km) beyond; 30 km box. Inflow along the axis. Valley floor zone: abs(x) ≤ 300 m, abs(y) ≤ 4 km | the flow keeps its line | floor mean direction within 3° of the axis; floor speed ratio in [0.90, 1.15] |
| C90 valley, across | C0 terrain, inflow across the axis | crests speed up, floor sheltered | floor speed ratio ≤ 0.80; windward crest speed ratio ≥ 1.20 (crest = the line of the first ridge's top, abs(y) ≤ 4 km) |
| C30 valley, 30° off axis | C0 terrain, inflow toward bearing 30° | channelling: the floor wind turns toward the axis | floor mean direction ≤ 20° off the axis (turned by ≥ 10°), and the floor's along-axis component ≥ 0.85 × the inflow's |
| D mass | every masscons solve above | discrete divergence removed | final divergence norm ≤ 1e-6 × the initial one; flat terrain returns the input exactly |
| E runtime | 60 km × 60 km at 100 m (600 × 600), random Gaussian hills (seed 0, relief about 800 m), smooth sheared inflow | CPU minutes per fire-hour | one cold solve ≤ 300 s on this 4-core machine; a warm start for the next hour (inflow changed 10 %) ≤ 120 s |

MicroMet arm: the same rules A-C90 and C30 are scored and reported, not used to pick it. Reported only: masscons C30 at
alpha_v = 3 and 10 (stable), to show how much stability sets the turning.

Predicted: masscons passes D and E; A and B near the lower edge (a mass-consistent field behaves like potential flow, without
the inner-layer boost); C0, C90 pass; C30 marginal (15-20°). MicroMet passes A and B in magnitude only because its weights are
scaled to the domain's extremes, fails A2 (ratio about 1, no dependence on hill height) and fails C30 (its diverting angle
needs a slope, and a valley floor is flat).

## WUI-S1 town fuel map at 10 m (lever 1; rule fixed 11 Dec 03:58Z, before any code)
Scene: the COR-S1 valley scene (sandbox/corridor.py), with the strip and fields painted by the WUI_FUEL_MAP.md section 4.3
rules at 10 m. Arms for the 40 m riparian strip: SH5, SH7, SH9; plus a 30 m blocky version (mode of each 3x3 block) of
the SH7 map. Same wind, moisture and seeds as COR-S1/COR-S2.
Pass, all of:
(a) SH7 strip: the head covers 4 km along the strip in 29 min +/- 10 % (COR-S1 (a)).
(b) green turf and green pasture painted beside the strip: far burn (>500 m from the strip) = 0, as COR-S2 (b).
(c) the 30 m blocky map breaks the strip's burnable continuity in at least one place where the 10 m map does not, and its
    4 km strip time is at least 25 % slower or the head stops.
Choice rule (not pass/fail): Almeda's strip fuel = the arm whose 4 km time is closest to Almeda's reported pace along the
greenway (~10 km in 4 h, docs/research/FL_corridor.md), ties to SH7. Picked here, before any Almeda run.
