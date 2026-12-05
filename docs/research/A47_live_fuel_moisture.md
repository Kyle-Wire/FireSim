# R4: Live fuel moisture and herbaceous curing from satellites, for FireSim

Research note, 5 Dec 2026. Each finding names the URL I opened. **[not opened]** marks a claim I could not check against its primary source. FireSim's current behaviour is described from the brief: one LFMC value per fire, and herbaceous fuel always fully cured.

## 0. Why green farmland burns in FireSim now

Scott & Burgan's dynamic fuel models (all GR and GS models, plus SH1, SH9, TU1 and TU3) move live herbaceous load into a dead class according to live herbaceous moisture. At 120 % or above the herb is green and none moves; at 30 % or below it is fully cured and all of it moves (RMRS-GTR-153, https://gacc.nifc.gov/oncc/docs/40-Standard%20Fire%20Behavior%20Fuel%20Models.pdf). Andrews (2018) gives the rule as
**T = −1.11·M_herb + 1.33, clipped to 0 ≤ T ≤ 1** (M_herb as a fraction, from Burgan 1979). He adds that the transferred load "is not simply placed in the dead 1-hr time lag class": it forms a new dead herbaceous class. In the old BEHAVE and NFDRS it went to the 1-h class (RMRS-GTR-371, https://d10.nrfirescience.org/sites/default/files/2023-07/rmrs_gtr371.pdf).

Treating all herbaceous fuel as fully cured sets T = 1 everywhere. That turns irrigated pasture into a GR model's worth of dry grass. **[not opened]** Whether the dead-herb class takes the 1-h moisture and the live-herb SAV is stated in GTR-153 itself, and I could not open the Treesearch PDF (blocked by robots).

## 1. Methods for mapping LFMC and curing from optical satellites

### 1.1 Index definitions
- NDVI = (NIR − Red)/(NIR + Red). Relative greenness RG = (NDVI − NDVI_min)/(NDVI_max − NDVI_min)·100, using the pixel's own history. USGS's Wildland Fire Potential Index then uses Deadness = (1 − RG·LiveRatio_max)·100 (https://www.usgs.gov/fire-danger-forecast/product-descriptions).
- NDMI is (NIR − SWIR1)/(NIR + SWIR1): Landsat 8–9 bands (B5 − B6)/(B5 + B6), Landsat 4–7 bands (B4 − B5)/(B4 + B5) (https://www.usgs.gov/landsat-missions/normalized-difference-moisture-index). NDII6 is the same quantity on MODIS bands 2 and 6.
- GVMI = [(ρ2 + 0.1) − (ρ6 + 0.02)] / [(ρ2 + 0.1) + (ρ6 + 0.02)], on MODIS bands (Chaivaranont et al. 2018, eq. 7, https://nhess.copernicus.org/articles/18/1535/2018/nhess-18-1535-2018.pdf).
- VARI (Gitelson) is used by Peterson and by Caccamo. **[not opened]** The formula's primary source; the usual form is (G − R)/(G + R − B).

### 1.2 Shrub and woody LFMC: empirical regressions
| Study | Data and place | Model | Accuracy | URL |
|---|---|---|---|---|
| Peterson et al. 2008, RSE | MODIS 500 m, Los Angeles County chaparral and coastal sage scrub, 2000–06 | Chaparral: LFM = 97.8 + 471.6·VARI − 293.9·omVIgreen − 816.2·VARI·yrVIgreen. CSS: LFM = 179.2 + 1413.9·VARI − 450.5·omNDII6 − 1825.2·VARI·orNDVI | Leave-one-dataset-out adjusted R² 0.715 (chaparral). VARI best single index (CV R² 0.59); NDII6 0.34, NDVI 0.32. No RMSE given | https://content.csbs.utah.edu/~pdennison/reprints/denn/2008_Peterson_etal_RSE.pdf |
| Dennison et al. 2005, IJRS | MODIS NDWI (857/1241 nm), 12 Los Angeles County sites | Per-site linear fits | NDWI R² 0.39–0.80 vs NDVI 0.25–0.60 | https://content.csbs.utah.edu/~pdennison/reprints/denn/2005_Dennison_etal_IJRS.pdf |
| Caccamo et al. 2012, IJWF | MODIS, SE Australia shrub, heath and sclerophyll forest | VARI R² 0.537, NDII R² 0.586, VARI + NDII R² 0.692; KBDI R² 0.151 | Coefficients and RMSE not in the abstract **[full text not opened]** | https://ro.uow.edu.au/scipapers/4408 |
| Costa-Saura et al. 2021, Remote Sensing | Sentinel-2, Valencia (Spain) Mediterranean shrub, 2019 dry season | LFMC = 177.45 − 79.848·mean(NDMI) + 142.125·NDMI − 2.496·T60 − 4.08·W7 | RMSE 8.13 % (fit), 7.79 % on 5 independent plots | https://iris.uniss.it/retrieve/f27652f3-bbee-46df-8043-c79135998828/remotesensing-13-03726-v2%20%281%29.pdf |
| Marino et al. 2020 | MODIS and Sentinel-2, fire-prone shrubland | Empirical (NLR/GAM) vs RTM | Empirical R² 0.72–0.75, MAE 11–13 %. RTM R² 0.49. Both overestimate the lowest LFMC | https://modis.gsfc.nasa.gov/sci_team/pubs/abstract_new.php?id=38879 |
| García, Chuvieco et al. 2008, RSE | AVHRR NDVI + surface temperature + drought index, central Spain | Harmonic fits by dry or wet year, then MLR | R² 0.76 grass, 0.71 shrub (other plots) | https://modis.gsfc.nasa.gov/sci_team/pubs/abstract_new.php?id=01563 |

**[not opened]** The equations in Chuvieco et al. 2004 and in Yebra et al. 2013 (the global review; the ANU copy is embargoed until 2037).

Two points from these sources:
- Peterson finds the fits linear during dry-down but nonlinear during green-up, so year-round mapping needs separate equations.
- Peterson's site-level equations did not transfer well between sites (cross-validated R² goes negative for coastal sage scrub). Coefficients from Los Angeles County cannot be used in Oregon as they are.

### 1.3 Physically based and data-driven LFMC maps
- **Yebra et al. 2018 (Australian Flammability Monitoring System).** MODIS with radiative-transfer inversion, covering grassland, shrubland and forest: r² 0.58 and **RMSE 40 %** at 32 sites, without site calibration (https://modis.gsfc.nasa.gov/sci_team/pubs/abstract_new.php?id=28370).
- **Jurdao et al. 2013.** RTM-based LFMC over Spain from MODIS, converted to ignition probability by logistic regression. The ROC AUC was about 0.6 (https://researchportalplus.anu.edu.au/en/publications/live-fuel-moisture-content-and-ignition-probability-in-the-iberia/).
- **Rao, Williams, Fortin Flefil & Konings 2020, RSE 245:111797.** An LSTM on Sentinel-1 VV/VH, Landsat-8 reflectance, NDVI, NDWI, NIRv and static terrain, soil and canopy inputs, trained on 125 NFMD sites (3,020 samples). The maps are 250 m every 15 days. **R² 0.63, RMSE 25.0 %, bias 1.9 %**; without SAR, R² 0.44 and RMSE 31.8 % (https://www.sciencedirect.com/science/article/pii/S003442572030167X).
- **Johnson et al. 2025 (Ai2, arXiv 2506.20132).** 10 m monthly LFMC from a fine-tuned Galileo foundation model on Globe-LFMC 2.0. RMSE 18.9 %, against 23.6 % for the same network trained from scratch and 33.7 % for a monthly-mean baseline (https://arxiv.org/html/2506.20132v2). This uses **pretrained third-party weights, so it is excluded** by our constraints. Its baselines are still useful targets.
- **NCAR gridded live and dead FMC (CONUS).** Machine learning on MODIS, NFMD and National Water Model inputs, 2019-08 to 2021-02 only. Licence CC BY 4.0 (https://data.ucar.edu/dataset/fuel-moisture-content-live-and-dead-over-the-conterminous-united-states).

### 1.4 Field data
- **Globe-LFMC 2.0** (Yebra et al. 2024, Sci Data): 287,551 records at 2,231 sites in 15 countries, 1977–2023, more than 500 species. The US accounts for 234,526 records from 1,259 sites, re-downloaded from NFMD. Outliers are flagged, not removed (https://pmc.ncbi.nlm.nih.gov/articles/PMC10995118/).
- **NFMD.** The US source of those records. **[not opened]** Its current host (FEMS) and its terms.

### 1.5 Herbaceous curing (grass)
- **Newnham et al. 2011.** MODIS 8-day relative greenness, tested at 25 Australian sites. It was "more accurate than linear regression against NDVI" (https://modis.gsfc.nasa.gov/sci_team/pubs/abstract_new.php?id=04253). The RMSE is not in the abstract.
- **MapVictoria (Martin et al. 2015), operational in Australia.** Curing C = 113.80494595 − 88.40734715·NDVI − 67.71205472·GVMI, on MODIS MOD09A1 at 500 m. It has moved to VIIRS and is blended with weekly ground observations in VISCA (https://publish.csiro.au/wf/Fulltext/wf22227).
- **Independent scores (Chaivaranont et al. 2018).**
  - MapVic: RMSE 14.7 % curing at independent sites.
  - Newnham Method B, C = 237.31 − 190.14·NDVI − 142.66·(ρ7/ρ6): RMSE 11.9 %.
  - NDVI and VOD models: about 15.5–16.8 %.
  - Satellites overestimate low curing and underestimate high curing.
  - Source: https://nhess.copernicus.org/articles/18/1535/2018/nhess-18-1535-2018.pdf
- **Canada (CWFIS), operational since 2015.** Uses MODIS MOD13Q1 at 250 m: % curing = (1 − (NDVI − 0.2)/(NDVI_max,5yr − 0.2))·100. Its earlier formula was the Australian GC = 124.71 − 121.4·NDVI. When the composite is old, CWFIS blends in a weather-driven NDVI model with weight days_old/16. It masks snow and sets very low NDVI to 0 % curing, so a snow or bare pixel cannot spread fire (https://cwfis.cfs.nrcan.gc.ca/downloads/greenup/Satellite_NDVI_data_for_CWFIS_fire_danger_rating_in_Canada.pdf).

**Herbaceous vs woody, in short.** Grass is handled best as *curing*, using relative greenness or NDVI with a SWIR index against the pixel's own history. NDVI saturates in green grass near 200 % LFMC (Peterson, citing Paltridge & Barber), but that is far above the 120 % no-transfer point, so saturation does not matter for the curing decision. Shrubs need SWIR or VARI plus a per-site baseline (the overall mean or median terms in Peterson and Costa-Saura), or SAR (Rao). Single-index transfer across places is poor.

## 2. How LFMC enters Rothermel and what operational systems do

- **Live moisture of extinction** (Andrews 2018, Table 6a; GTR-371 above):
  - (Mx)_live = 2.9·W·[1 − M_f,dead/(Mx)_dead] − 0.226, with a minimum of (Mx)_dead.
  - W = Σ_dead w0·exp(−138/σ) / Σ_live w0·exp(−500/σ).
  - M_f,dead = the dead-fuel moisture weighted by exp(−138/σ).
  - The moisture damping is η_M = 1 − 2.59 r_M + 5.11 r_M² − 3.52 r_M³, with r_M = M_f/M_x capped at 1.
  - INT-169 gives the same rule in percent: m_xl = 290·W·(1 − m_fw/m_xd) − 22.6 (https://www.fs.usda.gov/rm/pubs_int/int_gtr169.pdf).
  - Effect: green herb lowers W, so live extinction drops below live moisture and the live class stops contributing. Moving load to dead raises the heat sink less than it raises the fuel.
- **Typical ranges (NWCG PMS 437).** Herbaceous moisture runs from about 30 % at dormancy to 250 % at peak green-up; below 120 % the dynamic transfer begins. Woody moisture runs from 50–80 % dormant (by climate class) to about 200 % green (https://nwcg.gov/publications/pms437/fuel-moisture/live-fuel-moisture-content).
- **NFDRS 2016.** GSI = iTmin·iPhoto·iVPD, with the ramps Tmin −2 to 5 °C, VPD 4100 to 900 Pa and photoperiod 10 to 11 h (https://www.nwcg.gov/committee/fire-danger-subcommittee/nfdrs/growing-season-index-gsi). Live moisture equals its minimum below the green-up threshold (default GSI 0.5); above it, LFM = m·GSI + b with m = (Max − Min)/(1 − 0.5) and b = Max − m. The bounds are herb 30–250 % and woody 60–200 % (https://gacc.nifc.gov/eacc/predictive_services/fuels_fire-danger/documents/Overview%20of%20NFDRS2016%20and%20Implementation%20and%20Evaluation.pdf). This is weather-only, with no satellite input.
- **FlamMap and FARSITE.** IFTDSS asks for live herbaceous and live woody moisture by fuel model (https://iftdss.firenet.gov/firenetHelp/help/pageHelp/content/00-concepts/fbfm/fbfmfuelmoistures.htm). **[not opened]** Whether a gridded live-moisture input is accepted. My understanding is that it takes per-fuel-model initial moisture files, not rasters.
- **ELMFIRE, WFA-e.** **[not opened]** No primary documentation found within the budget. Do not claim either one ingests LFMC maps.
- **Australia (CSIRO grassland model, used in AFDRS).**
  - Curing coefficient = 1.036/(1 + 103.989·exp(−0.0996·(C − 20))), and 0 for C < 20 % (https://research.csiro.au/spark/resources/model-library/csiro-grassland-models).
  - Cruz et al. 2015 (CSIRO PyroPage 6) found sustained spread at 20–30 % curing. Fires at 50–80 % curing spread up to 10× faster than the older Cheney 1998 function predicted (https://research.csiro.au/pyropage/wp-content/uploads/sites/17/2016/03/CSIRO-PyroPage-Issue-6-Improved-grass-curing-function.pdf).
  - So partly cured grass is far more dangerous than "green = safe" implies.
- **Canada (FBP O-1a and O-1b).** Grass needs a percent-curing input (https://nwcg.gov/publications/pms437/cffdrs/fire-behavior-prediction-fbp-system). **[not opened]** The curing-factor equation from Wotton 2009; the PDF was archived.

## 3. Threshold evidence

| Study | Finding | URL |
|---|---|---|
| Dennison & Moritz 2009, IJWF | Chamise in Los Angeles County, 1981–2006: large fires (>1,000 ha) occur at or below LFM 79 %; breakpoint 76–79 % | https://content.csbs.utah.edu/~pdennison/reprints/denn/2009_Dennison_and_Moritz_IJWF.pdf |
| Nolan et al. 2016, GRL | SE Australian forests, 2000–13, MODIS VARI-based LFMC (exponential model, r² 0.69): **LFMC 101.5 %** threshold (78.5 % of area burnt below it) and 156 %; dead FM 14.6 % and 9.9 %. LFMC fell from 109 to 75 % in about 4 weeks | https://opus.lib.uts.edu.au/bitstream/10453/122743/1/Nolan_et_al-2016-Geophysical_Research_Letters.pdf |
| Rao et al. 2023, GRL | California lightning, 2016–21: "dry" defined as LFMC < 55 % grass, < 106 % shrub, < 81 % forest. Ignition risk ratio 1.8 overall, 2.5 in shrubs | https://archive-nwfsc.forestry.oregonstate.edu/sites/default/files/publications/Geophysical%20Research%20Letters%20-%202023%20-%20Rao.pdf |
| Rao et al. 2022, Nat Ecol Evol | Plant-water sensitivity sets how burned area responds to VPD; weak in grasslands | https://www.nature.com/articles/s41559-021-01654-2 |
| Cruz et al. 2015 | Grass spread stops below 20 % curing | PyroPage URL above |

**[not opened]** The Jolly et al. LFMC threshold paper. The Jolly item I opened (Jolly, Hadlow & Huguet 2014) is about conifer foliar moisture seasonality, not thresholds (https://research.fs.usda.gov/download/treesearch/47011.pdf).

## 4. Data access and licences (commercial use)

| Data | Licence as quoted | Res. / revisit | URL |
|---|---|---|---|
| Landsat C2 L2 SR | "There are no restrictions on Landsat data downloaded from the USGS; it can be used or redistributed as desired." A source statement is requested | 30 m, 8 days with L8+L9 combined (16 each) **[revisit not opened]**. AWS `usgs-landsat` (requester pays), STAC at landsatlook.usgs.gov/stac-server | https://www.usgs.gov/faqs/are-there-any-restrictions-use-or-redistribution-landsat-data ; https://registry.opendata.aws/usgs-landsat/ |
| Sentinel-2 L2A | "free, full and open access". Lawful uses include reproduction, distribution and "adaptation, modification and combination". Credit: "Contains modified Copernicus Sentinel data [Year]". Commercial use is not named but not excluded | 10/20 m; SCL layer at 20 m. Planetary Computer `sentinel-2-l2a` from 2015-06; AWS `sentinel-cogs`, Earth Search v1 | https://ewds.climate.copernicus.eu/licences/ec-sentinel ; https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-2-l2a ; https://registry.opendata.aws/sentinel-2-l2a-cogs/ |
| HLS v2.0 (L30/S30) | NASA mission data without a stated licence are CC0: "There are no restrictions on the use of these data". NASA must not be implied to endorse. The S30 product also carries the Copernicus terms (my inference) | 30 m, about 1.6-day combined revisit, 2–3 day latency, VI products since Feb 2025. PC `hls2-s30`/`hls2-l30` from 2020 | https://www.earthdata.nasa.gov/data/projects/hls ; https://www.earthdata.nasa.gov/learn/use-data/data-use-policy ; https://planetarycomputer.microsoft.com/api/stac/v1/collections/hls2-s30 |
| MODIS | Same NASA policy (CC0) | 250–500 m, daily | data-use-policy URL above |
| Globe-LFMC 2.0 | Article is CC BY 4.0. Each source dataset keeps its own licence (a "Reference" column). **[not opened]** The figshare collection's own licence (the DOI fetch failed) | Points | https://pmc.ncbi.nlm.nih.gov/articles/PMC10995118/ |
| Rao/Konings LFMC maps | **CC BY-NC-ND 4.0**, "Data and scripts ... free to use under CC BY-NC-ND 4.0" | 250 m, 15 days, 2016 onward | https://www.github.com/kkraoj/lfmc_from_sar ; https://gee-community-catalog.org/projects/veg_dry/ |
| NCAR CONUS FMC | CC BY 4.0 | 2019–21 only | UCAR URL above |
| NFMD | **[not opened]** Likely US-government public data | Points | — |

**Verdict.** The Rao maps are **not usable commercially** (NC, and ND forbids derived products); they may serve only as an internal visual cross-check, if at all. Landsat, HLS and MODIS are clear. Sentinel-2 is fine with the credit line. Before training on Globe-LFMC, check the licence of each source row; the US NFMD rows are the ones we need.

**Cloud-free pre-fire composite.** Query HLS S30 and L30 by STAC for the box and for [ignition − N days, ignition − 1 day]. Mask with Fmask (cloud, shadow, snow, water) **[bit layout not opened]**, or with the Sentinel-2 SCL classes. Then take the per-pixel median of each band and compute the indices from the median bands. With a 1.6-day revisit, N = 16–30 days usually gives several clear looks in the summer West. Record the composite's valid-observation count and mean age per pixel, as CWFIS does, and fall back to a GSI-weather estimate when the observation is old.

## 5. Pitfalls
- **Irrigated land.** Peterson found irrigated wildland–urban landscaping mapped as high LFM, and a site next to urban and irrigated land got a distorted slope and failed cross-validation (Peterson URL). For FireSim this is mostly the effect we want, since green land gets high M_herb and no transfer. The risk is the reverse: grass under an irrigated field's mixed pixel. Use 30 m or finer data and NLCD cultivated or pasture classes as a cross-check.
- **NDVI saturation.** NDVI saturates near 200 % LFMC in grass and at about 50 % cover (Peterson, citing Paltridge & Barber and Gitelson). It is harmless for the curing decision at 120 % and harmful for woody LFMC, so use VARI or NDMI there.
- **Urban mixed pixels.** Impervious surface and roofs lower NDVI and could read as "cured". Mask cells above an imperviousness threshold, or reset them to the fuel map's own default.
- **NDMI and canopy structure.** SWIR tracks equivalent water thickness (water per unit area), not LFMC (water per dry mass). Leaf structure and dry matter confound it, and NIR is needed to separate them (Ceccato et al. 2001, https://www.ipgp.fr/~jacquemoud/publications/ceccato2001.pdf). Canopy effects (LAI) were left to future work, which is why per-pixel anomalies beat absolute values.
- **Snow.** Mask it. CWFIS sets snow and very-low-NDVI pixels to 0 % curing (CWFIS URL). After melt, brown grass is a real cured state (FBP O-1a).
- **Post-fire leakage.** Composite only scenes acquired before ignition, with the window ending the day before ignition at the latest, and assert it in code. In multi-day fires, a scene from day 3 contains burn scars. For training labels, also drop NFMD samples taken after a fire at that site.
- **Temporal mismatch.** LFMC can fall 34 points in 4 weeks (Nolan), so a 30-day median lags. Use the latest clear look, a short window (≤ 16 days), and a weather nudge (CWFIS blending, or GSI and T30/T60 terms as in Costa-Saura).

## 6. Recommended method for FireSim

**Simple version (no training; place-independent; ships first)**
1. Build an HLS 30 m pre-ignition median composite over [t0 − 16 d, t0 − 1 d], widening to 30 d where there are too few clear looks.
2. For each pixel, compute NDVI_min and NDVI_max as the 5th and 95th percentiles of the same pixel over the previous 5 years.
3. Relative greenness: RG = clip((NDVI − NDVI_min)/(NDVI_max − NDVI_min), 0, 1). Curing: C = 1 − RG (this follows CWFIS and Newnham).
4. Herb moisture: invert GTR-371's transfer rule so that the transferred fraction equals curing, T = C:
   **M_herb = clip((1.33 − C)/1.11, 0.30, 1.20)**, and M_herb = 1.20 + 1.30·(RG − RG*)/(1 − RG*) for very green pixels (RG > RG*, default 0.9), capped at 2.50.
   *Our construction:* it equates satellite curing with the GTR-153 transfer fraction. Cite it as a hypothesis, not a source.
5. Woody moisture: **M_woody = 0.60 + 1.40·RG** (NFDRS 2016 woody bounds of 60–200 %, linear in RG instead of GSI). Our construction.
6. Masks:
   - Snow, water, or NDVI < 0.15: keep the fuel map's own value and flag the cell.
   - Imperviousness above 50 %: keep FireSim's urban handling.
   - Post-fire scenes: excluded.
   - Every masked cell carries a label ("a label, not a switch").
7. Save C, M_herb and M_woody rasters with their composite dates as run inputs.

**Better version (our own trained model, open data only)**
- **Labels:** US NFMD rows of Globe-LFMC 2.0 (after the licence check), split into herbaceous and shrub species groups.
- **Features**, all at the sample date with pre-date imagery only:
  - HLS NDVI, NDMI, VARI and NIRv;
  - per-pixel anomalies (index minus the pixel's 5-year median, a z-score), echoing Peterson's overall-median terms and Costa-Saura's mean-NDMI term;
  - GSI from HRRR or gridMET (Tmin, VPD, photoperiod), plus T30, T60 and P30;
  - Sentinel-1 VV, VH and VH/VV, which cut RMSE from 31.8 to 25.0 in Rao;
  - LANDFIRE existing vegetation type and canopy cover.
- **Models:** separate gradient-boosted or monotone GAM models trained from scratch, with no pretrained weights:
  - LFMC_shrub = f(features);
  - herbaceous curing C = a + b·NDVI + c·NDMI + d·ΔNDVI (MapVic form). Calibrating this in the US needs curing observations, which we do not have **[gap]**. Until then, fit it to NFDRS-style herbaceous moisture labels.
- **Score and gate:** hold out by site and by region (e.g. train California, test Oregon and Great Basin). Report RMSE beside three baselines: NFDRS GSI LFM, the site's monthly mean (about 34 % RMSE per Johnson et al.) and the simple version. A reasonable gate is RMSE below 25 % for shrubs (Rao's level) and correct curing class (< 20 %, 20–80 %, > 80 %) on held-out grass sites.
- **Fire-level test:** re-run Almeda 2020 and two non-Oregon fires (different fuels, to avoid tuning to one place). Score burned and unburned agriculture against the perimeter, with the protocol written first.

## 7. Candidate compressor terms
- `T_cure = clip(−1.11·M_herb + 1.33, 0, 1)`: fraction of live herb load that becomes dead (GTR-371, Burgan 1979).
- `Mx_live = max(Mx_dead, 2.9·W·(1 − Mf_dead/Mx_dead) − 0.226)`: live fuel stops burning when its moisture exceeds this (Rothermel/Albini via GTR-371).
- `W = Σ_d w·e^{−138/σ} / Σ_l w·e^{−500/σ}`: dead-to-live fine-fuel ratio that drives live extinction (GTR-371).
- `η_M = 1 − 2.59r + 5.11r² − 3.52r³, r = M/Mx`: moisture damping of reaction intensity (GTR-371).
- `RG = (NDVI − NDVI_min)/(NDVI_max − NDVI_min)`: greenness relative to the pixel's own history (USGS WFPI; Burgan).
- `C_CWFIS = 1 − (NDVI − 0.2)/(NDVI_max5y − 0.2)`: grass curing fraction from NDVI (CWFIS).
- `C_MapVic = 113.80 − 88.41·NDVI − 67.71·GVMI` (%): operational Australian grass curing (Martin 2015, via WF22227).
- `C_B = 237.31 − 190.14·NDVI − 142.66·ρ7/ρ6` (%): Newnham Method B curing (via Chaivaranont 2018).
- `CF_grass = 1.036/(1 + 103.989·e^{−0.0996(C−20)}), 0 if C < 20`: how curing scales grass spread rate (Cruz 2015, CSIRO).
- `GSI = iTmin·iVPD·iPhoto; LFM = Min + (Max − Min)(GSI − 0.5)/0.5`: weather-only live moisture (NFDRS 2016).
- `LFMC = 177.45 − 79.85·mean(NDMI) + 142.13·NDMI − 2.50·T60 − 4.08·W7`: shrub LFMC from NDMI anomaly and weather (Costa-Saura 2021).
- `LFM = 97.8 + 471.6·VARI − 293.9·med(VIg) − 816.2·VARI·range(VIg)`: chaparral LFMC (Peterson 2008).
- `S = 1[LFMC < 79 %]` (chamise), `1[LFMC < 101.5 %]` (SE Australian forest): spread-regime switch thresholds (Dennison & Moritz 2009; Nolan 2016).
- `ΔNDMI = NDMI − median_5y(NDMI)`: moisture anomaly that removes canopy-structure bias (motivated by Ceccato 2001 and the Peterson baseline terms).
