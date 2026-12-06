"""Записана пара ж8 (перша + повтор) → речення картки ядра, як їх дає читач (stdout JSON для знімка)."""
import json, sys
from types import SimpleNamespace
sys.path.insert(0, '.')
from межа_текстів import Межа
from ядро import розбір
пара = json.load(open('ядро/тести/фікстури/день_і_знахідки_картки.json', encoding='utf-8'))
межа = Межа(лише_невідоме={"held"}, з_порадами=True, без_адрес_пулу=True, опора_номерами=True)
межа.факти = {н: dict(ф) for н, ф in пара["facts"].items()}
межа.день = ["f6", "f10", "f11"]
склад = SimpleNamespace(образ="о", речі=[{"н": н} for н, ф in пара["facts"].items() if ф["state"] == "item"])
опис = розбір.текст_картки({"текст": пара["повтор"]}, межа, склад, 2, попередня={"текст": пара["перша"]})
р = опис.речення
print(json.dumps({"text": [{"about": x["about"], "says": x["says"]} for x in р["text"]],
                  "advice": [{"about": x["about"], "says": x["says"]} for x in р["advice"]],
                  "fallback": р["fallback"], "розбіжності": [з["чому"] for з in опис.розбіжності]}, ensure_ascii=False))
