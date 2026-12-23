#!/bin/sh
# Сцени частини «до» по одній (#7095): sh сцени.sh <id…>. Коміт і пуш після кожної. Код і показ — дерево KOD.
cd "$(dirname "$0")"
export KOD=${KOD:-/home/user/kod-do} ZHYVA=sonnet ZHYVA_BIN="$PWD/claude_обгортка.py"
F="FOTO=1 і ZHYVA_EFFORT=low"
reg() { # id режим
  printf '[["%s","%s","ДО"]]' "$1" "$2 $F" > /tmp/сцена_$1.json
  python3 "$KOD/аудит/проби/драйвер_хмарного_прогону.py" "$PWD" /tmp/сцена_$1.json 0 1 "$(cat /tmp/штамп.txt)"
}
for id in "$@"; do
  [ -f "${id}__ДО/результат.json" ] && continue
  case $id in
    ж4_пошук_театр) timeout 900 python3 сцена_пошук.py ;;
    без_обхватів) timeout 900 python3 сцена_стенд.py ж8_зима без_обхватів "Звичайний робочий день в офісі, надворі мороз мінус дванадцять" BEZ_OBHVATIV=1 ;;
    ж4_купити_яку_з_двох|ж2_йога_зранку|ж2_похорон_срібло|ж1_робота_блуза_фото) reg $id "повне +фото," ;;
    *) reg $id "повне +" ;;
  esac > /tmp/вивід_$id.txt 2>&1
  rc=$?
  d=${id}__ДО
  [ -f $d/код.txt ] && sed -i 's/ ПІСЛЯ / ДО /' $d/код.txt
  # версійний ідентифікатор моделі в записах — «sonnet»
  grep -rlIE 'claude-(sonnet|haiku|opus)-[0-9]' $d done.txt 2>/dev/null | xargs -r sed -i -E 's/claude-(sonnet|haiku|opus)-[0-9][0-9-]*(\[1m\])?/\1/g'
  echo "$(date -u +%H:%M:%S) $id rc=$rc · $(grep -E 'усі картки:' $d/лог.txt | head -1) · $(grep -o 'read_catalog_file=[a-z_]*' $d/лог.txt | head -1)"
  git add -A . && git commit -qm "Записи-500 до: $id

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01FPQuibS2ubnewWymKX1G41" && git push -q 2>&1 | tail -1
done
echo ГОТОВО
