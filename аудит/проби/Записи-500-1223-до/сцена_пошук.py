#!/usr/bin/env python3
"""Пошук (#5651, #7069): жінка ж4 за сценою реєстру `ж4_знайди_спідницю_паєтки`, свої слова й ходи `ж4_пошук_театр_ходи.json`."""
import json, subprocess, sys
from pathlib import Path
Т = Path(__file__).resolve().parent
К = Path("/home/user/kod-do")  # дерево SHA прогону
sys.path.insert(0, str(К / "аудит/проби"))
import драйвер_хмарного_прогону as д
назва = "ж4_пошук_театр"
ходи = Т / "ж4_пошук_театр_ходи.json"
справжній = subprocess.check_output


def вихід(cmd, *а, **к):
    cmd = ["ж4_знайди_спідницю_паєтки" if х == назва else х for х in cmd]
    зм = json.loads(справжній(cmd, *а, **к))
    зм.update(CHAT_TEXT=json.loads(ходи.read_text(encoding="utf-8"))[0]["вона"], ROZMOVA=str(ходи), SCENA=назва)
    print("змінні сцени:", json.dumps(зм, ensure_ascii=False))
    return json.dumps(зм, ensure_ascii=False)


д.subprocess.check_output = вихід
файл = Path(f"/tmp/сцена_{назва}.json")
файл.write_text(json.dumps([[назва, "повне +фото, FOTO=1 і ZHYVA_EFFORT=low", "ДО"]], ensure_ascii=False), encoding="utf-8")
sys.argv = ["драйвер", str(Т), str(файл), "0", "1", Path("/tmp/штамп.txt").read_text().strip()]
д.main()
