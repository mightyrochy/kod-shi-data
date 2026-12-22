"""Одна і та сама вже виділена ознака у різних полях моделі."""
from ядро import запис
from ядро.поняття import НЕВІДОМО


def деталі(р):
    код = р["код"]
    оздоба = код.get("trim")
    if р["місце"] not in ("верх", "низ", "верхній_шар", "сукня") or not isinstance(оздоба, list):
        return
    було = код.get("details")
    if not isinstance(було, list) and було not in (None, НЕВІДОМО, "none"):
        return
    всі = list(було) if isinstance(було, list) else []
    for н, пункт in enumerate(оздоба):
        if not isinstance(пункт, dict) or пункт.get("what") not in ("ruffle", "ruffles"):
            continue
        деталь = {"what": "ruffles", "where": пункт.get("where", НЕВІДОМО)}
        результат, збій = запис.поле_запису("details", [деталь], р["місце"])
        if збій or not результат or результат[0] in всі:
            continue
        всі.extend(результат)
        код["details"] = всі
        р.setdefault("свідчення", {}).setdefault("details", {"було": було, "з_trim": []})["з_trim"].append(н)
