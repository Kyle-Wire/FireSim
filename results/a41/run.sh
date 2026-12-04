#!/bin/bash
# PROTOCOL-FIRE A41: M5 + N1 (the FREEZE command plus --neighbour-kernel nist) on the seven fires with damage records,
# 8 seeds, one seed per run, 115-minute cap, CPU only. Detached and resumable: a seed with a result.json is kept; a
# fire with a merged ensemble is kept. Each fire's result.json and map go to results/a41/<fire>/ and are pushed.
# Launch: setsid nohup bash results/a41/run.sh > results/a41/run.log 2>&1 < /dev/null &
REPO=/mnt/c/Users/kylew/Desktop/FireSim/repo; DATA=/mnt/c/Users/kylew/Desktop/FireSim/data; RUNS=/mnt/c/Users/kylew/Desktop/FireSim/runs
PY=/home/kylew/miniforge3/envs/windsim/bin/python; G="/mnt/c/Program Files/Git/cmd/git.exe"
LD=/home/kylew/sparc-live-logs; mkdir -p $LD; FL=$LD/Fire--a41.log
export OMP_NUM_THREADS=8 NUMBA_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
FROZEN="--candidate M3 --wind hrrr --gust-share 0 --road-cross 0 --ember-wind surface --max-minutes 115 --hold-flame 2.44 --hold-after-event --ember-source fuel-after-event --fuel-disturbance ads --house-survival 0.7121"
FIRES="marshall_2021 east_troublesome_2020 almeda_2020 tubbs_2017 camp_2018 eaton_2025 palisades_2025"
card() { (cd /mnt/c/Users/kylew/Documents/GitHub/climate-home-inspection && cmd.exe /c python tools/live/live.py card "$@" > /dev/null 2>&1); }
memfree() { awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo; }
wincpu() { powershell.exe -NoProfile -Command "(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average" 2>/dev/null | tr -dc '0-9.' | cut -d. -f1; }
gate() {   # holds, 21 GB free in WSL, and Windows CPU under 60 % before a seed starts (flood keeps priority)
  while true; do
    if [ -e /mnt/c/Users/kylew/sparc-live/no-wsl ] || [ -e ~/sparc-live/no-wsl ]; then sleep 300; continue; fi
    [ $(memfree) -lt 21 ] && { sleep 120; continue; }
    c=$(wincpu); [ -n "$c" ] && [ "$c" -gt 60 ] && { echo "$(date -u +%T) waiting: Windows CPU ${c} %" >> $FL; sleep 300; continue; }
    break
  done; }
cfg() { case $1 in almeda_2020|eaton_2025|palisades_2025) echo fires/blind/$1.json;; *) echo fires/$1.json;; esac; }
cd $REPO
# seal: model code = FREEZE code_commit except the A41 kernel option (exp default unchanged) and, from 4 Dec 2026, the
# A43/A44 U1 option files (urban.py, real.py, rothermel.py, data/urban_fuels.csv, run_fire.py): they add --urban-fuel,
# which this command does not pass, and FM9's fuel number 9, which no LANDFIRE FBFM40 cell carries (RUNLOG.md)
"$G" diff --quiet 52a2c69 HEAD -- firesim scripts/wind_event.py ':!firesim/structures.py' ':!firesim/urban.py' ':!firesim/real.py' ':!firesim/rothermel.py' ':!firesim/data/urban_fuels.csv' ':!scripts/run_fire.py' || { echo "seal: model code moved beyond A41" | tee -a $FL; exit 1; }
echo "[start] $(date -u +%FT%TZ) A41 M5+N1, seven fires, 8 seeds" > $FL
card fire-a41 --owner Fire --name "A41 M5+N1 seven fires (WSL)" --log $FL --where wsl --state running
for fz in $FIRES; do
  E=$RUNS/${fz}_M5N1_ens
  if [ -e $E/result.json ]; then echo "$fz ensemble kept" | tee -a $FL; continue; fi
  for k in 0 1 2 3 4 5 6 7; do
    O=$RUNS/${fz}_M5N1_s$k
    [ -e $O/result.json ] && continue
    for try in 1 2 3; do
      gate; rm -rf $O; mkdir -p $O
      echo "$(date -u +%T) $fz seed $k (try $try)" | tee -a $FL
      ( $PY scripts/run_fire.py $(cfg $fz) $DATA $O $FROZEN --neighbour-kernel nist --seeds 1 --seed-start $k > $O/stdout.txt 2>&1 ) &
      P=$!; killed=0
      while kill -0 $P 2>/dev/null; do
        if [ $(memfree) -lt 3 ]; then pkill -P $P; kill $P 2>/dev/null; killed=1; echo "$(date -u +%T) $fz seed $k: memory watchdog stop" | tee -a $FL; fi
        sleep 20
      done
      wait $P; rc=$?
      if [ -e $O/result.json ]; then echo "$(date -u +%T) $fz seed $k done rc=$rc $(grep -o '"seconds": [0-9.]*' $O/result.json)" | tee -a $FL; break; fi
      mv $O ${O}_failed$try; echo "$(date -u +%T) $fz seed $k failed rc=$rc killed=$killed" | tee -a $FL
    done
    [ -e $O/result.json ] || { echo "$fz seed $k failed three times; stopping" | tee -a $FL; card fire-a41 --state failed; exit 1; }
  done
  prev=$RUNS/${fz}_M5N1_s0
  for k in 1 2 3 4 5 6 7; do
    M=$RUNS/${fz}_M5N1_merge$k; [ -e $M/result.json ] || $PY scripts/merge_seeds.py $(cfg $fz) $DATA $M $prev $RUNS/${fz}_M5N1_s$k >> $FL 2>&1
    prev=$M
  done
  rm -rf $E; cp -r $prev $E
  mkdir -p results/a41/$fz && cp $E/result.json results/a41/$fz/ && cp $E/map.png results/a41/$fz/ 2>/dev/null
  for k in 0 1 2 3 4 5 6 7; do cp $RUNS/${fz}_M5N1_s$k/result.json results/a41/$fz/result_s$k.json; done
  "$G" add results/a41/$fz && "$G" -c user.name="Kyle Wire" commit -q -m "A41 M5+N1 runs: $fz, 8 seeds (exploration; spent fire)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" && { "$G" fetch -q origin claude/project-thread-duioh2 && "$G" merge -q --no-edit FETCH_HEAD; "$G" push -q origin claude/project-thread-duioh2; }
  echo "$(date -u +%T) $fz ensemble done and pushed" | tee -a $FL
done
echo "$(date -u +%FT%TZ) RUNS_DONE" | tee -a $FL; card fire-a41 --state finished
