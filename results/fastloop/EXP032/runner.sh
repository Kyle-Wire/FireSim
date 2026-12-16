#!/bin/bash
# EXP-2026-032: C1 (--crown-rate cruz05) and C1 + CS1 (--crown-rate cruz05 --crown-lb r91c) on East Troublesome, seeds 0-3,
# against the saved fast-loop M5 seeds (EXP-030's off-switch check holds at this code). Pattern of results/fastloop/EXP030/runner.sh:
# FROZEN M5 flags, one thread, cap 3 core-hours for the whole job (each run's `timeout` = what is left; a cut run is reported, not
# scored). Order: the scored row C1CS1 first [1-4/8], then C1 (report only) [5-8/8]. Model code pin: c978737 for every file that
# existed there (commits since then only ADD analysis scripts not read by run_fire.py). Written 16 Dec 2026.
D=/mnt/c/Users/kylew/Desktop/FireSim; W=$D/wt-yugfdn; cd $W; PY=$HOME/miniforge3/envs/windsim/bin/python; G="/mnt/c/Program Files/Git/cmd/git.exe"
B=$D/runs/fastloop/EXP032; mkdir -p $B; F=east_troublesome_2020
export OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
log() { echo "$(date -u +%T) $*" | tee -a $B/run.log; }
FROZEN="--candidate M3 --wind hrrr --gust-share 0 --road-cross 0 --ember-wind surface --max-minutes 115 --hold-flame 2.44 --hold-after-event --ember-source fuel-after-event --fuel-disturbance ads --house-survival 0.7121"
CAP=10800; USED=0; COST=$B/cost.tsv; [ -f $COST ] && USED=$(awk '{s+=$3} END{print s+0}' $COST)
"$G" diff --quiet --diff-filter=a c978737 -- firesim scripts 2>/dev/null || { log "model code differs from c978737; stopping"; exit 1; }
held() { [ -e /mnt/c/Users/kylew/sparc-live/no-wsl ] || [ -e ~/firesim_ws/fastloop_pause ]; }
memfree() { awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo; }
run() {  # run <tag> <row> <seed> <flags...>
  local tag=$1 row=$2 k=$3 O=$B/$F/$2/seed$3; shift 3
  if [ -e $O/result.json ]; then log "$tag $row seed $k already done"; return 0; fi
  while held || [ $(memfree) -lt 12 ]; do sleep 120; done
  local left=$((CAP - USED)); [ $left -gt 60 ] || { log "$tag $row seed $k NOT RUN: budget used ($USED of $CAP core-s)"; return 3; }
  rm -rf $O; mkdir -p $O; log "$tag $row seed $k start (budget left $left core-s)"; local t0=$(date +%s)
  timeout $left nice -n 10 $PY scripts/run_fire.py fires/$F.json $D/data $O "$@" --seeds 1 --seed-start $k > $O/stdout.txt 2>&1; local r=$?
  local dt=$(( $(date +%s) - t0 )); USED=$((USED + dt)); echo -e "$row\t$k\t$dt\t$tag\trc=$r" >> $COST
  if [ -e $O/result.json ]; then log "$tag $row seed $k done in $dt s (core-h so far $(awk "BEGIN{printf \"%.2f\", $USED/3600}"))"; return 0; fi
  if [ $r = 124 ]; then log "$tag $row seed $k CUT by the 3 core-h budget after $dt s"; return 3; fi
  if grep -q "stopped by --max-minutes" $O/stdout.txt; then log "$tag $row seed $k CUT by the 115 min wall cap: $(grep -m1 'stopped by' $O/stdout.txt)"; return 3; fi
  log "$tag $row seed $k FAILED rc=$r: $(tail -1 $O/stdout.txt)"; return 1
}
merge() {  # merge seeds 0-3 of <row> into <row>/ens
  local Dz=$B/$F/$1 prev=$B/$F/$1/seed0
  for k in 1 2 3; do M=$Dz/merge$k; [ -e $M/result.json ] || $PY scripts/merge_seeds.py fires/$F.json $D/data $M $prev $Dz/seed$k >> $B/run.log 2>&1 || return 1; prev=$M; done
  rm -rf $Dz/ens; cp -r $prev $Dz/ens; log "$1 ensemble of 4"
}
score() {  # score <row>: score_one.py reads <fixdir>/<fire>/fix/ens, so give it a per-row view
  local V=$B/view_$1; mkdir -p $V/$F; ln -sfn $B/$F/$1 $V/$F/fix
  $PY results/fastloop/EXP030/score_one.py $D/data $D/runs $V $F > $B/score_$1.out 2>&1 && cp results/fastloop/EXP030/score.json $B/score_$1.json && log "$1 scored" && tail -1 $B/score_$1.out >> $B/run.log
  "$G" checkout -- results/fastloop/EXP030/score.json 2>/dev/null   # score_one.py writes its EXP030 path; keep EXP-030's file
}
log "[start] EXP-2026-032 run ${SPARC_RUN_ID:-?} at $("$G" rev-parse --short HEAD | tr -d '\r') pid $$, one thread, cap $CAP core-s, used $USED"
n=0; rc=0
for row in C1CS1 C1; do
  case $row in C1) X="--crown-rate cruz05";; C1CS1) X="--crown-rate cruz05 --crown-lb r91c";; esac
  ok=1
  for k in 0 1 2 3; do n=$((n+1)); echo "[$n/8] $row seed $k: FROZEN + $X"
    run "[$n/8]" $row $k $FROZEN $X || { r=$?; ok=0; [ $r = 1 ] && rc=1; break; }
  done
  [ $rc = 1 ] && break
  if [ $ok = 1 ]; then merge $row && score $row || { rc=1; log "$row merge/score failed"; }; else log "$row not complete: not scored"; [ $r = 3 ] && break; fi
done
log "core-hours used $(awk "BEGIN{printf \"%.3f\", $USED/3600}") of 3"
exit $rc
