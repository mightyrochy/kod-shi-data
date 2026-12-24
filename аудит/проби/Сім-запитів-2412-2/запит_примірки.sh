# prm.sh <тека збору> — повтор записаного збору до запиту примірки руки 1; жодного виклику моделі
r=$1; id=${r%%__*}; s=${r##*__с}; S=/tmp/sim/прогони2/$r; O=/tmp/sim/prm/$r; rm -rf "$O"; mkdir -p "$O/знімки"
cd /tmp/дерево-сім
eval "$(python3 - "$id" <<'P'
import json,sys,shlex
z=next(x for x in json.load(open('/tmp/sim/in/zapyty.json'))['запити'] if x['id']==sys.argv[1])
print('export CHAT_TEXT='+shlex.quote(z['CHAT_TEXT'])); print('export ROZMOVA_HODY='+shlex.quote(json.dumps([z['якщо_спитає']],ensure_ascii=False)))
P
)"
export OTSINKA=0 FOTO=1 ZHINKA=/tmp/sim/in/marta.json PORTRET=/tmp/sim/in/portret.jpg FOTO_ZRIST_PROFIL=/tmp/sim/in/osnova.jpg FOTO_ZRIST=/tmp/sim/in/osnova.jpg PRYMIRKA=1 PRM_DUMP=$O REPLAY_EXCHANGE=$S/VIDPOVIDI/обмін ZNIMKY=$O/знімки ZVIT_OUT=$O/вердикти.txt CHROMIUM=/opt/pw-browsers/chromium NODE_PATH=/opt/node-tools/node_modules
timeout 540 node аудит/проби/рв6_стенд_прм.js http://127.0.0.1:8765 /tmp/збірка-сім /tmp/pyodide $s > $O/лог.txt 2>&1; echo rc $?; ls $O; grep -n "ВІДТВОРЕННЯ\|примір\|ПРИМІР" $O/лог.txt | tail -12 | cut -c1-300
