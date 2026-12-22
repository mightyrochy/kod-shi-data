"""Скидає в JSON справжню Картку ядра для вже прийнятої Амори (без моделі). Запуск із теки джерела: python3 скинути_картку.py <вихід.json>"""
import dataclasses, json, sys
from ядро.поняття import Ситуація, НазванаРіч
from ядро.тести.тест_названа_річ import НазванаРічДоКартки as Т, _КАТАЛОЖНА_СУКНЯ
t = Т(); t.setUp()
день = Ситуація(1, {"названі_речі": (НазванаРіч("Амора", назва="Амора", її_річ=False),)})
добір, тіло, _ = t._добір(день)
_, к = t._картка(день, добір, _КАТАЛОЖНА_СУКНЯ)
json.dump({"needed": [п for п in тіло.get("needed", []) if "name" in п], "невідоме": list(к.невідоме), "речі": list(к.речі)},
          open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print(json.dumps({"needed": [п for п in тіло.get("needed", []) if "name" in п], "невідоме": list(к.невідоме)}, ensure_ascii=False))
