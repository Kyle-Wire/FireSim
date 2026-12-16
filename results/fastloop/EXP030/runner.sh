#!/bin/bash
# EXP-2026-030 (A1): H3o (--hold-after-event --hold-op 6) no-harm check on East Troublesome and Almeda, fast loop, seeds 0-3.
# Pattern of results/fastloop/EXP006/runner.sh: the fast loop's FROZEN M5 command and data dir, cfg() with almeda in fires/blind,
# but NO --params, one thread per run, run from worktree wt-yugfdn at c978737 model code. Paired M5 = the saved fast-loop M5
# seeds 0-3 (fl_score.py / a52_score.m5_run). Order (A1): [1/9] off-switch check (ET seed 0, FROZEN alone, must equal saved M5
# seed 0 cell for cell and house for house, else STOP), [2-5/9] ET seeds 0-3 + --hold-op 6, [6-9/9] Almeda seeds 0-3 + --hold-op 6,
# then Eaton seeds 0-3 + --hold-op 6 (report only) only if the cost so far is <= 2.5 core-hours.
# Cap 4 core-hours (wall s x 1 thread) for the whole job: each run gets `timeout` = what is left; a run stopped by the budget or
# by --max-minutes 115 is recorded as cut and the job stops (a cut run is never scored as finished).
# Marshall is not rerun (H3o hour 19 > its 14 h window, unchanged by construction, A1): fl_score.py needs a Marshall fix row, so
# runs/fastloop/EXP030/marshall_2021/fix/{seed0,ens} are links to the saved M5 run and Marshall's bits delta is 0 by that choice.
# Launched by CHI tools/os/launch.sh <run_id> Fire -- bash <this file>. Written 16 Dec 2026.
D=/mnt/c/Users/kylew/Desktop/FireSim; W=$D/wt-yugfdn; cd $W; PY=$HOME/miniforge3/envs/windsim/bin/python; G="/mnt/c/Program Files/Git/cmd/git.exe"
B=$D/runs/fastloop/EXP030; mkdir -p $B; R=$W/results/fastloop/EXP030
export OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
log() { echo "$(date -u +%T) $*" | tee -a $B/run.log; }
FROZEN="--candidate M3 --wind hrrr --gust-share 0 --road-cross 0 --ember-wind surface --max-minutes 115 --hold-flame 2.44 --hold-after-event --ember-source fuel-after-event --fuel-disturbance ads --house-survival 0.7121"
H3O="--hold-op 6"; CAP=14400; USED=0; COST=$B/cost.tsv; [ -f $COST ] && USED=$(awk '{s+=$3} END{print s+0}' $COST)
"$G" diff --quiet c978737 -- firesim scripts 2>/dev/null || { log "model code differs from c978737; stopping"; exit 1; }
cfg() { case $1 in almeda_2020|eaton_2025) echo fires/blind/$1.json;; *) echo fires/$1.json;; esac; }
held() { [ -e /mnt/c/Users/kylew/sparc-live/no-wsl ] || [ -e ~/firesim_ws/fastloop_pause ]; }
memfree() { awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo; }
# run <tag> <fire> <seed> <outdir> <extra flags...>
run() {
  local tag=$1 fz=$2 k=$3 O=$4; shift 4
  if [ -e $O/result.json ]; then log "$tag $fz seed $k already done"; return 0; fi
  while held || [ $(memfree) -lt 12 ]; do sleep 120; done
  local left=$((CAP - USED)); [ $left -gt 60 ] || { log "$tag $fz seed $k NOT RUN: budget used ($USED of $CAP core-s)"; return 3; }
  rm -rf $O; mkdir -p $O; log "$tag $fz seed $k start (budget left $left core-s)"; local t0=$(date +%s)
  timeout $left nice -n 10 $PY scripts/run_fire.py $(cfg $fz) $D/data $O "$@" --seeds 1 --seed-start $k > $O/stdout.txt 2>&1; local r=$?
  local dt=$(( $(date +%s) - t0 )); USED=$((USED + dt)); echo -e "$fz\t$k\t$dt\t$tag\trc=$r" >> $COST
  local h=$(grep -m1 "^H3o:" $O/stdout.txt); [ -n "$h" ] && echo -e "$fz\tseed$k\t$h" >> $B/h3o_lines.tsv
  if [ -e $O/result.json ]; then log "$tag $fz seed $k done in $dt s (core-h so far $(awk "BEGIN{printf \"%.2f\", $USED/3600}")) ${h:-no H3o line}"; return 0; fi
  if [ $r = 124 ]; then log "$tag $fz seed $k CUT by the 4 core-h budget after $dt s"; return 3; fi
  if grep -q "stopped by --max-minutes" $O/stdout.txt; then log "$tag $fz seed $k CUT by the 115 min wall cap: $(grep -m1 'stopped by' $O/stdout.txt)"; return 3; fi
  log "$tag $fz seed $k FAILED rc=$r: $(tail -1 $O/stdout.txt)"; return 1
}
merge() {  # merge seeds 0-3 of <fire> under <sub> into ens
  local fz=$1 Dz=$B/$1/$2 prev=$B/$1/$2/seed0
  for k in 1 2 3; do M=$Dz/merge$k; [ -e $M/result.json ] || $PY scripts/merge_seeds.py $(cfg $fz) $D/data $M $prev $Dz/seed$k >> $B/run.log 2>&1 || return 1; prev=$M; done
  rm -rf $Dz/ens; cp -r $prev $Dz/ens; log "$fz ensemble of 4"
}
log "[start] EXP-2026-030 run ${SPARC_RUN_ID:-?} at $("$G" rev-parse --short HEAD | tr -d '\r') pid $$, one thread, cap $CAP core-s, used $USED"
# [1/9] off-switch check
echo "[1/9] off-switch check: ET seed 0, FROZEN alone"
run "[1/9]" east_troublesome_2020 0 $B/east_troublesome_2020/M5chk/seed0 $FROZEN || { log "ALL_DONE-blocked: off-switch run did not finish"; exit 1; }
$PY $R/offswitch.py $D/data $D/runs $B/east_troublesome_2020/M5chk/seed0 | tee -a $B/run.log
[ ${PIPESTATUS[0]} = 0 ] || { log "OFF-SWITCH CHECK FAILED: no H3o rows run (A1)"; exit 1; }
log "off-switch check passed"
n=1; rc=0
for fz in east_troublesome_2020 almeda_2020; do
  for k in 0 1 2 3; do n=$((n+1)); echo "[$n/9] $fz seed $k, FROZEN + $H3O"
    run "[$n/9]" $fz $k $B/$fz/fix/seed$k $FROZEN $H3O || { rc=$?; break 2; }
  done
  merge $fz fix || { rc=1; log "$fz merge failed"; break; }
done
if [ $rc = 0 ]; then
  M=$($PY -c "import sys; sys.path[:0]=['scripts','.']; import a52_score as SC; print(SC.m5_run('marshall_2021','$D/runs'))")
  mkdir -p $B/marshall_2021/fix; for s in seed0 ens; do [ -e $B/marshall_2021/fix/$s ] || ln -s $M $B/marshall_2021/fix/$s; done
  $PY scripts/fl_score.py $D/data $D/runs EXP030 $B fix > $B/score.out 2>&1; rc=$?; log "scored rc=$rc"; tail -25 $B/score.out >> $B/run.log
fi
if [ $rc = 0 ]; then
  if [ $USED -le 9000 ]; then
    for k in 0 1 2 3; do run "[Eaton $((k+1))/4]" eaton_2025 $k $B/eaton_2025/fix/seed$k $FROZEN $H3O || { log "Eaton stopped at seed $k"; break; }; done
    [ -e $B/eaton_2025/fix/seed3/result.json ] && merge eaton_2025 fix
  else log "Eaton skipped: cost so far $(awk "BEGIN{printf \"%.2f\", $USED/3600}") core-h > 2.5 (A1)"; fi
fi
log "core-hours used $(awk "BEGIN{printf \"%.3f\", $USED/3600}") of 4"
exit $rc
