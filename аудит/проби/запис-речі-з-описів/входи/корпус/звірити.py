"""Покриття питань корпусу в архіві записів. Читає факти тим самим читачем, що й добір."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = next(тека for тека in ТУТ.parents if (тека / "AGENTS.md").is_file())
sys.path.insert(0, str(КОРІНЬ / "джерела"))

from ядро import запис
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ

СХЕМА = "джерела/ядро/дані/мітки_речі.json"
АРХІВ = КОРІНЬ / "джерела/каталог_записи_речей_v2.jsonl.gz"
НЕМА_ЗНАЧЕННЯ = (None, "", "unknown", НЕВІДОМО, "не_стосується", [])


@dataclass(frozen=True)
class Шлях:
    поле: str
    частина: str
    код: str

    @classmethod
    def розібрати(cls, рядок):
        шлях, _, код = рядок.partition("=")
        поле, _, частина = шлях.partition(".")
        return cls(поле, частина, код)

    def означення(self):
        поле = запис.ПОЛЯ[self.поле]
        значення = поле["значення"]
        if self.частина:
            значення = значення["частини"][self.частина]
        коди = значення.get("коди", [])
        if "за_місцем" in значення:
            коди = [код for місце in значення["за_місцем"].values() for код in місце["коди"]]
        if self.код and self.код not in коди:
            raise ValueError(f"Коду {self.код} нема у визначенні {self.поле}")
        форма = next(назва for назва in ("текст", "число", "шкала", "частини", "реєстр", "речі",
                                        "виведено", "коди", "за_місцем") if назва in значення)
        return {"форма": форма, "джерела_зі_схеми": поле["джерела"], "місця": поле["де"]}

    def стан(self, значення):
        """Явна відсутність, непевність і читаний певний факт мають різні лічильники."""
        if значення in НЕМА_ЗНАЧЕННЯ:
            return "невідомо"
        if значення == "none":
            return "явно_немає"
        if значення == "uncertain":
            return "непевно"
        if isinstance(значення, dict) and any(ключ in значення for ключ in (НЕ_ПЕВНИЙ, "uncertain")):
            return "непевно"
        if self.частина:
            значення = [
                пункт.get(self.частина) for пункт in (значення if isinstance(значення, list) else [значення])
                if isinstance(пункт, dict)
            ]
        пункти = значення if isinstance(значення, list) else [значення]
        непевні = [пункт for пункт in пункти if isinstance(пункт, dict)
                   and any(ключ in пункт for ключ in (НЕ_ПЕВНИЙ, "uncertain"))]
        певні = [пункт for пункт in пункти if пункт not in непевні
                 and пункт not in (*НЕМА_ЗНАЧЕННЯ, "uncertain", "none")]
        if певні:
            return "є" if not self.код or self.код in певні else "інший_код"
        if непевні or "uncertain" in пункти:
            return "непевно"
        return "явно_немає" if "none" in пункти else "невідомо"


def таблиця_питань(дані):
    поля, прохід = [КОРІНЬ / файл for файл in дані["джерела"]]
    рядки = поля.read_text(encoding="utf-8").splitlines()
    джерельні = {}
    for номер_рядка, рядок in enumerate(рядки, 1):
        збіг = re.match(r"\| (\d+) \| (.*?) \|", рядок)
        if збіг:
            номер, назва = збіг.groups()
            джерельні[int(номер)] = (номер_рядка, назва)
    питання_запиту = дані["питання"]
    if [п["номер"] for п in питання_запиту] != sorted(джерельні):
        raise ValueError("Номери питань розійшлися з ПОЛЯ-ЗАПИСУ.md")

    групи = defaultdict(set)
    група = None
    for рядок in прохід.read_text(encoding="utf-8").splitlines():
        заголовок = re.match(r"^## ([АБВГ])\.", рядок)
        if заголовок:
            група = заголовок[1]
        elif рядок.startswith("## "):
            група = "поза" if рядок == "## Поза запитом" else None
        if група in {"А", "Б", "В"}:
            номера = re.match(r"^\| ([\d, ]+) \|", рядок)
            if номера:
                групи[група].update(map(int, re.findall(r"\d+", номера[1])))
        elif група in {"Г", "поза"}:
            групи[група].update(map(int, re.findall(r"(?<![\w])([1-9]\d?)(?=\s+(?:\(|—))", рядок)))
    for питання in питання_запиту:
        номер = питання["номер"]
        if (питання["рядок"], питання["назва"]) != джерельні[номер]:
            raise ValueError(f"Змінилася адреса чи назва джерельного питання {номер}")
        if set(питання["групи"]) != {г for г, номера in групи.items() if номер in номера}:
            raise ValueError(f"Змінилася група проходу питання {номер}: {dict(групи)}")
        if set(питання["перевірки"]) - дані["докази"].keys():
            raise ValueError(f"Невідомий доказ у питанні {номер}")
    for опис in дані["докази"].values():
        if not (КОРІНЬ / опис["джерело"]).is_file():
            raise ValueError(f"Джерело доказу відсутнє: {опис['джерело']}")


def місце_частини(частина, місце_цілого):
    місце = частина.get("slot")
    if місце in запис.МІСЦЯ:
        return місце
    вид = частина.get("kind")
    місця = запис.місця_виду(вид) if isinstance(вид, str) else ()
    return місця[0] if len(місця) == 1 else місце_цілого


def лічба(архів, шляхи):
    за_полем = defaultdict(list)
    for назва, шлях in шляхи.items():
        за_полем[шлях.поле].append((назва, шлях))
    лічильники = defaultdict(lambda: defaultdict(lambda: defaultdict(Counter)))
    одиниці = defaultdict(Counter)

    def звірити(тип, місце, код):
        позначка = місце if isinstance(місце, str) else НЕ_ПЕВНИЙ if isinstance(місце, dict) else НЕВІДОМО
        одиниці[тип][позначка] += 1
        for поле, шляхи_поля in за_полем.items():
            if not запис.діє(поле, місце):
                continue
            наявне = поле in код
            значення, збій = запис.поле_факту(поле, код[поле], місце) if наявне else (None, None)
            for назва, шлях in шляхи_поля:
                лічильник = лічильники[назва][тип][позначка]
                лічильник["застосовно_за_місцем"] += 1
                лічильник["кореневе_поле_у_записі"] += наявне
                if not наявне:
                    стан = "немає_поля"
                else:
                    стан = "збій_читача" if збій else шлях.стан(значення)
                лічильник[стан] += 1

    with gzip.open(архів, "rt", encoding="utf-8") as файл:
        іди = set()
        for ід, річ in map(json.loads, файл):
            if ід in іди:
                raise ValueError(f"Повторний запис {ід}")
            іди.add(ід)
            місце, код = річ.get("місце"), річ["код"]
            звірити("речі", місце, код)
            частини, збій = запис.поле_факту("parts", код.get("parts"), місце)
            if not збій and isinstance(частини, list):
                for частина in частини:
                    звірити("частини", місце_частини(частина, місце), частина)
    return одиниці, лічильники


def sha256(файл):
    with файл.open("rb") as потік:
        return file_digest(потік, "sha256").hexdigest()


def головна():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--архів", type=Path, default=АРХІВ)
    cli.add_argument("--без-архіву", action="store_true", help="Звірити лише відповідність джерелам і схемі")
    args = cli.parse_args()
    файл_питань = ТУТ / "питання.json"
    дані = json.loads(файл_питань.read_text(encoding="utf-8"))
    таблиця_питань(дані)
    шляхи = {назва: Шлях.розібрати(назва) for п in дані["питання"] for назва in п["поля"]}
    результат = {
        "версія": дані["версія"],
        "відбитки_sha256": {
            "питання": sha256(файл_питань),
            "схема": sha256(КОРІНЬ / СХЕМА),
            "читач": sha256(Path(запис.__file__)),
        },
        "питання": {п["номер"]: п["поля"] for п in дані["питання"]},
        "поля": {назва: шлях.означення() for назва, шлях in шляхи.items()},
    }
    if not args.без_архіву:
        одиниці, лічильники = лічба(args.архів, шляхи)
        результат["відбитки_sha256"]["архів"] = sha256(args.архів)
        результат["одиниць_за_місцем"] = одиниці
        for назва, поле in результат["поля"].items():
            поле["покриття"] = лічильники[назва]
    json.dump(результат, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    головна()
