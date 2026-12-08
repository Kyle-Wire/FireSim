#!/bin/bash
# PROTOCOL-FIRE A55 (+ addendum) cycle-2 rehearsal: M6c = FREEZE (M5) command + --tg1 --cr1 (no curing), 8 seeds;
# TG1 off (--cr1 only) and CR1 off (--tg1 only), seeds 0-3. Fires Marshall, East Troublesome, Almeda (cheapest first).
# F4b (s refit on all seven DEV fires) acts at scoring only. CPU only, 8 threads, nice 10, one seed per run, 115-minute
# cap, in sequence. Seeds go to runs/a55/<fire>/<variant>/seed<N>; a seed with a result.json is kept (restart-safe).
# M6c seeds 0-3 equal A52's M6noF2 runs (same flags, same model code since e52c441; checked bit for bit on the smoke
# seed, Marshall seed 0): with REUSE=1 those are copied in (provenance file REUSED_FROM) instead of rerun.
# The model code is pinned to the commit at launch: if firesim/, run_fire.py or wind_event.py move, the chain stops.
# Launch: REUSE=1 setsid nohup bash results/a55_rehearsal/run.sh > results/a55_rehearsal/run.log 2>&1 < /dev/null &
REPO=/mnt/c/Users/kylew/Desktop/FireSim/repo; DATA=/mnt/c/Users/kylew/Desktop/FireSim/data; RUNS=/mnt/c/Users/kylew/Desktop/FireSim/runs
PY=/home/kylew/miniforge3/envs/windsim/bin/python; G="/mnt/c/Program Files/Git/cmd/git.exe"
LD=/home/kylew/sparc-live-logs; mkdir -p $LD $RUNS/a55; FL=$LD/Fire--a55.log; AL=$RUNS/a55/a55.log
export OMP_NUM_THREADS=8 NUMBA_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
FROZEN="--candidate M3 --wind hrrr --gust-share 0 --road-cross 0 --ember-wind surface --max-minutes 115 --hold-flame 2.44 --hold-after-event --ember-source fuel-after-event --fuel-disturbance ads --house-survival 0.7121"
FIRES="${FIRES:-marshall_2021 east_troublesome_2020 almeda_2020}"
log() { echo "$(date -u +%T) $*" | tee -a $FL >> $AL; }
card() { (cd /mnt/c/Users/kylew/Documents/GitHub/climate-home-inspection && cmd.exe /c python tools/live/live.py card "$@" > /dev/null 2>&1); }
memfree() { awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo; }
wincpu() { powershell.exe -NoProfile -Command "(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average" 2>/dev/null | tr -dc '0-9.' | cut -d. -f1; }
gate() {
  while true; do
    if [ -e /mnt/c/Users/kylew/sparc-live/no-wsl ] || [ -e ~/sparc-live/no-wsl ] || [ -e ~/firesim_ws/a55_pause ]; then log "waiting: hold file"; sleep 300; continue; fi
    [ $(memfree) -lt 21 ] && { sleep 120; continue; }
    c=$(wincpu); [ -n "$c" ] && [ "$c" -gt 60 ] && { log "waiting: Windows CPU ${c} %"; sleep 300; continue; }
    break
  done; }
cfg() { case $1 in almeda_2020|eaton_2025|palisades_2025) echo fires/blind/$1.json;; *) echo fires/$1.json;; esac; }
cd $REPO
START=$("$G" rev-parse HEAD | tr -d '\r')
pinned() { "$G" diff --quiet $START -- firesim scripts/wind_event.py scripts/run_fire.py 2>/dev/null; }
pinned || { log "model code has uncommitted changes; stopping"; exit 1; }
log "[start] A55 rehearsal at $START pid $$"
card fire-a55 --owner Fire --name "A55 rehearsal M6c + ablations, 3 fires (WSL)" --log $FL --where wsl --state running
runseed() {   # variant fire seed flags...
  local v=$1 fz=$2 k=$3; shift 3; local O=$RUNS/a55/$fz/$v/seed$k
  [ -e $O/result.json ] && return 0
  if [ "$v" = M6c ] && [ $k -lt 4 ] && [ "${REUSE:-0}" = 1 ] && [ -e $RUNS/${fz}_A52M6noF2_s$k/result.json ]; then
    mkdir -p $(dirname $O); rm -rf $O; cp -r $RUNS/${fz}_A52M6noF2_s$k $O; echo "runs/${fz}_A52M6noF2_s$k (A52 rehearsal, same flags and model code)" > $O/REUSED_FROM
    log "$fz $v seed $k reused from A52 M6noF2"; return 0
  fi
  for try in 1 2 3; do
    gate; pinned || { log "model code moved since $START; stopping"; card fire-a55 --state failed; exit 1; }
    rm -rf $O; mkdir -p $O
    log "$fz $v seed $k (try $try)"
    ( nice -n 10 $PY scripts/run_fire.py $(cfg $fz) $DATA $O $FROZEN "$@" --seeds 1 --seed-start $k > $O/stdout.txt 2>&1 ) &
    P=$!; killed=0
    while kill -0 $P 2>/dev/null; do
      if [ $(memfree) -lt 3 ]; then pkill -P $P; kill $P 2>/dev/null; killed=1; log "$fz $v seed $k: memory watchdog stop"; fi
      sleep 20
    done
    wait $P; rc=$?
    if [ -e $O/result.json ]; then log "$fz $v seed $k done rc=$rc $(grep -o '"seconds": [0-9.]*' $O/result.json)"; return 0; fi
    mv $O ${O}_failed$try; log "$fz $v seed $k failed rc=$rc killed=$killed"
  done
  log "$fz $v seed $k failed three times; stopping"; card fire-a55 --state failed; exit 1; }
merge() {   # variant fire nseeds
  local v=$1 fz=$2 n=$3 D=$RUNS/a55/$2/$1; local prev=$D/seed0 E=$D/ens
  [ -e $E/result.json ] && return 0
  for k in $(seq 1 $((n-1))); do
    M=$D/merge$k; [ -e $M/result.json ] || $PY scripts/merge_seeds.py $(cfg $fz) $DATA $M $prev $D/seed$k >> $AL 2>&1
    prev=$M
  done
  rm -rf $E; cp -r $prev $E; log "$fz $v ensemble of $n"; }
for fz in $FIRES; do
  for k in 0 1 2 3 4 5 6 7; do runseed M6c $fz $k --tg1 --cr1; done; merge M6c $fz 8
  for k in 0 1 2 3; do runseed noTG1 $fz $k --cr1; done; merge noTG1 $fz 4
  for k in 0 1 2 3; do runseed noCR1 $fz $k --tg1; done; merge noCR1 $fz 4
  log "$fz FIRE_DONE"
done
log "RUNS_DONE"; card fire-a55 --state finished
