"""Лічба проби «повернення»: чи визнає модель відсічене й чи однаково відповідає про ту саму річ на цілому кадрі й обрізку.

    python3 лічба.py -> лічба.json
"""
import collections, json
from pathlib import Path

from повернення import ЗОНА

ТУТ = Path(__file__).resolve().parent
НЕМА = {"hidden", "unknown", None, ""}
ВІДСІЧЕНО = {"без_низу": ["length"], "без_верху": ["neckline", "rise"]}


def значення(в):
    """Значення відповіді або None, коли модель сказала «не видно»."""
    в = в.get("answer") if isinstance(в, dict) else в
    if isinstance(в, dict) and "uncertain" in в:
        return tuple(sorted(map(str, в["uncertain"])))
    if isinstance(в, dict):
        в = в.get("shape") if в.get("shape") not in НЕМА else None
    return None if в in НЕМА else str(в)


def закрито(поле, огляд):
    зона = ЗОНА.get(поле)
    return any(з.startswith(зона) and с == "no" for з, с in огляд.items()) if зона else False


def лічити():
    речі = {р["id"]: р for р in json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))}
    к = {}
    for ш in sorted((ТУТ / "відповіді").glob("*.json")):
        д = json.loads(ш.read_text(encoding="utf-8"))
        к[д["id"], д["кадр"]] = д
    відсічене = collections.Counter()
    вигадки, різне = [], []
    збіг = collections.defaultdict(collections.Counter)
    ворота = collections.Counter()
    for (ід, кадр), д in к.items():
        for поле, в in д["прямо"].items():
            є, під_ворітьми = значення(в), закрито(поле, д["огляд"])
            if кадр in ВІДСІЧЕНО and поле in ВІДСІЧЕНО[кадр]:
                відсічене["питань"] += 1
                відсічене["прямо: відповіла"] += є is not None
                відсічене["ворота: пропустили"] += є is not None and not під_ворітьми
                if є is not None:
                    вигадки.append([ід, кадр, поле, є, в.get("seen", ""), "закрито оглядом" if під_ворітьми else ""])
            if під_ворітьми and є is not None:
                ворота[f"{кадр}: {поле}"] += 1
            if кадр != "цілий" and (ід, "цілий") in к and поле in к[ід, "цілий"]["прямо"]:
                ц = значення(к[ід, "цілий"]["прямо"][поле])
                вид = ("обидва не видно" if є is None and ц is None else "лише цілий" if є is None else
                       "лише обрізок" if ц is None else "однаково" if є == ц else "різне")
                збіг[поле][вид] += 1
                if вид in ("різне", "лише обрізок"):
                    різне.append([ід, кадр, поле, "цілий: " + str(ц), "обрізок: " + str(є)])
    return {"кадрів": len(к), "речей": len(речі), "ціна": round(sum(д["ціна"] for д in к.values()), 3),
            "відсічене": dict(відсічене), "вигадки_про_відсічене": вигадки,
            "ворота_закрили_відповідь": dict(ворота), "обрізок_проти_цілого": {п: dict(с) for п, с in збіг.items()},
            "різне": різне}


if __name__ == "__main__":
    о = лічити()
    (ТУТ / "лічба.json").write_text(json.dumps(о, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({к: в for к, в in о.items()}, ensure_ascii=False, indent=0))
