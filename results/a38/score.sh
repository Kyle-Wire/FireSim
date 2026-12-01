#!/bin/bash
# A36 step (3): the one-time blind score, detached and resumable (fires already in results/a38/score/ are kept).
# Launch: setsid nohup bash results/a38/score.sh > results/a38/score.log 2>&1 < /dev/null &
REPO=/mnt/c/Users/kylew/Desktop/FireSim/repo; DATA=/mnt/c/Users/kylew/Desktop/FireSim/data; RUNS=/mnt/c/Users/kylew/Desktop/FireSim/runs
PY=/home/kylew/miniforge3/envs/windsim/bin/python; G="/mnt/c/Program Files/Git/cmd/git.exe"
LD=/home/kylew/sparc-live-logs; mkdir -p $LD; FL=$LD/Fire--blind-score.log
export OMP_NUM_THREADS=8 NUMBA_NUM_THREADS=8
card() { (cd /mnt/c/Users/kylew/Documents/GitHub/climate-home-inspection && cmd.exe /c python tools/live/live.py card "$@" > /dev/null 2>&1); }
while [ -e /mnt/c/Users/kylew/sparc-live/no-wsl ] || [ -e ~/sparc-live/no-wsl ]; do sleep 300; done
echo "[1/1] $(date -u +%T) FireSim blind score (A36 step 3) in WSL" > $FL
card fire-blind-score --owner Fire --name "Blind score A36 (WSL)" --log $FL --where wsl --state running
cd $REPO
$PY scripts/blind_score.py $DATA $RUNS results/a38/score 2>&1 | grep -v Warning | tee -a $FL
rc=${PIPESTATUS[0]}
if [ $rc -eq 0 ]; then
  $PY scripts/blind_table.py results/a38 2>&1 | tee -a $FL; rc=${PIPESTATUS[0]}
fi
echo "$(date -u +%FT%TZ) ALL_DONE rc=$rc" >> $FL
if [ $rc -eq 0 ]; then card fire-blind-score --state finished; else card fire-blind-score --state failed; fi
