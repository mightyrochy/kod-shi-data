#!/bin/sh
# Запуск сцен розмови на стенді (ZHYVA=sonnet): sh run_сцени.sh <сцена.js> <ід сцени>
cd "$(dirname "$0")/_скрипти" || exit 1
exec env KORIN=/tmp/стенд PYODIDE=/tmp/pyodide ZHYVA=sonnet CHROMIUM=/opt/pw-browsers/chromium NODE_PATH=/opt/node-tools/node_modules "СЦЕНА=$2" node "$1"
