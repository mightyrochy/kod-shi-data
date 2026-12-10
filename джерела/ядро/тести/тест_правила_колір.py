"""Частина знань «колір» (`ядро/правила_речі/колір.py`, наряд Суд-наново-А-колір): K-PAL-11 на записаних речах
каталогу (`фікстури/колір_метал_прикрас.json` — рядки каталогу з їхнім записом, як їх читає пул) і записаних сценах
сталого набору (`аудит/проби/добір-наново-0612/скрипти/сцени.py`), без моделі, мосту й ноутбука."""
import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path

from ядро import під_день, ситуація as С
from ядро.поняття import НЕ_ПЕВНИЙ, Факт
from ядро.правила_речі import колір
from ядро.правила_речі.основа import МОВЧИТЬ, НЕ, ТАК
from ядро.річ import читати
from ядро.тести.ситуації import повна_відповідь, прогнати

КОРІНЬ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(КОРІНЬ / "аудит" / "проби" / "добір-наново-0612" / "скрипти"))
from сцени import СЦЕНИ  # noqa: E402

ДАТА = "2026-12-06"
РЯДКИ = json.loads((Path(__file__).parent / "фікстури" / "колір_метал_прикрас.json").read_text(encoding="utf-8"))
РЕЧІ = {р.ід: р for р in map(читати, РЯДКИ)}
# Речі фікстури — за тоном металу й видом запису, а не за ід: тест судить правило на записі, яким його дає каталог.


def річ(слот, тон, вид=None):
    for р in РЕЧІ.values():
        ф = р.код.get("metal_tone")
        if р.слот == слот and (ф.значення if ф else None) == тон and (вид is None or р.код["kind"].значення == вид):
            return р
    raise LookupError((слот, тон, вид))


def ситуація(назва, **заміни):
    """Ситуація записаної сцени через чинний хід Ч1 (як `ядро_локально.ситуація_з`); `заміни` — поля складеної
    відповіді розмови (`wishes`, `named_items`), `плитка` — правки форми, `дописати` — її слова після слів сцени
    (уривки замін — з них)."""
    _жінка, слова, відповідь, *форма = СЦЕНИ[назва]
    плитка = заміни.pop("плитка", {})
    слова = ", ".join((слова, *заміни.pop("дописати", ())))
    тіло = json.dumps(повна_відповідь({"reply": "Записала.", "need": "case", **відповідь, **заміни}),
                      ensure_ascii=False)
    с, збій, _ = прогнати([{"хто": "вона", "текст": слова}], [{"текст": тіло}], дата=ДАТА)
    if збій is not None:
        raise ValueError(збій)
    for поле, значення in {**(форма[0] if форма else {}), **плитка}.items():
        с = С.правка(с, поле, значення, ДАТА)
    return с


def вирок(р, с):
    return колір._метал(р, під_день.день(с))


class МеталПрикрасиЇїСловами(unittest.TestCase):
    """«прикраси хочу срібні» (ж2_похорон_срібло): бажання `metal_tone` white без виду."""

    @classmethod
    def setUpClass(cls):
        cls.с = ситуація("ж2_похорон_срібло")

    def test_прикраса_іншого_певного_тону_не_під_день_і_пул_її_знімає(self):
        for тон in ("yellow", "rose"):
            р = річ("сережки", тон)
            with self.subTest(тон=тон):
                self.assertEqual(вирок(р, self.с), (НЕ, "metal_not_her_request"))
                в = під_день.судити(р, під_день.день(self.с))
                self.assertEqual((в.вирок, в.правило, в.щаблів), (НЕ, "K-PAL-11", 0))
        self.assertEqual(вирок(річ("браслет", "yellow"), self.с), (НЕ, "metal_not_her_request"))

    def test_її_тон_так(self):
        self.assertEqual(вирок(річ("сережки", "white"), self.с), (ТАК, None))

    def test_без_металу_правило_не_каже(self):
        self.assertIsNone(вирок(річ("сережки", "none"), self.с))

    def test_два_тони_чи_не_певний_мовчить_а_без_запису_тону_мовчить(self):
        self.assertEqual(вирок(річ("сережки", "mixed"), self.с), (МОВЧИТЬ, "metal_tone_not_certain"))
        біла = річ("сережки", "white")
        for межі in (("white", "yellow"), ("none", "yellow")):
            з_межами = replace(біла, код={**біла.код, "metal_tone": Факт(НЕ_ПЕВНИЙ, "фото", межі=межі)})
            with self.subTest(межі=межі):
                self.assertEqual(вирок(з_межами, self.с), (МОВЧИТЬ, "metal_tone_not_certain"))
        не_певна_інша = replace(біла, код={**біла.код, "metal_tone": Факт(НЕ_ПЕВНИЙ, "фото", межі=("yellow", "rose"))})
        self.assertEqual(вирок(не_певна_інша, self.с), (НЕ, "metal_not_her_request"))
        self.assertEqual(вирок(річ("брошка", None), self.с), (МОВЧИТЬ, "metal_tone_unknown"))

    def test_фурнітура_інших_місць_її_проханням_про_прикраси_не_судиться(self):
        self.assertIsNone(вирок(річ("сумка", "yellow"), self.с))

    def test_названу_нею_прикрасу_пропускає(self):
        с = ситуація("ж2_похорон_срібло", дописати=["і мої золоті кільця"], named_items=[{"record": {"kind": ["hoops"], "metal_tone": ["yellow"]},
                                                         "quote": "мої золоті кільця"}])
        self.assertEqual(вирок(річ("сережки", "yellow", "hoops"), с), (ТАК, None))
        self.assertEqual(вирок(річ("браслет", "yellow"), с), (НЕ, "metal_not_her_request"))


class МеталПрикрасиБезЇїСлова(unittest.TestCase):
    def test_без_її_тону_правило_мовчить_про_день_на_всіх_сценах(self):
        """Гілка профілю («warm → gold») — hint: протилежний метал палітри пул не знімає (власник 21.09)."""
        for назва in СЦЕНИ:
            if назва == "ж2_похорон_срібло":
                continue
            с = ситуація(назва)
            for р in РЕЧІ.values():
                with self.subTest(сцена=назва, річ=р.ід):
                    self.assertIsNone(вирок(р, с))

    def test_бажання_іншого_виду_прикрас_не_стосується(self):
        """Хибний запис бажання (дошка 17699: вид — колготи й шкарпетки, тонів — усі) прикрас не судить."""
        с = ситуація("ж2_похорон_срібло", wishes=[{"record": {"kind": ["tights", "socks"], "metal_tone": ["white"]},
                                                   "quote": "прикраси хочу срібні"}])
        self.assertIsNone(вирок(річ("сережки", "yellow"), с))


class МеталПрикрасиЗВидом(unittest.TestCase):
    def test_бажання_з_видом_судить_лише_цей_вид(self):
        с = ситуація("ж7_звичайний_день_кеди", дописати=["сережки хочу золоті кільця"], wishes=[{"record": {"kind": ["hoops"], "metal_tone": ["yellow"]},
                                                         "quote": "золоті кільця"}])
        self.assertEqual(вирок(річ("сережки", "yellow", "hoops"), с), (ТАК, None))
        self.assertEqual(вирок(річ("сережки", "rose", "hoops"), с), (НЕ, "metal_not_her_request"))
        self.assertIsNone(вирок(річ("сережки", "white", "studs"), с))
        self.assertIsNone(вирок(річ("браслет", "yellow"), с))


class МеталПлиткиПрикрас(unittest.TestCase):
    def test_плитка_золото_жовте_й_рожеве_так_біле_не(self):
        с = ситуація("ж7_звичайний_день_кеди", плитка={"прикраси": "gold"})
        self.assertEqual(вирок(річ("сережки", "yellow"), с), (ТАК, None))
        self.assertEqual(вирок(річ("сережки", "rose"), с), (ТАК, None))
        self.assertEqual(вирок(річ("сережки", "white"), с), (НЕ, "metal_not_her_request"))

    def test_плитка_без_металу_тону_не_каже(self):
        с = ситуація("ж7_звичайний_день_кеди", плитка={"прикраси": "pearls"})
        self.assertIsNone(вирок(річ("сережки", "yellow"), с))


if __name__ == "__main__":
    unittest.main()
