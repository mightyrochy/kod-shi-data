"""Обидві сцени повного профілю (жінка й чоловік, #7811) на живій моделі за підпискою:

    python3 аудит/проби/повний_профіль.py <тека з index.html> <тека Pyodide> <тека виходу>

Жінка й чоловік, у яких заповнено все (`жінки/повний_*.json`), — сцени `повний_профіль_ж` і `повний_профіль_ч`. Сторінка —
зібрана з того самого дерева. Вхід сцен — з `живі_сцени.txt`, стенд — `рв6_стенд.js` з `ZHYVA=sonnet`. Код 1 — у якоїсь зі сцен нема картки руки 1
(вона ж картка продукту). Інші звірки стенда — у `лог.txt` сцени; тут лише їхній код."""
import os
from pathlib import Path
import re
import subprocess
import sys

from записати_сцену import КОРІНЬ, сцена_реєстру

СЦЕНИ = ("повний_профіль_ж", "повний_профіль_ч")
КАРТКА = re.compile(r'^\s*рука 1 \{"рука":1,"речей":[1-9].*?"збій":false', re.M)

if len(sys.argv) != 4:
    sys.exit(__doc__)
сторінка, піодайд, вихід = (Path(а).resolve() for а in sys.argv[1:])
стани = {}
for ід in СЦЕНИ:
    сцена = сцена_реєстру(ід)
    тека = вихід / ід
    тека.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, **сцена["змінні"], ZHYVA="sonnet", VIDPOVIDI=str(тека / "VIDPOVIDI"), ZNIMKY=str(тека / "знімки"))
    env.setdefault("ZHYVA_EFFORT", "low")
    del env["MODEL"], env["MODEL_MOVA"]
    with open(тека / "лог.txt", "w", encoding="utf-8") as лог:
        код = subprocess.run(["node", "аудит/проби/рв6_стенд.js", "http://127.0.0.1:8765", str(сторінка), str(піодайд),
                              str(сцена["сід"])], cwd=КОРІНЬ, env=env, stdout=лог, stderr=subprocess.STDOUT, timeout=3600).returncode
    стани[ід] = bool(КАРТКА.search((тека / "лог.txt").read_text(encoding="utf-8")))
    print(f"{ід}: картка продукту {'є' if стани[ід] else 'НЕМА'} · стенд rc={код} · {тека / 'лог.txt'}", flush=True)
sys.exit(0 if all(стани.values()) else 1)
