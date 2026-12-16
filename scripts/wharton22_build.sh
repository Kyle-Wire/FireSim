#!/usr/bin/env bash
# EXP-2026-020 inputs: run under tools/os/launch.sh (one run id). Written 16 Dec 2026.
set -euo pipefail
cd "$(dirname "$0")/.."
SRC=~/sparc-data/archive/sources
echo "[1/2] fuels, stations, buildings"; ~/miniforge3/envs/windsim/bin/python -u scripts/wharton22_inputs.py "$SRC"
echo "[2/2] HRRR f00";                    ~/miniforge3/envs/insar/bin/python -u scripts/fetch_hrrr.py fires/pinelands/wharton_2022.json "$SRC"
echo ALL_DONE
