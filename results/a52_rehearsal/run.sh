#!/bin/bash
# PROTOCOL-FIRE A52 section 3 rehearsal: M6 = FREEZE (M5) command + --tg1 --curing runs/a52/curing_<fire>.npz --cr1,
# 8 seeds; M6 with each of F1 (tg1), F2 (curing), F3 (cr1) off in turn, seeds 0-3. Fires Marshall, East Troublesome,
# Almeda (cheapest first). F4 (S2) acts at scoring only. CPU only, 8 threads, one seed per run, 115-minute cap, run in
# sequence. Detached and resumable: a seed with a result.json is kept; a failed seed is rerun whole (same seed number).
# The model code is pinned to the commit at launch: if firesim/, run_fire.py or wind_event.py move, the chain stops.
# Launch: setsid nohup bash results/a52_rehearsal/run.sh > results/a52_rehearsal/run.log 2>&1 < /dev/null &
REPO=/mnt/c/Users/kylew/Desktop/FireSim/repo; DATA=/mnt/c/Users/kylew/Desktop/FireSim/data; RUNS=/mnt/c/Users/kylew/Desktop/FireSim/runs
PY=/home/kylew/miniforge3/envs/windsim/bin/python; G="/mnt/c/Program Files/Git/cmd/git.exe"
LD=/home/kylew/sparc-live-logs; mkdir -p $LD; FL=$LD/Fire--a52.log
export OMP_NUM_THREADS=8 NUMBA_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
FROZEN="--candidate M3 --wind hrrr --gust-share 0 --road-cross 0 --ember-wind surface --max-minutes 115 --hold-flame 2.44 --hold-after-event --ember-source fuel-after-event --fuel-disturbance ads --house-survival 0.7121"
FIRES="marshall_2021 east_troublesome_2020 almeda_2020"
card() { (cd /mnt/c/Users/kylew/Documents/GitHub/climate-home-inspection && cmd.exe /c python tools/live/live.py card "$@" > /dev/null 2>&1); }
memfree() { awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo; }
wincpu() { powershell.exe -NoProfile -Command "(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average" 2>/dev/null | tr -dc '0-9.' | cut -d. -f1; }
gate() {
  while true; do
    if [ -e /mnt/c/Users/kylew/sparc-live/no-wsl ] || [ -e ~/sparc-live/no-wsl ] || [ -e ~/firesim_ws/a52_pause ]; then echo "$(date -u +%T) waiting: hold file" >> $FL; sleep 300; continue; fi
    [ $(memfree) -lt 21 ] && { sleep 120; continue; }
    c=$(wincpu); [ -n "$c" ] && [ "$c" -gt 60 ] && { echo "$(date -u +%T) waiting: Windows CPU ${c} %" >> $FL; sleep 300; continue; }
    break
  done; }
cfg() { case $1 in almeda_2020|eaton_2025|palisades_2025) echo fires/blind/$1.json;; *) echo fires/$1.json;; esac; }
cd $REPO
START=$("$G" rev-parse HEAD | tr -d '\r')
pinned() { "$G" diff --quiet $START -- firesim scripts/wind_event.py scripts/run_fire.py; }
pinned || { echo "model code has uncommitted changes; stopping" | tee -a $FL; exit 1; }
echo "[start] $(date -u +%FT%TZ) A52 rehearsal at $START" | tee -a $FL
card fire-a52 --owner Fire --name "A52 rehearsal M6 + ablations, 3 fires (WSL)" --log $FL --where wsl --state running
runseed() {   # variant flags seed
  local v=$1 fz=$2 k=$3; shift 3; local O=$RUNS/${fz}_A52${v}_s$k
  [ -e $O/result.json ] && return 0
  for try in 1 2 3; do
    gate; pinned || { echo "model code moved since $START; stopping" | tee -a $FL; card fire-a52 --state failed; exit 1; }
    rm -rf $O; mkdir -p $O
    echo "$(date -u +%T) $fz $v seed $k (try $try)" | tee -a $FL
    ( $PY scripts/run_fire.py $(cfg $fz) $DATA $O $FROZEN "$@" --seeds 1 --seed-start $k > $O/stdout.txt 2>&1 ) &
    P=$!; killed=0
    while kill -0 $P 2>/dev/null; do
      if [ $(memfree) -lt 3 ]; then pkill -P $P; kill $P 2>/dev/null; killed=1; echo "$(date -u +%T) $fz $v seed $k: memory watchdog stop" | tee -a $FL; fi
      sleep 20
    done
    wait $P; rc=$?
    if [ -e $O/result.json ]; then echo "$(date -u +%T) $fz $v seed $k done rc=$rc $(grep -o '"seconds": [0-9.]*' $O/result.json)" | tee -a $FL; return 0; fi
    mv $O ${O}_failed$try; echo "$(date -u +%T) $fz $v seed $k failed rc=$rc killed=$killed" | tee -a $FL
  done
  echo "$fz $v seed $k failed three times; stopping" | tee -a $FL; card fire-a52 --state failed; exit 1; }
merge() {   # variant fire nseeds
  local v=$1 fz=$2 n=$3 prev=$RUNS/${2}_A52${1}_s0 E=$RUNS/${2}_A52${1}_ens
  [ -e $E/result.json ] && return 0
  for k in $(seq 1 $((n-1))); do
    M=$RUNS/${fz}_A52${v}_merge$k; [ -e $M/result.json ] || $PY scripts/merge_seeds.py $(cfg $fz) $DATA $M $prev $RUNS/${fz}_A52${v}_s$k >> $FL 2>&1
    prev=$M
  done
  rm -rf $E; cp -r $prev $E; echo "$(date -u +%T) $fz $v ensemble of $n" | tee -a $FL; }
for fz in $FIRES; do
  C=$RUNS/a52/curing_$fz.npz
  for k in 0 1 2 3 4 5 6 7; do runseed M6 $fz $k --tg1 --curing $C --cr1; done
  merge M6 $fz 8
  for k in 0 1 2 3; do runseed M6noTG1 $fz $k --curing $C --cr1; done; merge M6noTG1 $fz 4
  for k in 0 1 2 3; do runseed M6noF2 $fz $k --tg1 --cr1; done; merge M6noF2 $fz 4
  for k in 0 1 2 3; do runseed M6noCR1 $fz $k --tg1 --curing $C; done; merge M6noCR1 $fz 4
  echo "$(date -u +%T) $fz FIRE_DONE" | tee -a $FL
done
echo "$(date -u +%FT%TZ) RUNS_DONE" | tee -a $FL; card fire-a52 --state finished
