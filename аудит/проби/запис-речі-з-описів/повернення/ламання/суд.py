"""Рука «прямо» на цілому кадрі проти правди оком (правда.py) -> суд.json і таблиця. python3 суд.py"""
import collections, json, re
from pathlib import Path

from правда import ПРАВДА

ТУТ = Path(__file__).resolve().parent
НЕМА = {"hidden", "unknown", None, ""}


def коди(поле, в):
    """Відповідь моделі -> множина кодів; порожня — «не видно»."""
    if isinstance(в, dict) and "answer" in в:
        в = в["answer"]
    if isinstance(в, dict) and "uncertain" in в:
        в = в["uncertain"]
    if поле in ("neckline", "depth") and isinstance(в, dict):
        в = в.get("shape" if поле == "neckline" else "depth")
    if поле == "print":
        в = в if isinstance(в, list) else [в]
        в = [м.get("motif") if isinstance(м, dict) else м for м in в]
    в = в if isinstance(в, list) else [в]
    вихід = set()
    for х in в:
        if isinstance(х, dict) and "uncertain" in х:
            х = "–".join(map(str, х["uncertain"]))
        if х in НЕМА:
            continue
        вихід |= {ч.strip() for ч in re.split("–|/", str(х)) if ч.strip()}
    return вихід


def вирок(поле, правда, є):
    чесні = set(правда.split("|"))
    if not є:
        return "правильно" if "?" in чесні else "втрата"
    if чесні == {"?"}:
        return "вигадка"
    if поле == "heel_height_by_eye":
        від, до = map(float, правда.split("–"))
        числа = [float(х) for х in є]
        return "правильно" if min(числа) <= до and max(числа) >= від else "хибне"
    return "правильно" if є & чесні else "хибне"


def відповідь(прямо, поле):
    в = прямо.get("neckline" if поле == "depth" else поле)
    return в, (в.get("seen", "") if isinstance(в, dict) else "")


if __name__ == "__main__":
    т = collections.defaultdict(collections.Counter)
    рядки = []
    for ід, поля in ПРАВДА.items():
        д = json.loads((ТУТ.parent / "відповіді" / f"{ід}_цілий.json").read_text(encoding="utf-8"))
        for поле, правда in поля.items():
            в, видно = відповідь(д["прямо"], поле)
            є = коди(поле, в)
            с = вирок(поле, правда, є)
            т[поле][с] += 1
            рядки.append([ід, поле, правда, sorted(є) or ["hidden"], с, видно])
    for п, к in т.items():
        print(f"{п:20}", *(f"{с} {к[с]:3}" for с in ("правильно", "хибне", "вигадка", "втрата")), "| питань", sum(к.values()))
    усі = sum(т.values(), collections.Counter())
    print(dict(усі), sum(усі.values()))
    for р in рядки:
        if р[4] != "правильно":
            print(*р, sep=" ; ")
    (ТУТ / "суд.json").write_text(json.dumps({"таблиця": т, "рядки": рядки}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
