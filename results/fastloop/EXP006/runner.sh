#!/bin/bash
# EXP-2026-006: ember setting #17 (EC-R1, confirmed in EXP-2026-001) on the fast-loop fires, seeds 0-3, full windows.
# The fast loop's frozen M5 command (results/fastloop/run.sh) at the pinned worktree wt-cal (7aec255), with ONLY the five ember
# numbers changed through run_fire.py --params (the file ember_cal.py writes). Paired M5 = the saved M5 seeds 0-3 (a52_score.m5_run).
# Restart-safe: a seed with result.json is not rerun. One seed at a time, 8 threads, nice 10. Off-switch check done before launch
# (runs/fastloop/EXP006/marshall_2021/M5chk/seed0 = saved M5 seed 0, bit for bit).
# Launch: setsid nohup bash runs/exp006_fastloop.sh > runs/fastloop/EXP006/run.out 2>&1 < /dev/null &
D=/mnt/c/Users/kylew/Desktop/FireSim; cd $D/wt-cal; PY=$HOME/miniforge3/envs/windsim/bin/python; G="/mnt/c/Program Files/Git/cmd/git.exe"
B=$D/runs/fastloop/EXP006; mkdir -p $B
export SPARC_EXP=FireSim/EXP-2026-006 SPARC_LIVE_LOG=/mnt/c/Users/kylew/sparc-live/logs/Fire--exp006-fastloop.log
export OMP_NUM_THREADS=8 NUMBA_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8 CUDA_VISIBLE_DEVICES=
L=$SPARC_LIVE_LOG; log() { echo "$(date -u +%T) $*" | tee -a $B/run.log >> $L; }
CARD=/mnt/c/Users/kylew/Documents/GitHub/climate-home-inspection/tools/live/card.sh
card() { [ -f $CARD ] && bash $CARD "$@" > /dev/null 2>&1; }
FROZEN="--candidate M3 --wind hrrr --gust-share 0 --road-cross 0 --ember-wind surface --max-minutes 115 --hold-flame 2.44 --hold-after-event --ember-source fuel-after-event --fuel-disturbance ads --house-survival 0.7121"
PF=$B/params.json
cat > $PF <<'EOF'
{"embers": {"gen": 2.7616908307354584e-05, "d_med": 397.1597597456147, "sig_theta": 0.0626584617687808, "p_ign": 0.3},
 "houses": {"brands": 56.4727550485952}}
EOF
START=$("$G" rev-parse HEAD | tr -d '\r')
pinned() { "$G" diff --quiet $START -- firesim scripts/wind_event.py scripts/run_fire.py 2>/dev/null; }
[ "${START:0:7}" = 7aec255 ] && pinned || { log "not at 7aec255 or model code changed; stopping"; echo "$(date -u +%T) ALL_DONE rc=1" >> $L; exit 1; }
cfg() { case $1 in almeda_2020) echo fires/blind/$1.json;; *) echo fires/$1.json;; esac; }
held() { [ -e /mnt/c/Users/kylew/sparc-live/no-wsl ] || [ -e ~/sparc-live/no-wsl ] || [ -e ~/firesim_ws/fastloop_pause ]; }
memfree() { awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo; }
log "[start] EXP-2026-006 at $START pid $$, params $PF"
card fire-exp006 Fire "EXP-2026-006 ember #17 fast loop" 12 "$L" "Improve the fire model under the new standard"
n=0; rc=0
for fz in marshall_2021 east_troublesome_2020 almeda_2020; do
  for k in 0 1 2 3; do
    n=$((n+1)); O=$B/$fz/fix/seed$k
    if [ -e $O/result.json ]; then log "job $n of 12 ($fz seed $k) already done"; continue; fi
    while held || [ $(memfree) -lt 21 ]; do sleep 120; done
    ok=0
    for try in 1 2; do
      rm -rf $O; mkdir -p $O; log "job $n of 12 ($fz seed $k, try $try)"; t0=$(date +%s)
      nice -n 10 $PY scripts/run_fire.py $(cfg $fz) $D/data $O $FROZEN --params $PF --seeds 1 --seed-start $k > $O/stdout.txt 2>&1; r=$?
      if [ -e $O/result.json ]; then log "job $n done in $(( $(date +%s) - t0 )) s"; ok=1; break; fi
      mv $O ${O}_failed$try; log "job $n failed rc=$r"
    done
    [ $ok = 1 ] || { rc=1; break 2; }
  done
  Dz=$B/$fz/fix; prev=$Dz/seed0
  for k in 1 2 3; do M=$Dz/merge$k; [ -e $M/result.json ] || $PY scripts/merge_seeds.py $(cfg $fz) $D/data $M $prev $Dz/seed$k >> $B/run.log 2>&1; prev=$M; done
  rm -rf $Dz/ens; cp -r $prev $Dz/ens; log "$fz ensemble of 4"
done
if [ $rc = 0 ]; then
  $PY scripts/fl_score.py $D/data $D/runs EXP006 $B fix > $B/score.out 2>&1; rc=$?; log "scored rc=$rc"
fi
log "ALL_DONE rc=$rc"
[ $rc = 0 ] && card fire-exp006 done || card fire-exp006 failed
exit $rc
