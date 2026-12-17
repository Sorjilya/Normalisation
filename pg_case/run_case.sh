#!/usr/bin/env bash
# Полный цикл для одной пары (n, k): генерация -> загрузка 5 вариантов -> замеры.
# usage: pg_case/run_case.sh N K [LOAD_REPEATS] [ROUNDS]
set -euo pipefail
N=$1; K=$2; REP=${3:-1}; ROUNDS=${4:-10}
[ -d pg_case/data/n${N}_k${K} ] || python -m pg_case.gen --n "$N" --k "$K"
for v in t0 n0 n1 n2 n3; do
  python -m pg_case.bench load --n "$N" --k "$K" --variant "$v" --repeats "$REP" >/dev/null
done
python -m pg_case.bench measure --n "$N" --k "$K" --rounds "$ROUNDS"
