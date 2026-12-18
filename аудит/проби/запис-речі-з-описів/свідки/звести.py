"""Зведення двох читань речі для проби #6473 «свідки»: клітинка за клітинкою.

Два читачі з фото одне одного не бачили. Клітинка, де вони згодні, — записана; сусідні щаблі шкали — діапазон; решта
— спір, який розв'язує третейський суддя з фото (`суддя_спору.py`) або який лишається в записі як «між двома».

    python3 звести.py <тека читання а> <тека читання б>      # лічба
"""
import json, sys
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
НАДІЙНО = ТУТ.parent / "надійно"
sys.path.insert(0, str(НАДІЙНО))
from таблиця import поля, рід  # noqa: E402
sys.path.insert(0, str(ТУТ.parents[3] / "джерела"))
from ядро import запис  # noqa: E402

НЕ_ВИДНО, НЕ_СТОСУЄТЬСЯ, НЕМА = "не видно", "не стосується", "нема"
_ВИСОТА = "heel_height_by_eye"
_ШКАЛИ_ПРОБИ = {"heel_thickness": ["none", "thin", "medium", "thick"]}


def шкала(поле):
    """Щаблі впорядкованого поля або None: порядок — як у таблиці."""
    if поле in _ШКАЛИ_ПРОБИ:
        return _ШКАЛИ_ПРОБИ[поле]
    значення = запис.ПОЛЯ.get(поле, {}).get("значення", {})
    return list(значення["коди"]) if значення.get("шкала") or значення.get("від_до") else None


def _числа(в):
    if isinstance(в, (int, float)):
        return [float(в)]
    if isinstance(в, str):
        try:
            return [float(ч) for ч in в.replace("–", "-").split("-") if ч.strip()]
        except ValueError:
            return None
    return None


def відповідь(поле, в):
    """Відповідь читача → (стан, множина значень): стан — «не видно», «не стосується» або None."""
    if isinstance(в, dict):
        if "unknown" in в:
            return НЕ_ВИДНО, frozenset()
        кандидати = в.get("uncertain") or в.get("не_певний")
        if isinstance(кандидати, list):
            разом = frozenset()
            for к in кандидати:
                разом |= відповідь(поле, к)[1]
            return None, _заповнити(поле, разом)
        if "value" in в:
            return відповідь(поле, в["value"])
        return None, frozenset([json.dumps(в, ensure_ascii=False, sort_keys=True)])
    if в is None or в in ("unknown", "невідомо"):
        return НЕ_ВИДНО, frozenset()
    if в in ("n/a", "na"):
        return НЕ_СТОСУЄТЬСЯ, frozenset()
    if поле == _ВИСОТА:
        ч = _числа(в)
        return (None, frozenset(ч)) if ч else (None, frozenset([str(в)]))
    if isinstance(в, list):
        return None, frozenset(str(х) for х in в) or frozenset([НЕМА])
    щаблі = шкала(поле)
    if isinstance(в, str) and щаблі and "–" in в:
        return None, _заповнити(поле, frozenset(ч.strip() for ч in в.split("–")))
    return None, frozenset([НЕМА if в == "none" else str(в)])


def _заповнити(поле, значення):
    """Діапазон шкали — усі щаблі між крайніми."""
    щаблі = шкала(поле)
    if not щаблі or not значення or not all(з in щаблі for з in значення):
        return значення
    місця = sorted(щаблі.index(з) for з in значення)
    return frozenset(щаблі[місця[0]:місця[-1] + 1])


def звести(поле, а, б):
    """(рід згоди, записане): «згода», «вужче» (одна відповідь — частина другої), «сусідні» (діапазон шкали),
    «нема» (обидва кажуть, що такого в речі нема: «нема» й «не стосується»), «спір»."""
    (са, за), (сб, зб) = відповідь(поле, а), відповідь(поле, б)
    нема_а, нема_б = са == НЕ_СТОСУЄТЬСЯ or за == {НЕМА}, сб == НЕ_СТОСУЄТЬСЯ or зб == {НЕМА}
    if са == сб and за == зб:
        return "згода", (са, за)
    if нема_а and нема_б:
        return "нема", (НЕ_СТОСУЄТЬСЯ, frozenset())
    if са or сб:
        return "спір", None
    if поле == _ВИСОТА:
        if all(isinstance(з, float) for з in за | зб) and max(min(за), min(зб)) - min(max(за), max(зб)) <= 1:
            return "сусідні", (None, frozenset([min(за | зб), max(за | зб)]))
        return "спір", None
    щаблі = шкала(поле)
    if щаблі and all(з in щаблі for з in за | зб):
        ма, мб = [щаблі.index(з) for з in за], [щаблі.index(з) for з in зб]
        if max(min(ма), min(мб)) - min(max(ма), max(мб)) <= 1:
            return "сусідні", (None, _заповнити(поле, за | зб))
        return "спір", None
    if за & зб:
        return "вужче", (None, за & зб)
    return "спір", None


def рядок(поле, стан_і_значення):
    стан, значення = стан_і_значення
    if стан:
        return стан
    щаблі = шкала(поле)
    if поле == _ВИСОТА:
        ч = sorted(значення)
        return f"{ч[0]:g}" if len(ч) == 1 else f"{ч[0]:g}–{ч[-1]:g}"
    if щаблі and all(з in щаблі for з in значення):
        впор = sorted(значення, key=щаблі.index)
        return впор[0] if len(впор) == 1 else f"{впор[0]}–{впор[-1]}"
    return "~".join(sorted(значення))


def читання(тека):
    речі = json.loads((НАДІЙНО / "речі.json").read_text(encoding="utf-8"))
    усе = {}
    for річ in речі:
        ід = річ["id"].split("@")[0]
        усе[ід] = (річ, json.loads((Path(тека) / f"{ід}_код.json").read_text(encoding="utf-8")))
    return усе


def клітинки(а, б):
    """[(ід, поле, відповідь а, відповідь б, рід згоди, записане)] для полів-кодів і чисел."""
    вихід = []
    for ід, (річ, ка) in а.items():
        кб = б[ід][1]
        for поле in поля(річ["місце"]):
            if рід(поле) not in ("код", "число"):
                continue
            ва, вб = ка["код"].get(поле), кб["код"].get(поле)
            згода, записане = звести(поле, ва, вб)
            вихід.append((ід, поле, ва, вб, згода, записане))
    return вихід


if __name__ == "__main__":
    усі = клітинки(читання(sys.argv[1]), читання(sys.argv[2]))
    лік = Counter(к[4] for к in усі)
    print(len(усі), dict(лік))
    print("спір за полем:", Counter(к[1] for к in усі if к[4] == "спір").most_common())
    print("речей зі спором:", len({к[0] for к in усі if к[4] == "спір"}))
