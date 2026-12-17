#!/bin/bash
# Rebuild of the Almeda and Marshall FireSim inputs, 16 Dec 2026: the repo's own fetch scripts, two fires only (only.py).
R=/c/Users/kylew/Desktop/FireSim/wt-yugfdn/results/fastloop/EXP033/rebuild; S=/c/Users/kylew/Desktop/FireSim/data/_scripts
W=/c/Users/kylew/Desktop/FireSim/wt-yugfdn; L=/c/Users/kylew/Desktop/FireSim/runs/rebuild_2026-12-16; cd $R
step() { echo "$(date -u +%T) START $*"; "$@"; echo "$(date -u +%T) END rc=$? $*"; }
O="python -E only.py almeda_2020,marshall_2021"
step $O fetch_landfire.py almeda_2020 marshall_2021
step python -E $S/blind_a37_inputs.py landfire almeda_2020
step $O fetch_dem.py almeda_2020 marshall_2021
step $O fetch_viirs.py almeda_2020 marshall_2021
step $O fetch_weather.py almeda_2020 marshall_2021
step python -E $S/fetch_weather_ignition.py $W/fires/blind/almeda_2020.json
step python -E $S/fetch_weather_wide.py $W/fires/marshall_2021.json 0.75
step python -E fetch_feds_two.py
step $O check_hrrr.py almeda_2020 marshall_2021
step $O fetch_wrc.py almeda_2020 marshall_2021
step $O fetch_landfire_sb.py
echo "$(date -u +%T) CHAIN_DONE"
