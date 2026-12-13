"""Пари (шлях, слово): слово моделі поза кодом у полі чи частині з кодами словника."""
import gzip, json, sys, collections
from ядро import запис
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ
СТАНИ = {НЕВІДОМО, "unknown", "none", "", НЕ_ПЕВНИЙ, "не_стосується", "uncertain"}

def код_чи_ні(сп, в):
    try:
        return запис._значення(сп, в, False) is not None
    except Exception:
        return False

def обійти(сп, в, шлях, вих):
    if isinstance(в, dict) and set(в) == {"value", "exact"}:
        return
    if isinstance(в, dict) and НЕ_ПЕВНИЙ in в:
        for x in в[НЕ_ПЕВНИЙ] if isinstance(в[НЕ_ПЕВНИЙ], list) else ():
            обійти(сп, x, шлях, вих)
        return
    if isinstance(в, list):
        for x in в: обійти(сп, x, шлях, вих)
        return
    if "частини" in сп and isinstance(в, dict):
        for ч, x in в.items():
            if ч in сп["частини"]: обійти(сп["частини"][ч], x, f"{шлях}.{ч}", вих)
        return
    if isinstance(в, str) and в.strip() and в not in СТАНИ and ("коди" in сп) and "реєстр" not in сп and "текст" not in сп:
        if not код_чи_ні(сп, в):
            вих[(шлях, в)] += 1

вих = collections.Counter()
for рядок in gzip.open(sys.argv[1], "rt", encoding="utf-8"):
    ід, д = json.loads(рядок)
    for поле, в in (д.get("код") or {}).items():
        о = запис.ПОЛЯ.get(поле)
        if not о or поле in запис.ВИВЕДЕНІ or поле in ("colour", "parts"): continue
        обійти(о["значення"], в, поле, вих)
шляхи = collections.Counter(ш for ш, _ in вих)
print(len(вих), sum(вих.values()), шляхи.most_common(40), file=sys.stderr)
json.dump([[ш, с, n] for (ш, с), n in sorted(вих.items())], open(sys.argv[2], "w"), ensure_ascii=False, indent=0)
