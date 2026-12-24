#!/bin/sh
# Вісім прогонів по одному; коміт і пуш після кожного. Першою ж8_зима: не дійшла до карток — решти нема.
cd "$(dirname "$0")" || exit 1
one() { # id сід режим
  dir="$1__сід$2"
  [ -f "$dir/результат.json" ] && return 0
  timeout 900 python3 сцена_сід.py "$1" "$2" "$3 FOTO=1 і ZHYVA_EFFORT=low" > "/tmp/вивід_$1_$2.txt" 2>&1; rc=$?
  # які моделі відповіли — поза репозиторієм, до чищення ідентифікаторів
  echo "$1 $2 $(grep -o '"modelUsage": *{"[^"]*"' "$dir/ціна.jsonl" | sed 's/.*{//' | sort | uniq -c | tr '\n' ' ')" >> /tmp/моделі.txt
  python3 -I чистити.py "$dir"
  echo "$(date -u +%H:%M:%S) $1 $2 rc=$rc · $(grep -E 'усі картки:' "$dir/лог.txt" | head -1) · $(grep -o 'read_catalog_file=[a-z_]*' "$dir/лог.txt" | head -1)"
  git add -A . && git commit -qm "Прогін пачки 24.12, п'ятий Б: $1, сід $2

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01FPQuiapn7JmjcfhqWYrMcN" && git push -q 2>&1 | tail -1
  grep -q 'усі картки:' "$dir/лог.txt"
}
all() { # сід
  one ж8_зима "$1" "повне +" || return 1
  one ж1_робота_дощ_замша "$1" "повне +"
  one ж7_звичайний_день_кеди "$1" "повне +"
  one ж2_похорон_срібло "$1" "повне +фото,"
}
if [ "$1" = перша ]; then one ж8_зима 253752 "повне +"; exit $?; fi
all 253752 || exit 1
all 543376
echo ГОТОВО
