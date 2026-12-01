#!/bin/bash
# PROTOCOL-FIRE A39, detached and resumable: blind house tables, the seven A39 tables, checks + MDL search, report.
# Launch: setsid nohup bash results/a39/run.sh > results/a39/run.log 2>&1 < /dev/null &
REPO=/mnt/c/Users/kylew/Desktop/FireSim/repo; DATA=/mnt/c/Users/kylew/Desktop/FireSim/data; RUNS=/mnt/c/Users/kylew/Desktop/FireSim/runs
GZ=/home/kylew/firesim_ws/gzfire; PY=/home/kylew/miniforge3/envs/windsim/bin/python
LD=/home/kylew/sparc-live-logs; mkdir -p $LD; FL=$LD/Fire--a39.log
export OMP_NUM_THREADS=8 NUMBA_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
card() { (cd /mnt/c/Users/kylew/Documents/GitHub/climate-home-inspection && cmd.exe /c python tools/live/live.py card "$@" > /dev/null 2>&1); }
gate() { while [ -e /mnt/c/Users/kylew/sparc-live/no-wsl ] || [ -e ~/sparc-live/no-wsl ] || [ $(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo) -lt 8 ]; do sleep 120; done; }
fail() { echo "$(date -u +%FT%TZ) FAILED at $1" | tee -a $FL; card fire-a39 --state failed; exit 1; }
gate
echo "[0/4] $(date -u +%T) FireSim A39 house spacing search in WSL" > $FL
card fire-a39 --owner Fire --name "A39 house spacing search (WSL)" --log $FL --where wsl --state running
cd $REPO; mkdir -p $RUNS/a39_tables
for fz in almeda_2020 eaton_2025 palisades_2025; do
  o=$RUNS/a39_tables/${fz}_all.npz; [ -e $o ] && { echo "$fz all-buildings table kept" | tee -a $FL; continue; }
  gate; echo "[1/4] $(date -u +%T) house table (all buildings) $fz" | tee -a $FL
  $PY scripts/house_table_all.py fires/blind/$fz.json $DATA $RUNS/${fz}_M5_72h_ens --out $o.part.npz 2>&1 | grep -v Warning | tee -a $FL
  [ ${PIPESTATUS[0]} -eq 0 ] && mv $o.part.npz $o || fail "house_table_all $fz"
done
gate; echo "[2/4] $(date -u +%T) A39 tables" | tee -a $FL
$PY scripts/a39_tables.py $DATA $RUNS $RUNS/a39_tables 2>&1 | grep -v Warning | tee -a $FL; [ ${PIPESTATUS[0]} -eq 0 ] || fail a39_tables
gate; echo "[3/4] $(date -u +%T) checks and search" | tee -a $FL
T=$RUNS/a39_tables
cd $GZ && $PY physics/fire_a39.py marshall_2021=$T/marshall_2021.npz tubbs_2017=$T/tubbs_2017.npz east_troublesome_2020=$T/east_troublesome_2020.npz \
  camp_2018=$T/camp_2018.npz almeda_2020=$T/almeda_2020.npz eaton_2025=$T/eaton_2025.npz palisades_2025=$T/palisades_2025.npz \
  --out $REPO/results/a39/search.json --thin=5 2>&1 | grep -v Warning | tee -a $FL; [ ${PIPESTATUS[0]} -eq 0 ] || fail search
echo "[4/4] $(date -u +%T) report" | tee -a $FL
cd $REPO && $PY scripts/a39_report.py results/a39 2>&1 | tee -a $FL; [ ${PIPESTATUS[0]} -eq 0 ] || fail report
echo "$(date -u +%FT%TZ) ALL_DONE rc=0" | tee -a $FL; card fire-a39 --state finished
