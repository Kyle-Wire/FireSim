cd /mnt/c/Users/kylew/Desktop/FireSim/repo
PY=~/miniforge3/envs/windsim/bin/python
export OMP_NUM_THREADS=8
for f in marshall_2021 east_troublesome_2020 tubbs_2017 camp_2018 almeda_2020 eaton_2025 palisades_2025; do
  read CFG RUN < <($PY -c "import sys;sys.path.insert(0,'scripts');sys.path.insert(0,'.');import a52_score as S;print(S.cfg_path('$f'), S.m5_run('$f','../runs'))")
  echo "$(date -u +%T) $f cfg=$CFG run=$RUN"
  nice -n 10 $PY scripts/error_table.py $CFG ../data $RUN --out ../runs/m5_tables_tmp_$f.npz 2>&1 | tail -3 || continue
  nice -n 10 $PY scripts/add_ads_columns.py $CFG ../data ../runs ../runs/m5_tables_tmp_$f.npz --out results/error_tables/${f}_M5.npz 2>&1 | tail -3
  ls -la results/error_tables/${f}_M5.npz 2>&1
done
echo ALL_DONE
