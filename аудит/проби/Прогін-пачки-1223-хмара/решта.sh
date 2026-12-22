#!/bin/sh
# Решта сцен — по одній; timeout 590, не вклалась — спроба лишається, друга з 900. Коміт і пуш після кожної.
cd "$(dirname "$0")"
commit_scene() {
  git add -A . && git commit -qm "Прогін пачки 23.12: $1

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01FPQuiZyGpAKYJRERJgsanT" && git push -q 2>&1 | tail -1
}
run_scene() { # id режим [прохід]
  P=${3:-ПІСЛЯ}
  timeout 590 sh сцена.sh "$1" "$2" "$P"; rc=$?
  if [ $rc -eq 124 ]; then
    mv "${1}__$P" "${1}__спроба1_обірвано_timeout590"
    timeout 900 sh сцена.sh "$1" "$2" "$P"; rc=$?
  fi
  echo "$(date -u +%H:%M:%S) $1 $P rc=$rc $(grep -c . "${1}__$P/ціна.jsonl") викликів $(grep -E 'усі картки:' "${1}__$P/лог.txt" | head -1)"
  commit_scene "$1"
}
commit_scene ж3_мороз_зміна_з_чату
run_scene ж1_робота_дощ_замша "повне"
run_scene ж1_робота_блуза_фото "повне +фото"
run_scene ж7_мороз_без_відкритого "повне"
run_scene ж7_звичайний_день_кеди "повне"
run_scene ж2_йога_зранку "повне +фото"
run_scene ж2_похорон_срібло "повне +фото"
run_scene ж4_сукня_чи_личить "розмова"
run_scene ж4_купити_яку_з_двох "повне +фото"
run_scene ж4_знайди_спідницю_паєтки "розмова"
ROZMOVA="$PWD/ж1_після_карток_ходи.json" run_scene ж1_робота_після_карток "повне" ПІСЛЯ_ходи
run_scene ж2_побачення_вечір_тріада "повне"
echo ГОТОВО
