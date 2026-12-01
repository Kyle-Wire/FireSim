#!/bin/bash
# PROTOCOL-FIRE A40, detached and resumable: A39 tables on pre-fire outlines (five fires), Bernoulli search, the same
# search on A39's 2026 outlines for the same five fires, report.
# Launch: setsid nohup bash results/a40/run.sh > results/a40/run.log 2>&1 < /dev/null &
REPO=/mnt/c/Users/kylew/Desktop/FireSim/repo; DATA=/mnt/c/Users/kylew/Desktop/FireSim/data; RUNS=/mnt/c/Users/kylew/Desktop/FireSim/runs
GZ=/home/kylew/firesim_ws/gzfire-bern; PY=/home/kylew/miniforge3/envs/windsim/bin/python
LD=/home/kylew/sparc-live-logs; mkdir -p $LD; FL=$LD/Fire--a40.log
export OMP_NUM_THREADS=8 NUMBA_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
FIRES="marshall_2021 east_troublesome_2020 almeda_2020 eaton_2025 palisades_2025"
card() { (cd /mnt/c/Users/kylew/Documents/GitHub/climate-home-inspection && cmd.exe /c python tools/live/live.py card "$@" > /dev/null 2>&1); }
gate() { while [ -e /mnt/c/Users/kylew/sparc-live/no-wsl ] || [ -e ~/sparc-live/no-wsl ] || [ $(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo) -lt 8 ]; do sleep 120; done; }
fail() { echo "$(date -u +%FT%TZ) FAILED at $1" | tee -a $FL; card fire-a40 --state failed; exit 1; }
args() { for f in $FIRES; do echo -n "$f=$1/$f.npz "; done; }
gate
echo "[0/4] $(date -u +%T) FireSim A40 pre-fire spacing in WSL" > $FL
card fire-a40 --owner Fire --name "A40 pre-fire spacing (WSL)" --log $FL --where wsl --state running
cd $REPO; echo "[1/4] $(date -u +%T) A40 tables" | tee -a $FL
$PY scripts/a39_tables.py $DATA $RUNS $RUNS/a40_tables $FIRES --fp=a40_footprints 2>&1 | grep -v Warning | tee -a $FL; [ ${PIPESTATUS[0]} -eq 0 ] || fail tables
gate; echo "[2/4] $(date -u +%T) Bernoulli search, pre-fire outlines" | tee -a $FL
cd $GZ && $PY physics/fire_a39b.py $(args $RUNS/a40_tables) --out $REPO/results/a40/search.json --thin=5 2>&1 | grep -v Warning | tee -a $FL; [ ${PIPESTATUS[0]} -eq 0 ] || fail search
gate; echo "[3/4] $(date -u +%T) Bernoulli search, A39 2026 outlines, same five fires" | tee -a $FL
$PY physics/fire_a39b.py $(args $RUNS/a39_tables) --out $REPO/results/a40/a39_outlines_5fires.json --thin=5 2>&1 | grep -v Warning | tee -a $FL; [ ${PIPESTATUS[0]} -eq 0 ] || fail search39
echo "[4/4] $(date -u +%T) report" | tee -a $FL
cd $REPO && cp $DATA/prefire_downloads.jsonl results/a40/DOWNLOADS.jsonl && $PY scripts/a40_report.py results/a40 $RUNS 2>&1 | tee -a $FL; [ ${PIPESTATUS[0]} -eq 0 ] || fail report
echo "$(date -u +%FT%TZ) ALL_DONE rc=0" | tee -a $FL; card fire-a40 --state finished
