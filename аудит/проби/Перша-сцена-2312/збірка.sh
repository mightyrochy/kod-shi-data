#!/bin/sh
# Бік «гілка» наново: sh збірка.sh <SHA>. Дерево /tmp/дерево-гілка (вже є git worktree) стає на SHA, поверх —
# каталог проб із того самого SHA, збірка `показ-повний` у /tmp/збірка-гілка. Моделі не кличе. Файлів дерева не комітити.
set -e
W=/tmp/дерево-гілка; OUT=/tmp/збірка-гілка
PY=$(uv python find 3.12.1 2>/dev/null)
cd "$W"
git checkout -q -- .; git clean -qfd; git checkout -q --detach "$1"
cp -r джерела/ядро/тести/фікстури/каталог_проб/. .
rm -rf "$OUT"; mkdir -p "$OUT"
cd джерела
LYUSTERKO_PYC_PYTHON=$PY LYUSTERKO_CATALOG=повний python3 build_артефакт.py . "$OUT/index.html" показ-повний > "$OUT.лог" 2>&1 || { tail -30 "$OUT.лог"; exit 1; }
grep -E '"count"|таблиця каталогу' "$OUT.лог" | cut -c1-200
git -C "$W" rev-parse HEAD
