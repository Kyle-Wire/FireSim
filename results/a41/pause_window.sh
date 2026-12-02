#!/bin/bash
# Keep the A41 chain from starting seeds in a time window (InSAR Seattle run needs ~18 GB, 3 Dec 2026 10:00-20:00Z),
# without editing run.sh while it runs and without the shared no-wsl hold (that would stop InSAR too).
# From START: if no seed of ours is running, stop run.sh (it is idle at its gate); if one is running, let it finish
# (the memory watchdog may stop it if memory runs short: preferred over InSAR) and stop run.sh within a second of the
# next seed's start line, killing that just-started seed (run.sh deletes and redoes an unfinished seed on resume).
# At END: relaunch run.sh, which keeps every finished seed and merged ensemble. Logged to the Fire log and pause_window.log.
# Launch: setsid nohup bash results/a41/pause_window.sh 2026-12-03T09:00:00Z 2026-12-03T21:00:00Z > results/a41/pause_window.log 2>&1 < /dev/null &
START=$1; END=$2; REPO=/mnt/c/Users/kylew/Desktop/FireSim/repo; FL=/home/kylew/sparc-live-logs/Fire--a41.log
lg() { echo "$(date -u +%FT%TZ) $*" | tee -a $FL; }
chain() { pgrep -u kylew -f "bash results/a41/run.sh"; }
ours() { pgrep -u kylew -f "scripts/run_fire.py|scripts/merge_seeds.py"; }
s=$(date -u -d "$START" +%s); e=$(date -u -d "$END" +%s); now=$(date -u +%s); [ $s -gt $now ] && sleep $((s - now))
lg "pause window $START to $END begins"
if [ -z "$(chain)" ]; then lg "no A41 chain running; nothing to pause"; exit 0; fi
if ours > /dev/null; then
  lg "a seed is running; letting it finish"
  n0=$(grep -c " seed [0-7] (try" $FL)
  while chain > /dev/null && [ $(grep -c " seed [0-7] (try" $FL) -eq $n0 ] && ! grep -q RUNS_DONE $FL; do sleep 1; done
  grep -q RUNS_DONE $FL && { lg "chain finished all fires; no relaunch needed"; exit 0; }
fi
for p in $(chain); do pkill -P $p 2>/dev/null; kill $p 2>/dev/null; done
sleep 2; pkill -u kylew -f "scripts/run_fire.py" 2>/dev/null
lg "A41 chain stopped for the window (last log line: $(grep ' seed ' $FL | tail -1))"
now=$(date -u +%s); [ $e -gt $now ] && sleep $((e - now))
cd $REPO && setsid nohup bash results/a41/run.sh >> results/a41/run_resume2.log 2>&1 < /dev/null &
sleep 5; lg "pause window over: A41 chain relaunched (pid $(chain | head -1)), log results/a41/run_resume2.log"
