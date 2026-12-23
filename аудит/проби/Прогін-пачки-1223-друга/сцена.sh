#!/bin/sh
# Одна сцена прогону: sh сцена.sh <id> "<режим>" [прохід]; ROZMOVA_ПІСЛЯ — файл ходів після збирання (ж1_після_карток)
set -e
T=$(cd "$(dirname "$0")" && pwd); K=$(cd "$T/../../.." && pwd); P=${3:-ПІСЛЯ}
printf '[["%s","%s","%s"]]' "$1" "$2" "$P" > /tmp/сцена_$1_$P.json
export ZHYVA=sonnet ZHYVA_BIN="$T/claude_обгортка.py"
exec python3 "$K/аудит/проби/драйвер_хмарного_прогону.py" "$T" /tmp/сцена_$1_$P.json 0 1 "$(cat /tmp/штамп.txt)"
