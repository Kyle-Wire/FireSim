#!/bin/bash
# EXP-2026-033: M5 seed 0 on the rebuilt Almeda inputs (FROZEN fast-loop command, no switch, one thread, c978737 model code),
# compared cell for cell and house for house with the saved fast-loop M5 seed 0 (offswitch.py). Marshall is not run: its
# LF2020 fuels could not be rebuilt (ScienceBase download now behind a captcha). Cap 1 core-hour. Written 16 Dec 2026.
D=/mnt/c/Users/kylew/Desktop/FireSim; W=$D/wt-yugfdn; cd $W; PY=$HOME/miniforge3/envs/windsim/bin/python; G="/mnt/c/Program Files/Git/cmd/git.exe"
B=$D/runs/fastloop/EXP033; mkdir -p $B; R=$W/results/fastloop/EXP033
export OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
log() { echo "$(date -u +%T) $*" | tee -a $B/run.log; }
FROZEN="--candidate M3 --wind hrrr --gust-share 0 --road-cross 0 --ember-wind surface --max-minutes 115 --hold-flame 2.44 --hold-after-event --ember-source fuel-after-event --fuel-disturbance ads --house-survival 0.7121"
"$G" diff --quiet --diff-filter=a c978737 -- firesim scripts 2>/dev/null || { log "model code differs from c978737; stopping"; exit 1; }
F=almeda_2020; O=$B/$F/M5chk/seed0; rm -rf $O; mkdir -p $O
echo "[1/2] $F seed 0, FROZEN alone"; log "[1/2] $F seed 0 start"; t0=$(date +%s)
timeout 3600 nice -n 10 $PY scripts/run_fire.py fires/blind/$F.json $D/data $O $FROZEN --seeds 1 --seed-start 0 > $O/stdout.txt 2>&1; r=$?
dt=$(( $(date +%s) - t0 )); echo -e "$F\t0\t$dt\trc=$r" >> $B/cost.tsv; log "[1/2] $F seed 0 rc=$r in $dt s"
[ -e $O/result.json ] || { log "run did not finish: $(tail -1 $O/stdout.txt)"; exit 1; }
echo "[2/2] compare with the saved M5 seed 0"
$PY $R/offswitch.py $D/data $D/runs $O $F | tee -a $B/run.log; rc=${PIPESTATUS[0]}
log "[2/2] identical=$([ $rc = 0 ] && echo yes || echo no); core-hours $(awk "BEGIN{printf \"%.3f\", $dt/3600}")"
exit 0
