"""#7715. З кореня повної копії запустити python аудит/проби/Поради-примірки-7715/звірити.py [--adapt].
Без моделі. --adapt переводить давні відмінки {f1:з} у {f1:accusative}. У stdout — JSONL для читання,
у stderr — підсумки. Для «до» беремо шлях збереженої картки й ту саму форму входу, що в пробі #7698.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path("джерела").resolve()))
import межа_текстів as м
import приміряння as п
from ядро.назва_речі import ВИДИ, ВІДМІНКИ, МІСЦЯ
from ядро.стать import ЖІНКА, ЧОЛОВІК


_ЛІТЕРА = {с: в for в, с in м._ВІДМІНКИ_МОДЕЛІ.items()}
_ФОРМИ = sorted([*ВИДИ.values(), *МІСЦЯ.values()], key=lambda ф: -len(ф[1]))


def вид(факт):
    # У записаному запиті лишилися форми назви, без коду виду з каталогу.
    назва = факт["forms"].get("н") or факт.get("label") or ""
    for форми in _ФОРМИ:
        if f" {форми[1]} " in f" {назва.lower()} ":
            return dict(zip(ВІДМІНКИ, форми[1:]))
    # Давні назви, яких у теперішній таблиці вже нема.
    старі = r"(?<!\w)(сереж\w+-гвоздик\w*|пуловер\w*|бактус\w*|пас(?:ок|к\w+)|каф\w*|кільц\w+|кілець)(?!\w)"
    return {в: з[1] for в, форма in факт["forms"].items() if (з := re.search(старі, форма))}


def поля(текст, ключ, початок):
    for збіг in re.finditer(r'"' + ключ + r'"\s*:\s*(?=' + re.escape(початок) + ')', текст):
        try:
            yield json.JSONDecoder().raw_decode(текст, збіг.end())[0]
        except ValueError:
            continue  # Шаблони, уривки відповідей і обірвані запити не є записами порад.


def записи(шлях):
    дані = шлях.read_bytes()
    if b'advice' not in дані or b'says' not in дані:
        return
    текст = дані.decode("utf-8")
    запит = текст
    if шлях.parent.name == "обмін":
        обмін = json.loads(текст)
        тіло = обмін.get("відповідь", {}).get("body", "")
        if "advice" not in тіло:
            return
        try:
            блоки = json.loads(тіло).get("content", [])
        except (ValueError, AttributeError):
            return
        текст = "\n".join(б.get("text", "") for б in блоки if isinstance(б, dict))
        запит = "\n".join(б.get("text", "") if isinstance(б, dict) else б
                           for ч in обмін["запит"]["messages"]
                           for б in (ч["content"] if isinstance(ч["content"], list) else [ч["content"]]))
    elif шлях.parent.name == "VIDPOVIDI":
        текст = текст.split("── ВІДПОВІДЬ")[-1].split("──\n")[-1]
    факти = next(поля(запит, "facts", "{"), {})
    речі = {н: dict(ф, forms={_ЛІТЕРА.get(в, в): с for в, с in (ф.get("forms") or {}).items()})
            for н, ф in факти.items() if isinstance(ф, dict) and ф.get("state") == "item"}
    for поради in поля(текст, "advice", "["):
        for ч in поради:
            if isinstance(ч, dict) and isinstance(ч.get("says"), str) and ч.get("says"):
                yield ч, речі


def усі(проби):
    бачили = set()
    шляхи = (ш for ш in проби.rglob("*") if ш.suffix in (".json", ".txt", ".md") and ш.is_file())
    for шлях in sorted(шляхи, key=lambda ш: (ш.parent.name != "обмін", ш.parent.name != "VIDPOVIDI", ш)):
        for ч, речі in записи(шлях):
            рядок = re.sub(r"\s*\(f\d+\)", "", re.sub(r"\{f\d+:([^}]+)\}", r"\1", ч["says"]))
            десять = шлях.relative_to(проби).parts[0].startswith("Десять-")
            if (десять, рядок) in бачили:
                continue
            бачили.add((десять, рядок))
            група = "Десять" if десять else "інші обміни" if шлях.parent.name == "обмін" else "решта"
            yield група, шлях, рядок, ч, речі
    if not бачили:
        raise SystemExit("Нема записів у теці проб")


def та_сама(межа, ч, порада):
    # Усе, крім службових посилань і ярликів, має збігатися від початку до кінця включно з «не», умовами й поясненнями.
    текст = межа._літера_посилання(ч["says"], ч.get("about", []))[0]
    видиме = м.зняти_посилання(м.ЗНАК_ТЕКСТУ.sub(lambda з: "¤" + з[1] + "¤", текст))[0]
    зразок = "".join("(?:" + "|".join(map(re.escape, межа.види_для_примірки[ш].values())) + ")"
                    if і % 2 else re.escape(ш) for і, ш in enumerate(видиме.split("¤")))
    return bool(re.fullmatch(зразок, порада, re.I))


def перевірити(шлях, рядок, ч, речі, адаптувати):
    if адаптувати:
        def відмінок(з):
            return "{" + з[1] + ":" + м._ВІДМІНКИ_МОДЕЛІ[з[2]] + "}" if з[2] in ВІДМІНКИ else з[0]
        ч = dict(ч, says=м.ЗНАК_ТЕКСТУ.sub(відмінок, ч["says"]))
    межа = м.Межа(з_порадами=True)
    межа.факти = речі
    межа.види_для_примірки = {н: вид(ф) for н, ф in речі.items()}
    порада = межа.порада_для_примірки(ч)
    ознака = not п.без_барв_і_рисунка(межа._проза(ч["says"]))

    def виклик(**поля):
        запит = п.промпт([{"слот": "верх"}], як_носити=[рядок], стать=ЧОЛОВІК if "чоловік" in str(шлях) else ЖІНКА, **поля)
        return json.loads(запит).get("how_to_wear", [])

    було = виклик()
    нові = [порада] if порада else []
    стало = виклик(поради_примірки=нові)
    if стало != виклик(поради_примірки=нові, повтор=True):
        raise AssertionError(("інший повтор", шлях, ч))
    if стало and (ознака or стало != нові or not та_сама(межа, ч, стало[0])):
        raise AssertionError(("ознака чи зміна дії", шлях, ч, стало))
    print(json.dumps([str(шлях), ч["says"], було, стало], ensure_ascii=False))
    return Counter(усі=1, до=int(bool(було)), після=int(bool(стало)), ознака_поза_знаком=int(ознака),
                   без_форми=int(not порада), і_до_і_після=int(bool(було and стало)))


if __name__ == "__main__":
    параметри = argparse.ArgumentParser()
    параметри.add_argument("--adapt", action="store_true")
    параметри.add_argument("--probes", type=Path, default=Path("аудит/проби"))
    вибір = параметри.parse_args()
    підсумки = {}
    for група, шлях, рядок, ч, речі in усі(вибір.probes):
        числа = перевірити(шлях, рядок, ч, речі, вибір.adapt)
        підсумки.setdefault(група, Counter()).update(числа)
        if not п._ДІЇ.isdisjoint(п._СЛОВО_ПОРАДИ.findall(п._для_звірки(рядок))):
            підсумки.setdefault(група + " з дією", Counter()).update(числа)
    for назва, числа in підсумки.items():
        print(назва, dict(числа), file=sys.stderr)
