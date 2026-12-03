#!/bin/bash
# Повтор записаного проходу с3 (міст, Sonnet 5.5) на тій самій збірці: відповіді моделі — із запису, кожна тримається
# стільки секунд, скільки відповідав міст (REPLAY_DELAY=1). Модель і міст не кличуться.
# $1 — тека виходу; $2 — ODNOCHASNO (1 — як у проході `пройти.py`; порожньо — типово сторінки, 4);
# $3 — корінь зі зібраним index.html голови cf923a16; $4 — тека Pyodide 0.26.4.
set -u
T=$1; ODN=$2; STOR=$3; PYO=$4
ROOT=$(git rev-parse --show-toplevel); PP=$ROOT/аудит/проби/ядро-час-до-карток/ядро/1/с3
rm -rf "$T"; mkdir -p "$T/знімки" "$T/відповіді" "$T/обмін"; cp "$PP/план.json" "$T/план.json"
# обміни.jsonl проходу → записи обміну (`записаний_обмін.js`: версія 1, запит, відповідь, секунд)
python3 - "$PP/обміни.jsonl" "$T/обмін" <<'PY'
import json, sys
for l in open(sys.argv[1], encoding='utf-8'):
    o = json.loads(l)
    з = {'версія': 1, 'запит': o['запит'], 'секунд': o['секунд'], 'відповідь': {'status': o['статус'],
         'headers': {'content-type': 'application/json', 'x-model': 'claude-sonnet-5-5'}, 'body': o['відповідь']}}
    json.dump(з, open(f"{sys.argv[2]}/{o['номер']:05d}.json", 'w', encoding='utf-8'), ensure_ascii=False)
PY
cd "$ROOT"
env ${ODN:+ODNOCHASNO=$ODN} SHLIAKH=ядро REPLAY_EXCHANGE="$T/обмін" REPLAY_DELAY=1 N6_PLAN="$T/план.json" VIDPOVIDI="$T/відповіді" \
  ZHINKA=аудит/проби/жінки/ж1.json FOTO=1 SCENA=ж1_робота_дощ_замша CHAT_TEXT='на роботу пішки, увесь день дощ, взуття — замшеві чоботи' \
  OTSINKA=0 SHYRYNA=390 CHASY_ZNIMOK="$T/перша_картка.png" ZNIMKY="$T/знімки" ZVIT_OUT="$T/вердикти.txt" \
  CHROMIUM=${CHROMIUM:-/opt/pw-browsers/chromium} NODE_PATH=${NODE_PATH:-/opt/node-tools/node_modules} \
  timeout 2400 node аудит/проби/рв6_стенд.js http://127.0.0.1:8765 "$STOR" "$PYO" 3 > "$T/лог.txt" 2>&1
echo "rc=$? · $(cat "$T/числа.json" 2>/dev/null | tr -d '\n ')"
