#!/bin/sh
# Решта сцен — по одній; timeout 590, не вклалась — спроба лишається, друга з 900. Коміт і пуш після кожної.
cd "$(dirname "$0")"
export ZHYVA=sonnet ZHYVA_BIN="$PWD/claude_обгортка.py"
commit_scene() {
  git add -A . && git commit -qm "Прогін пачки 23.12, другий: $1

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01FPQuibSXvrfmFrhKV84J4C" && git push -q 2>&1 | tail -1
}
one() { # timeout id команда...
  t=$1; id=$2; shift 2
  timeout "$t" "$@"; rc=$?
  if [ $rc -eq 124 ]; then
    mv "${id}__ПІСЛЯ" "${id}__спроба1_обірвано_timeout$t"
    timeout 900 "$@"; rc=$?
  fi
  echo "$(date -u +%H:%M:%S) $id rc=$rc викликів $(grep -c . "${id}__ПІСЛЯ/ціна.jsonl") · $(grep -E 'усі картки:' "${id}__ПІСЛЯ/лог.txt" | head -1) · $(grep -o 'read_catalog_file=[a-z_]*' "${id}__ПІСЛЯ/лог.txt" | head -1)"
  commit_scene "$id"
}
F="FOTO=1 і ZHYVA_EFFORT=low"
reg() { one 590 "$1" sh сцена.sh "$1" "$2 $F"; }
reg ж3_мороз_зміна_з_чату "повне +"
reg ж1_робота_дощ_замша "повне +"
reg ж1_робота_блуза_фото "повне +фото,"
reg ж7_мороз_без_відкритого "повне +"
reg ж7_звичайний_день_кеди "повне +"
reg ж2_йога_зранку "повне +фото,"
reg ж2_похорон_срібло "повне +фото,"
reg ж4_сукня_чи_личить "розмова +"
reg ж4_купити_яку_з_двох "повне +фото,"
reg ж4_знайди_спідницю_паєтки "розмова +"
reg ж2_побачення_вечір_тріада "повне +"
one 590 ж7_тепло_плюс_20 python3 сцена_тепло.py "$PWD" ж7_тепло_плюс_20 "Збери образ на прогулянку містом, надворі +20 °C"
one 590 ж7_тепло_плюс_30 python3 сцена_тепло.py "$PWD" ж7_тепло_плюс_30 "Збери образ на звичайний день у місті, надворі +30 °C, спека"
one 590 ж4_пошук_театр python3 сцена_пошук.py
echo ГОТОВО
