#!/usr/bin/env python3
"""Тепло (#6704): сцена з реєстру `ж7_смуга_плюс_10` зі своїм текстом; реєстр не міняється.
Вжиток: сцена_тепло.py <тека> <назва теки сцени> "<її слова>" """
import json, subprocess, sys
from pathlib import Path
К = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(К / "аудит/проби"))
import драйвер_хмарного_прогону as д
тека, назва, слова = sys.argv[1], sys.argv[2], sys.argv[3]
справжній = subprocess.check_output


def вихід(cmd, *а, **к):
    cmd = ["ж7_смуга_плюс_10" if х == назва else х for х in cmd]
    зм = json.loads(справжній(cmd, *а, **к))
    зм.update(CHAT_TEXT=слова, SCENA=назва)
    print("змінні сцени:", json.dumps(зм, ensure_ascii=False))
    return json.dumps(зм, ensure_ascii=False)


д.subprocess.check_output = вихід
файл = Path(f"/tmp/сцена_{назва}.json")
файл.write_text(json.dumps([[назва, "повне +фото, FOTO=1 і ZHYVA_EFFORT=low", "ПІСЛЯ"]], ensure_ascii=False), encoding="utf-8")
sys.argv = ["драйвер", тека, str(файл), "0", "1", Path("/tmp/штамп.txt").read_text().strip()]
д.main()
