#!/bin/sh
# Одна сцена: sh сцена.sh <id> "<режим>". Код, записи й реєстр — з робочого дерева 3d71eaa60 (KOD), записи прогону — сюди.
set -e
T=$(cd "$(dirname "$0")" && pwd); K=${KOD:-/tmp/wt}
printf '[["%s","%s","ПІСЛЯ"]]' "$1" "$2" > /tmp/сцена_$1.json
export ZHYVA=sonnet ZHYVA_BIN="$T/claude_обгортка.py"
exec python3 "$K/аудит/проби/драйвер_хмарного_прогону.py" "$T" /tmp/сцена_$1.json 0 1 "$(cat /tmp/штамп.txt)"
