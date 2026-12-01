#!/bin/bash
# Pause the running A41 chain at a seed boundary for WSL disk compaction (1 Dec 2026), without editing run.sh while it
# runs (bash reads a running script by offset; an edit would corrupt its last lines). run.sh's gate already waits on the
# shared hold file before every seed, so: at the given UTC time, write our pause file; watch the running seed; the
# moment its result.json is saved (run_fire.py writes it last), write the shared hold so the gate stops the next seed;
# then wait until no run_fire.py of ours is left and log the time. The hold is removed by the compaction work, not here;
# the chain resumes on its own within 5 minutes of that. Our pause file is removed once the hold is written.
# Launch: setsid nohup bash results/a41/pause_at_boundary.sh 21:40 > results/a41/pause.log 2>&1 < /dev/null &
AT=${1:-21:40}; RUNS=/mnt/c/Users/kylew/Desktop/FireSim/runs; FL=/home/kylew/sparc-live-logs/Fire--a41.log
HOLD=/mnt/c/Users/kylew/sparc-live/no-wsl; PAUSE=/home/kylew/firesim_ws/a41_pause
now=$(date -u +%s); t=$(date -u -d "today $AT" +%s); [ $t -gt $now ] && sleep $((t - now))
echo "pause requested $(date -u +%FT%TZ)" > $PAUSE; echo "$(date -u +%T) pause requested" | tee -a $FL
while true; do
  last=$(grep -E "^[0-9:]+ [a-z_0-9]+ seed [0-7] \(try" $FL | tail -1)
  fz=$(echo "$last" | awk '{print $2}'); k=$(echo "$last" | awk '{print $4}')
  O=$RUNS/${fz}_M5N1_s$k
  if [ -e $O/result.json ] || ! pgrep -u kylew -f "scripts/run_fire.py" > /dev/null; then
    echo hold > $HOLD; echo "$(date -u +%T) hold written after $fz seed $k saved" | tee -a $FL; break
  fi
  sleep 1
done
rm -f $PAUSE
while pgrep -u kylew -f "scripts/run_fire.py" > /dev/null; do sleep 1; done
echo "$(date -u +%FT%TZ) WSL free of A41 work (hold in place, chain waiting at its gate)" | tee -a $FL
while [ -e $HOLD ]; do sleep 30; done
echo "$(date -u +%FT%TZ) hold removed by its owner; chain resumes at its next gate check (within 5 min)" | tee -a $FL
