#!/bin/sh
# Решта сцен — по одній; timeout 900 на сцену. Коміт і пуш після кожної.
cd "$(dirname "$0")"
export ZHYVA=sonnet ZHYVA_BIN="$PWD/claude_обгортка.py"
commit_scene() {
  git add -A . && git commit -qm "Прогін пачки 23.12, третій: $1

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01FPQuiaMn9CNNWpqVJJ9UeX" && git push -q 2>&1 | tail -1
}
one() { # id команда...
  id=$1; shift
  [ -f "${id}__ПІСЛЯ/результат.json" ] && return
  timeout 900 "$@" > /tmp/вивід_$id.txt 2>&1; rc=$?
  echo "$(date -u +%H:%M:%S) $id rc=$rc викликів $(grep -c . "${id}__ПІСЛЯ/ціна.jsonl") · $(grep -E 'усі картки:' "${id}__ПІСЛЯ/лог.txt" | head -1) · $(grep -o 'read_catalog_file=[a-z_]*' "${id}__ПІСЛЯ/лог.txt" | head -1)"
  commit_scene "$id"
}
F="FOTO=1 і ZHYVA_EFFORT=low"
reg() { one "$1" sh сцена.sh "$1" "$2 $F"; }
one ж3_мороз_зміна_з_чату python3 сцена_стенд.py ж3_мороз_зміна_з_чату ж3_мороз_зміна_з_чату - KARTKY_VSI=1
reg ж1_робота_дощ_замша "повне +"
reg ж1_робота_блуза_фото "повне +фото,"
reg ж7_мороз_без_відкритого "повне +"
reg ж7_звичайний_день_кеди "повне +"
reg ж2_йога_зранку "повне +фото,"
reg ж2_похорон_срібло "повне +фото,"
reg ж4_купити_яку_з_двох "повне +фото,"
reg ж2_побачення_вечір_тріада "повне +"
one ж4_пошук_театр python3 сцена_пошук.py
one без_обхватів python3 сцена_стенд.py ж8_зима без_обхватів "Звичайний робочий день в офісі, надворі мороз мінус дванадцять" BEZ_OBHVATIV=1
one не_купувати python3 сцена_стенд.py ж8_зима не_купувати "Звичайний день: прогулянка містом і кав'ярня, надворі мінус п'ять. Не хочу купувати все нове." GARDEROB="$PWD/гардероб.json"
echo ГОТОВО
