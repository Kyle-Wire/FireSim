# When a wildfire becomes a town fire: research for FireSim (5 Dec 2026)

Asked by Kyle on 5 Dec 2026: how fire spreads through towns once a wildfire reaches them, and how that becomes
building-to-building fire; how ignition and burning differ by building material; which open building data carry those
materials beyond the Microsoft and OpenStreetMap footprints; and whether WindSim can say how wind behaves in towns. The
goal is candidate terms for the compressor.

**Method.** Four research passes on 5 Dec, each opening its sources on the web (papers, NIST, USFS, IBHS, FEMA, Cal Fire
pages). Numbers are as the sources state them. **[2nd]** marks a number read through a later paper rather than the
original. **[mine]** marks my own arithmetic or reading. Sources that would not open are listed under Gaps. Quotes are
under 15 words.

**Already in FireSim (do not redo).**
- A40: house spacing on pre-fire outlines.
- A41: N1, a radiant house-to-house kernel from NIST IR 8436 (p = 0.95 exp(-(d / 9.6 m)^4)). It was not kept.
- A43/A44: U1/U1b, town cells burned as FM9 litter. U1b is running now.
- A45: town cells are where M5 misses (lead, 7/7 on sign).

---

## 1. How fire moves through a town

**Embers are the missing pathway, not radiation.**
- Purnomo et al. 2024 (IJWF 33 WF24102, https://connectsci.au/wf/article/33/10/WF24102/22187/) modelled radiation and
  flame contact between houses. "Radiation and DFC cannot alone be responsible for the reported spread rates."
- Without embers, spread stops beyond 30 m separation. A "minimum of 40 m separation is required to prevent interface
  spread".
- This explains why N1, a radiant kernel alone, did not help.

**Share of losses by pathway, where it was measured:**
- Waldo Canyon 2012 (NIST TN 1910, https://nist.gov/news-events/news/2015/11/nist-study-colorado-wildfire-shows-actions-can-change-outcomes):
  "only 48 of the destroyed homes were ignited directly from the wildfire". The other 296 came from house-to-house
  cascades, so 86 % [mine].
- The Trails, Witch/Guejito 2007 (NIST TN 1635, https://nvlpubs.nist.gov/nistpubs/Legacy/TN/nbstechnicalnote1635.pdf):
  embers were involved in 55 of 74 losses. Flame contact between houses was not significant: only 2 pairs were closer
  than 13.5 m.
- Canberra 2003 (Duffy, [2nd] via TN 1635): 50 % embers only, 35 % embers plus radiation, 10 % radiation only.
- Marshall 2021 (IBHS conflagration white paper, https://ibhs.org/suburban_wildfire_conflagration_whitepaper): "embers
  produced by structural fuels became the dominant mechanism".
- Eaton 2025 (IBHS early insights, https://ibhs.org/wp-content/uploads/2025-LAFires-EarlyInsights-FINAL.pdf): radar saw
  embers 1-3 miles downwind, mainly from structures.

**Spread rates inside towns (calibration targets).**

| Fire | Observed | Source |
|---|---|---|
| The Trails 2007 | 9.0 km/h through wildland, then 0.35 km/h (about 5.8 m/min) inside the community; new structure fires peaked at 22 per hour | NIST TN 1635 |
| Camp 2018 | "7 miles in 90 minutes"; 30 spot fires in town in 40 min (45 per hour); spots ran 40 min ahead of the front; the front "hung up" for hours in places | Maranghides, NIST slides 2023 (https://wires.aqrc.ucdavis.edu/sites/g/files/dgvnsk11061/files/inline-files/CAMP%20FIRE%20WIRES%20MARANGHIDES%20NIST.pdf) |
| Eaton 2025 | ignition 18:18; about 1,000 structures destroyed by about 10:30 the next day (about 60 per hour [mine]) | IBHS early insights |
| Marshall 2021 | "over 1,000 structures were lost in just twelve hours" | IBHS white paper |
| Oakland 1991 (Hiller Highlands) | "All homes in this neighborhood were ignited within 16 minutes" | IBHS white paper |

**When the fire hands over from vegetation to buildings (spacing).**
- IBHS on Eaton and Palisades:
  - Separate ignitions occurred at 30-70 ft (9-21 m) between structures.
  - A conflagration took hold at 8-14 ft (2.4-4.3 m).
  - 27 % of Palisades Village homes were under 10 ft apart.
- IBHS on Marshall:
  - Sagamore homes were under 9 ft apart: ignition was "nearly guaranteed" once a neighbour lit.
  - McCaslin homes were about 30 ft apart, but about 60 % vegetation cover and fences on about 70 % of homes bridged
    the gaps.
- FEMA's Marshall assessment team: "Provide a minimum spacing of 30 feet between structures"
  (https://www.usfa.fema.gov/blog/fema-mitigation-assessment-team-releases-first-report-in-the-aftermath-of-a-wildfire/).
- Knapp et al. 2021, Paradise (https://research.fs.usda.gov/download/treesearch/65039.pdf):
  - Survival was 0.058 where the nearest destroyed structure was under 18 m away, and 0.354 over 18 m.
  - 73.6 % of homes were under 18 m.
  - The count destroyed within 100 m was among the strongest predictors.
- Syphard et al. 2012 (PLoS ONE, https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0033954): loss was
  "most likely at low to intermediate structure densities" under ordinary fires. IBHS says dense areas lose more under
  extreme ones. A sign that flips with wind is what a compressor term should test.
- Kenny et al. 2026 ([2nd], Cal Poly release, https://www.calpoly.edu/news/cal-poly-study-finds-building-density-was-strongest-predictor-home-loss-2025-la-fires):
  building density per hectare was the strongest predictor of loss in Eaton and Palisades.

## 2. City-fire models and their formulas

**Hamada (1951/1969)** ([2nd], Takatani, ISEC 2016, https://www.isec-society.org/ISEC_PRESS/ASEA_SEC_03/pdf/AAE-1_v3_13.pdf;
the PDF text is partly garbled, so read the original before use):
- Minutes for fire to reach the next house downwind: t = (3 + 3a/8 + 8d/D) / (1 + 0.1v + 0.007v²).
  - a = mean house length (m), d = gap (m), v = wind (m/s).
  - Upwind the denominator is 1 + 0.002v²; sideways, 1 + 0.005v².
- Limit distance downwind: D = 1.15(5 + 0.5v)·ε. ε = 1, 1.5, 3, 5 at under 10, 10-30, 30-60 and over 60 min.
- Town spread rate ≈ (a + d)/t. Scaled by the mix of wooden and fire-resistant buildings (that factor's exact form is
  unreadable in the copy).
- Purnomo 2024 matches Hamada within 20 % without embers.

**Himoto & Tanaka 2008** (FSJ 43:477). Not opened. Its firebrand landing model, as used in SWUIFT (Szasdi-Bardales et al.
2024, FSJ 143:104076, https://par.nsf.gov/servlets/purl/10537975, [2nd]):
- Downwind distance is lognormal, σ = 0.3, median about 30·v m (my reading of a garbled glyph).
- Crosswind offset is normal, σ = 4.85.

**SWUIFT** (Masoudvaziri et al. 2021; described in Szasdi-Bardales 2024):
- Structures burn as 10 × 10 × 3 m compartments, in 5-minute steps.
- "Burning vegetation cells contribute to the fire spread only by firebrand generation."
- Validated on Witch, Guejito and Tubbs spread rates.

**Purnomo et al. 2024:**
- Radiation q″ = 0.35·HRR/(4πR²), zero beyond 100 m.
- Ignition at a cumulative flux-time product of 10,500 kJ/m², scaled by combustibility (0.1-1).
- A combustible share of 0.5 cuts spread rate by up to 50 %.

**Mahmoud & Chulahwat 2018** (Sci. Rep., https://pmc.ncbi.nlm.nih.gov/articles/PMC6006360):
- P_ignite = 1 − (1 − P_conv)(1 − P_rad)(1 − P_ember).
- Each pathway is weighted by cos θ, where θ is the angle between the wind and the house-to-house line (zero beyond 90°).
- Calibrated on Oakland 1991; embers dominate at high wind.

**Lee & Davidson 2008** (14 WCEE, https://www.iitk.ac.in/nicee/wcee/article/14_13-0014.PDF):
- View-factor radiation from footprints; window flames (Law & O'Brien); roofs burn as tilted pool fires.
- Firebrands released only when a building is fully developed.

**Cousins et al. 2002** (NZSEE, https://www.nzsee.org.nz/db/2002/Paper54.PDF):
- Spontaneous ignition at 30 kW/m²: 3 m from one burning cell, never beyond 12 m.
- Piloted ignition at 12.5 kW/m², downwind only, 5-25 min after ignition, wind over 20 km/h.
- Brands only above 30 km/h, up to 45 m.
- Static form: buffer each footprint by half the critical gap and burn connected clusters.

**NZFS Report 80** (Thomas, Heron & Baker 2008,
https://fireandemergency.nz/assets/Documents/Research-and-reports/Report-80-Urban-Fire-Spread-Models.pdf): a cell burns
7.5 min growing, 40 min at full intensity and 12.5 min decaying.

## 3. How a house ignites and burns, by material

**Radiant ignition.**

| Item | Number | Source |
|---|---|---|
| Wood products, critical flux for piloted ignition | 10-13 kW/m² | Wood Handbook ch. 18, FPL GTR-190 (https://research.fs.usda.gov/download/treesearch/37415.pdf) |
| Solid wood, time to ignite | 3 s at 55 kW/m², 930 s at 18 kW/m² | same |
| NIST working criterion for separation | 20 kW/m², "a rough approximation" | NIST IR 8436 (https://nvlpubs.nist.gov/nistpubs/ir/2022/NIST.IR.8436.pdf) |
| Decking at 50 kW/m², time to sustained ignition | wood 15-57 s; wood-plastic 22-28 s; HDPE 82 s | White, Dietenberger & Stark 2007 (https://research.fs.usda.gov/download/treesearch/29770.pdf) |
| Decking, peak heat release | wood 165-249 kW/m²; HDPE 1,790 kW/m² | same |
| Float glass, unframed | cracks at 10.3-21.1 kW/m² | Mishra et al. 2024 (https://www.frontiersin.org/journals/thermal-engineering/articles/10.3389/fther.2024.1488206/full) |
| Single pane | survives 9 kW/m² for 10 min; breaks at ≥ 11 kW/m² in 30-90 s **[2nd]** | Mowrer 1998, via Fire Technology 2024 |
| Double pane | cracks at a mean 21.4 kW/m²; tempered survives 29.2 **[2nd]** | Cohen & Wilson, same |

**Embers** (NIST SP 1126, https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication1126.pdf, and the NIST Dragon tests):
- Wood decks under ember showers (6 m/s) flamed after 437-934 s, depending on species.
- Vent mesh from 5.72 down to 1.04 mm did not quench embers. The 6 mm Chapter 7A mesh size "was not based on any
  scientific testing".
- Needles in gutters, and tile roofs without bird stops, ignited.
- Mulch beds and wood fences ignited reliably and carried flame to walls.

**A burning house as a source** (NIST TN 1600, https://nvlpubs.nist.gov/nistpubs/Legacy/TN/nbstechnicalnote1600.pdf):
- Peak 14.1 ± 2.3 MW at about 5 min, with flashover near 2.5 MW.
- The neighbour 1.8 m away ignited 80 s after flames left the window. The facing wall saw nearly 140 kW/m².
- A fire-resistant build peaked at 10.0 MW at about 6.6 min.
- Structure firebrands: "more than 90% of firebrands were less than 1g" (Suzuki et al. 2014, FSJ 63).

**Survival by feature, from damage inspections.**

| Feature | Effect | Source |
|---|---|---|
| Wood roof | odds of destruction +539 % | Troy et al. 2022, Camp (https://connectsci.au/wf/article/31/6/586/21844/) |
| Multi-pane windows | odds −23 to −49 % (Camp); relative risk 0.94 statewide, 0.74 in Southern California | Troy 2022; Syphard & Keeley 2019 (https://www.firesaferoadregs.org/s/factors-associated-with-structure-loss-2013-2018-California-wildfires-Syphard-fire-2019.pdf) |
| Enclosed eaves | relative risk 0.79; Woolsey: 46 % destroyed enclosed against 78 % with no eaves | Syphard & Keeley 2019; Mockrin et al. 2023 (https://research.fs.usda.gov/download/treesearch/67085.pdf) |
| No vents | odds −77 % | Troy 2022 |
| Wood deck | odds +31 to +141 % (at grade), +78 % (elevated) | Troy 2022 |
| Year built 2008+ (code era) | about 16 points (40 %) less likely destroyed than a 1990 home at equal exposure; a code-built neighbour within 10 m: −2.5 points | Baylis & Boomhower, NBER w29621 (https://www.nber.org/system/files/working_papers/w29621/w29621.pdf) |
| Year built (Paradise) | survival 11.5 % before 1997, 38.5 % after; no significant step at 2008 | Knapp et al. 2021 |
| Nearest-building distance | Woolsey medians: 5 m destroyed, 9 m survived | Mockrin 2023 |
| Zone 0 fuel (first 5 ft) | over 25 % cover: about 90 % damaged or destroyed; four hardening actions together: 54 % undamaged against 36 % with one | IBHS 2025 (https://ibhs.org/ibhs-news-releases/ibhs-findings-on-la-countys-palisades-and-eaton-fires/) |

Caution: inspection records are biased. Features are more often "unknown" for survivors and for destroyed homes, and
inspections cover only structures near the fire.

## 4. Open building data beyond the footprints

| Source | What it adds | Our seven fires | Licence |
|---|---|---|---|
| **CAL FIRE DINS** (already on disk for Camp, Tubbs, Eaton, Palisades) | roof, eaves, vent screen, siding, window pane, decks, attached fence, year built, damage | CA only | CC-BY, "No restrictions on public use" (data.ca.gov) |
| County assessor rolls | year built, effective year, use code, floor area, units | LA County (2024 roll is pre-fire); Boulder, Jackson OR, Sonoma have unclear or "internal use" wording | LA: eGIS terms (to check); others unresolved |
| FEMA/ORNL USA Structures | height (lidar or other), occupancy, outbuilding flag, likely building code, image date | all seven | US Government Work |
| Microsoft footprint heights | height per building (ML estimate) | all seven (US heights 2023 release) | CDLA-Permissive-2.0 |
| Overture / OSM | height, floors, roof_material, facade_material (fill unknown; OSM history gives pre-fire versions) | all seven | ODbL |
| USACE NSI | building type (wood / masonry / manufactured / steel), stories, foundation; often imputed from regional distributions; year built only as a tract median | all seven | **unknown, confirm before use** |
| Census ACS B25034 | year-built decade bins | block group, national | to confirm |
| Excluded | Regrid, ATTOM (paid or restricted); GlobalBuildingAtlas heights (CC BY-NC) | | |

**DINS fill on disk** (share of records with a known value, measured 5 Dec):

| Fire | Records | Roof | Eaves | Vents | Siding | Windows | Decks | Fence | Year built |
|---|---|---|---|---|---|---|---|---|---|
| Camp | 23,624 | 0.82 | 0.58 | 0.71 | 0.82 | 0.77 | 0.82 | 0.82 | 0.96 |
| Tubbs | 6,023 | 0.99 (older schema: combustible / fire-resistant only) | 0.33 | 0.57 | 0.97 | 0.67 | 0.00 | 0.00 | 0.00 |
| Eaton | 18,428 | 0.91 | 0.63 | 0.72 | 0.97 | 0.70 | 0.95 | 0.93 | 0.97 |
| Palisades | 12,137 | 0.94 | 0.61 | 0.77 | 0.98 | 0.84 | 0.96 | 0.95 | 0.96 |

Marshall, East Troublesome and Almeda have no open per-building feature record. Year built there would come from
assessor rolls, whose licences are unresolved, or ACS block groups.

## 5. Wind inside towns, and WindSim

- **Roughness from building shape** (formulas [2nd] via Kent et al. 2017, https://pmc.ncbi.nlm.nih.gov/articles/PMC6979542,
  and Colin & Faivre 2010):
  - Macdonald 1998: d/H = 1 + α^(−λp)(λp − 1); z0/H = (1 − d/H)·exp[−(0.5·β·C_D/κ²·(1 − d/H)·λf)^(−0.5)].
    Constants α = 4.43, β = 1, C_D = 1.2 (staggered).
  - λp = footprint area / ground area; λf = frontal area facing the wind / ground area.
  - Kanda 2013 correction for mixed heights: z0 = (20.21Y² − 0.77Y + 0.71)·z0_Macdonald, with Y = λp·σH/Hav.
    Kent found height spread raises z0 "up to a factor of four", and that average-height-only methods under-predict wind
    by 1.5-2.9 m/s.
- **Wind below roof height:**
  - Cionco/Macdonald canopy profile: U(z) = U_H·exp[9.6·λf·(z/H − 1)], for λf < 0.3 [2nd].
  - For 6-8 m homes the 20-ft wind sits inside the canopy, where a log law does not reach. FireSim's 20-ft wind in
    towns is therefore probably too strong.
  - Castro 2017 (https://pmc.ncbi.nlm.nih.gov/articles/PMC6979513) warns the exponential form "cannot normally be
    expected", and that streets aligned with the wind are faster.
- **Fire cases:**
  - Marshall (Juliano et al. 2023, GRL, WRF-Fire LES): modelled spread "is halted in the model" at the town (fuel map
    non-burnable); "urban spread remains a challenge".
  - Embers around buildings (Mankame & Shotorban 2021, https://www.frontiersin.org/articles/10.3389/fmech.2021.640979/full):
    "The leeward face of the blocks was never hit by a firebrand". The shelter is about 1 m per 3 m of building height.
  - Cao & Fovell 2018: raising z0 alone took Santa Ana wind bias to near zero (vegetation, not towns).
- **WindSim recommendation:**
  - Add buildings as distributed canopy drag, not resolved obstacles.
  - Drag F = −ρ·C_d·a(z)·|u|u, with a TKE source C_d·a·|u|³ (BEP, Martilli et al. 2002,
    https://www2.mmm.ucar.edu/wrf/site_linked_files/phys_refs/urban/BEP_BEM_part2.pdf, C_d = 0.4).
  - a(z) = frontal area per volume, from footprints and heights.
  - This is the same form as a forest canopy, so trees and houses share one code path on WindSim's existing 10-30 m
    grid.
  - Resolved buildings need cells under 1 m, 10³-10⁴ times more cells: not for town-scale fire wind.
  - Canopy drag will not show jets along streets or through gaps. That is a stated limit ("a label, not a switch").
  - In-canopy speeds stay exploratory until checked against an area-averaged measurement.
  - I have not opened the WindSim checkout (it is off limits to me). The change belongs to WindSim's owner session.

## 6. Candidate compressor terms

Two targets:
- **(a) House loss**, the A39/A40/A43 house tables: which houses burned.
- **(b) Cell over/miss**, the A45 tables: where the fire went.

Each term is computable from open data on the fires named.

| Term | Formula | Source | Data | Fires it fills | Target |
|---|---|---|---|---|---|
| hamada_time | ln t, t = (3 + 3a/8 + 8d/D)/(1 + 0.1v + 0.007v²), D = 1.15(5 + 0.5v), downwind side | Hamada [2nd] | footprints (a, d), model wind | 7 | a, b |
| destroyed_within_18m | model share of buildings within 18 m lit (untimed) | Knapp 2021 | footprints, model run | 7 | a |
| cluster_at_gap | size of the connected footprint cluster at buffer s_c/2, s_c = 12 m (no embers) and 30-40 m (wind) | Cousins 2002; Purnomo 2024 | footprints | 7 | a, b |
| ember_kernel_struct | sum over upwind model-burning buildings of a lognormal(ln 30v, 0.3) landing density | Himoto & Tanaka via SWUIFT [2nd] | footprints, model arrival, wind | 7 | a, b |
| radiant_point | Σ 0.35·HRR/(4πR²) from model-burning buildings, HRR 10-14 MW, R ≤ 100 m | Purnomo 2024; NIST TN 1600 | footprints, model arrival | 7 | a |
| canopy_wind | U_20ft = U_H·exp[9.6·λf·(6.1/H − 1)], U_H from the HRRR log law with Macdonald/Kanda d, z0 | Macdonald 1998/2000, Kanda 2013 [2nd] | footprints, heights (MS / USA Structures) | 7 | b (and a) |
| urban_z0 | ln z0 (Macdonald + Kanda) per 30 m cell | same | footprints, heights | 7 | b |
| building_density_ha | buildings per hectare within 100 m | Kenny 2026 [2nd]; Syphard 2012 | footprints | 7 | a, b |
| code_era | 1[year built ≥ 2008]; ln age | Baylis & Boomhower; Knapp 2021 | DINS year built; LA assessor | Camp, Eaton, Palisades (Tubbs none) | a |
| roof_wood | 1[DINS roof = wood] | Troy 2022 | DINS | Camp, Eaton, Palisades, Tubbs (coarse) | a |
| eaves_open, vents_unscreened, single_pane, deck_wood, fence_attached | 0/1 from DINS | Syphard & Keeley 2019; Troy 2022; Mockrin 2023 | DINS | Camp, Eaton, Palisades (Tubbs partly) | a |
| noncombustible_share | share of DINS siding non-combustible within 100 m | Purnomo 2024 (combustible-share scaling) | DINS | CA fires | a, b |

**Fill and the lead rule.**
- The first nine terms fill on all seven fires.
- The DINS terms fill on 3-4 fires only, so A39's "of 7" lead rule cannot be met. They need a rule fixed for the
  California fires, written before the run.
- DINS "unknown" must be its own level, not dropped: it is not missing at random.

**Leakage to watch.**
- DINS features recorded after the fire.
- Footprints from after the fire (A39's ssd lesson). Use pre-fire outlines where they exist (A40).
- year built 0 / null.

## 7. Gaps

- Not opened:
  - Hamada and Himoto & Tanaka originals (formulas are second-hand and partly garbled).
  - Macdonald 1998/2000 and Kanda 2013 originals.
  - NIST TN 2135 in full, the NIST Marshall report and FEMA P-2320 in full.
  - Iwami, WUI-NITY/WUIVIEW and the Mahmoud & Chulahwat supplement.
- No opened source gives critical flux for vinyl, fibre-cement, stucco, brick, tile or metal roofs, or ember counts per
  house.
- Licences unresolved: NSI, the Boulder, Sonoma, Butte and Jackson assessors, ACS.
- Overture/OSM roof and facade fill rates on our fires: not measured yet (cheap to measure).
- Street-channelling speed-up against building density: no primary table found.

## 8. Next steps

1. Measure the fill of Overture/OSM roof and facade materials and Microsoft heights on the seven fires. Light, CPU.
2. Build the first nine terms into the A45 cell tables and the house tables (`physlib/terms.py` URBAN_SPREAD). Run the
   compressor with planted checks and noise twins, A39/A45 method, after A44 finishes so it does not compete for memory.
3. California-only DINS pass, with its own lead rule fixed beforehand (e.g. at least 3 of 4 fires).
4. Ask the WindSim owner session about a canopy-drag option for buildings (the drag form above). Until then, the
   Macdonald/Kanda canopy profile serves as a per-cell wind term with no solver change.
