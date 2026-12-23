#!/bin/sh
# Жива сцена одного боку: sh сцена.sh <архів|гілка>
# Дерево боку /tmp/дерево-<бік> (git worktree + каталог проб поверх; «гілка» — `sh збірка.sh <SHA>`, каталог із
# `джерела/ядро/тести/фікстури/каталог_проб/` того самого SHA), збірка `показ-повний` у /tmp/збірка-<бік>,
# Pyodide у /tmp/pyodide (`стенд_pyodide_кеш.sh`). Драйвер і стенд — з дерева боку (у них обох той самий код).
set -e
T=$(cd "$(dirname "$0")" && pwd); S=$1; W=/tmp/дерево-$S
rm -rf /tmp/стенд; cp -r /tmp/збірка-$S /tmp/стенд
printf '[["ж1_робота_дощ_замша","повне + FOTO=1 і ZHYVA_EFFORT=low","%s"]]' "$S" > /tmp/сцена_$S.json
export ZHYVA=sonnet ZHYVA_BIN="$T/claude_обгортка.py"
cd "$W"
exec python3 аудит/проби/драйвер_хмарного_прогону.py "$T/$S" /tmp/сцена_$S.json 0 1 "$(git rev-parse HEAD)"
