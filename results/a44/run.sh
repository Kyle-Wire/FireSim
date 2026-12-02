#!/bin/bash
# PROTOCOL-FIRE A43 step 5 with A44's U1b: M5 + U1b (the FREEZE command plus --urban-fuel fm9n, M5's house step
# --neighbour-kernel exp) on the seven fires with damage records, 8 seeds, one seed per run, 115-minute cap, CPU only.
# A copy of results/a41/run.sh with three additions: it waits for the A41 chain to finish (RUNS_DONE) before its first
# seed; its gate also waits inside any UTC window listed in results/a44/windows.txt ("START END" per line, ISO times;
# another job's memory window) and while ~/firesim_ws/a44_pause exists; the seal pins the model code to SEAL (the
# commit with U1b, b1c9a7c) instead of the FREEZE commit, after checking that SEAL differs from FREEZE only by the
# A41/A43/A44 options (defaults unchanged). Detached and resumable: a seed with a result.json is kept; a fire with a
# merged ensemble is kept. A seed without a result (cap, watchdog) is rerun whole (same seed number, same draws) and
# logged; each fire's result.json and map go to results/a44/<fire>/ and are pushed.
# Launch: setsid nohup bash results/a44/run.sh > results/a44/run.log 2>&1 < /dev/null &
REPO=/mnt/c/Users/kylew/Desktop/FireSim/repo; DATA=/mnt/c/Users/kylew/Desktop/FireSim/data; RUNS=/mnt/c/Users/kylew/Desktop/FireSim/runs
PY=/home/kylew/miniforge3/envs/windsim/bin/python; G="/mnt/c/Program Files/Git/cmd/git.exe"
LD=/home/kylew/sparc-live-logs; mkdir -p $LD; FL=$LD/Fire--a44.log; A41=$LD/Fire--a41.log
SEAL=b1c9a7c56b3a01efcd1685c8f73b2ff846f8a55d
export OMP_NUM_THREADS=8 NUMBA_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
FROZEN="--candidate M3 --wind hrrr --gust-share 0 --road-cross 0 --ember-wind surface --max-minutes 115 --hold-flame 2.44 --hold-after-event --ember-source fuel-after-event --fuel-disturbance ads --house-survival 0.7121"
FIRES="marshall_2021 east_troublesome_2020 almeda_2020 tubbs_2017 camp_2018 eaton_2025 palisades_2025"
card() { (cd /mnt/c/Users/kylew/Documents/GitHub/climate-home-inspection && cmd.exe /c python tools/live/live.py card "$@" > /dev/null 2>&1); }
memfree() { awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo; }
wincpu() { powershell.exe -NoProfile -Command "(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average" 2>/dev/null | tr -dc '0-9.' | cut -d. -f1; }
inwindow() {   # 0 if now is inside a window of results/a44/windows.txt
  local now=$(date -u +%s) a b
  [ -e $REPO/results/a44/windows.txt ] || return 1
  while read -r a b; do
    [ -z "$a" ] || [ "${a:0:1}" = "#" ] && continue
    [ $now -ge $(date -u -d "$a" +%s) ] && [ $now -lt $(date -u -d "$b" +%s) ] && return 0
  done < $REPO/results/a44/windows.txt; return 1; }
gate() {   # holds, pause file, memory windows, 21 GB free in WSL, Windows CPU under 60 % (flood keeps priority)
  while true; do
    if [ -e /mnt/c/Users/kylew/sparc-live/no-wsl ] || [ -e ~/sparc-live/no-wsl ] || [ -e ~/firesim_ws/a44_pause ]; then sleep 300; continue; fi
    inwindow && { echo "$(date -u +%T) waiting: memory window (results/a44/windows.txt)" >> $FL; sleep 600; continue; }
    [ $(memfree) -lt 21 ] && { sleep 120; continue; }
    c=$(wincpu); [ -n "$c" ] && [ "$c" -gt 60 ] && { echo "$(date -u +%T) waiting: Windows CPU ${c} %" >> $FL; sleep 300; continue; }
    break
  done; }
cfg() { case $1 in almeda_2020|eaton_2025|palisades_2025) echo fires/blind/$1.json;; *) echo fires/$1.json;; esac; }
cd $REPO
# seal: SEAL's model code = FREEZE's except the option files; HEAD's model code = SEAL's
"$G" diff --quiet 52a2c69 $SEAL -- firesim scripts/wind_event.py scripts/run_fire.py ':!firesim/structures.py' ':!firesim/urban.py' ':!firesim/data/urban_fuels.csv' ':!firesim/real.py' ':!firesim/rothermel.py' ':!scripts/run_fire.py' || { echo "seal: SEAL moved model code beyond A41/A43/A44" | tee -a $FL; exit 1; }
"$G" diff --quiet $SEAL HEAD -- firesim scripts/wind_event.py scripts/run_fire.py || { echo "seal: model code moved beyond SEAL" | tee -a $FL; exit 1; }
echo "[start] $(date -u +%FT%TZ) A44 M5+U1b, seven fires, 8 seeds" >> $FL
until grep -q RUNS_DONE $A41 2>/dev/null && ! pgrep -u kylew -f "bash results/a41/run.sh" > /dev/null; do
  echo "$(date -u +%T) waiting: A41 chain not finished" >> $FL; sleep 900; done
card fire-a44 --owner Fire --name "A44 M5+U1b seven fires (WSL)" --log $FL --where wsl --state running
for fz in $FIRES; do
  E=$RUNS/${fz}_M5U1b_ens
  if [ -e $E/result.json ]; then echo "$fz ensemble kept" | tee -a $FL; continue; fi
  for k in 0 1 2 3 4 5 6 7; do
    O=$RUNS/${fz}_M5U1b_s$k
    [ -e $O/result.json ] && continue
    for try in 1 2 3; do
      gate; rm -rf $O; mkdir -p $O
      echo "$(date -u +%T) $fz seed $k (try $try)" | tee -a $FL
      ( $PY scripts/run_fire.py $(cfg $fz) $DATA $O $FROZEN --urban-fuel fm9n --neighbour-kernel exp --seeds 1 --seed-start $k > $O/stdout.txt 2>&1 ) &
      P=$!; killed=0
      while kill -0 $P 2>/dev/null; do
        if [ $(memfree) -lt 3 ]; then pkill -P $P; kill $P 2>/dev/null; killed=1; echo "$(date -u +%T) $fz seed $k: memory watchdog stop" | tee -a $FL; fi
        sleep 20
      done
      wait $P; rc=$?
      if [ -e $O/result.json ]; then echo "$(date -u +%T) $fz seed $k done rc=$rc $(grep -o '"seconds": [0-9.]*' $O/result.json)" | tee -a $FL; break; fi
      mv $O ${O}_failed$try; echo "$(date -u +%T) $fz seed $k failed rc=$rc killed=$killed" | tee -a $FL
    done
    [ -e $O/result.json ] || { echo "$fz seed $k failed three times; stopping" | tee -a $FL; card fire-a44 --state failed; exit 1; }
  done
  prev=$RUNS/${fz}_M5U1b_s0
  for k in 1 2 3 4 5 6 7; do
    M=$RUNS/${fz}_M5U1b_merge$k; [ -e $M/result.json ] || $PY scripts/merge_seeds.py $(cfg $fz) $DATA $M $prev $RUNS/${fz}_M5U1b_s$k >> $FL 2>&1
    prev=$M
  done
  rm -rf $E; cp -r $prev $E
  mkdir -p results/a44/$fz && cp $E/result.json results/a44/$fz/ && cp $E/map.png results/a44/$fz/ 2>/dev/null
  for k in 0 1 2 3 4 5 6 7; do cp $RUNS/${fz}_M5U1b_s$k/result.json results/a44/$fz/result_s$k.json; done
  "$G" add results/a44/$fz && "$G" -c user.name="Kyle Wire" commit -q -m "A44 M5+U1b runs: $fz, 8 seeds (exploration; spent fire)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" && { "$G" fetch -q origin claude/project-thread-duioh2 && "$G" merge -q --no-edit FETCH_HEAD; "$G" push -q origin claude/project-thread-duioh2; }
  echo "$(date -u +%T) $fz ensemble done and pushed" | tee -a $FL
done
echo "$(date -u +%FT%TZ) RUNS_DONE" | tee -a $FL; card fire-a44 --state finished
