#!/bin/sh
# Збірка боку для порівняння: sh збірка.sh <архів|гілка>. Дерево /tmp/дерево-<бік> уже з каталогом проб поверх
# (`../Перша-сцена-2312/`); спершу з каталогу прибираються речі поза набором (`прибрати.py`). Моделі не кличе.
set -e
T=$(cd "$(dirname "$0")" && pwd); W=/tmp/дерево-$1; OUT=/tmp/збірка-$1
PY=$(uv python find 3.12.1 2>/dev/null)
python3 "$T/прибрати.py" "$W"
rm -rf "$OUT"; mkdir -p "$OUT"
cd "$W/джерела"
LYUSTERKO_PYC_PYTHON=$PY LYUSTERKO_CATALOG=повний python3 build_артефакт.py . "$OUT/index.html" показ-повний > "$OUT.лог" 2>&1 || { tail -30 "$OUT.лог"; exit 1; }
grep -E '"count"|таблиця каталогу' "$OUT.лог" | cut -c1-200
