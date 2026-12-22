# -*- coding: utf-8 -*-
"""СЛОВО КОЛЬОРУ КРАМНИЦІ В НАЗВІ РЕЧІ (#6779).

Прогін 21.12: молочні куртку (vmma, `molochna-kurtka-z-utepliuvachem-g-loft`) і сумку (welfare, `9185-milk`) картка
звала «жовта куртка», «жовта сумка» — код відтінку обох `pale_yellow`, а поле «Колір» крамниці — «молочний». Поле,
відтінки й види тут — із запису цих двох речей. Модель не кличеться."""
import os
import tempfile
import unittest
from types import SimpleNamespace
from xml.sax.saxutils import escape

import фід_каталог
from фід_варіант import поле_одного_кольору
from ядро import додатки, запит, ситуація
from ядро import назва_з_запису as НЗ
from ядро.запит import _ознаки_коду
from ядро.кольори_схеми import НЕЙТРАЛЬ, СХЕМА_АКЦЕНТ, клас_речі, кольори_схеми, нейтраль_речі
from ядро.річ import читати


def _річ(поле, відтінок="pale_yellow", вид="outer_jacket", слот="верхній_шар"):
    return читати({"id": "р", "слот": слот, "колір_назва": поле, "колір_крамниці": поле,
                   "мітки_речі": {"місце": слот, "код": {"kind": вид, "colour": [{"shade": відтінок, "share": 1.0}]}}})


def _називний(*ознаки, **іменовані):
    return НЗ.назва(_річ(*ознаки, **іменовані))["н"]


def _колір_факту(річ):
    return НЗ.слово_ознаки("color", _ознаки_коду(річ)["color"])


class СловоКрамниціВНазві(unittest.TestCase):
    def test_молочні_куртка_й_сумка_прогону(self):
        for вид, слот, назва in (("outer_jacket", "верхній_шар", "молочна куртка"), ("bag", "сумка", "молочна сумка")):
            with self.subTest(вид):
                річ = _річ("молочний", вид=вид, слот=слот)
                self.assertEqual(назва, НЗ.назва(річ)["н"])
                # факт кольору запиту картки — те саме слово, що в назві; код відтінку суду й добору — як був
                self.assertEqual("молочний", _колір_факту(річ))
                self.assertEqual("pale_yellow", НЗ.відтінок(річ))

    def test_молочне_записане_рожевим_стає_нейтраллю(self):
        # пальто ж-05295@bella-bicchi.com, сукня ж53-5602333f4c8bc9e6d004@onebyone.ua: опис «milky cream», «cream»
        for відтінок, поле, блок in (("pale_yellowish_pink", "молочний", "yellowish_white"),
                                     ("light_yellowish_pink", "молочний", "yellowish_white"),
                                     ("pale_yellowish_pink", "кремовий", "yellowish_white"),
                                     ("light_yellowish_pink", "бежевий", "pale_orange_yellow")):
            with self.subTest(відтінок=відтінок, поле=поле):
                річ = _річ(поле, відтінок)
                self.assertEqual(блок, НЗ.відтінок(річ))
                self.assertEqual("так", нейтраль_речі(річ).роль)
                self.assertEqual(НЕЙТРАЛЬ, клас_речі(кольори_схеми(СХЕМА_АКЦЕНТ, None, сім_я_акценту="синя"),
                                                     річ.поля["колір"]))

    def test_рожеве_лишається_рожевим(self):
        for поле in ("рожевий", "пудровий", "персиковий", None, "electric leaves", "зелений"):
            with self.subTest(поле):
                річ = _річ(поле, "pale_yellowish_pink")
                self.assertEqual("pale_yellowish_pink", НЗ.відтінок(річ))
                self.assertEqual("ні", нейтраль_речі(річ).роль)
        # слово крамниці не робить нейтраллю речі, яка на фото іншого кольору
        self.assertEqual("vivid_pink", НЗ.відтінок(_річ("молочний", "vivid_pink")))
        self.assertEqual("moderate_blue", НЗ.відтінок(_річ("бежевий", "moderate_blue")))

    def test_частки_відтінків_зберігаються(self):
        річ = читати({"id": "р", "слот": "верх", "колір_крамниці": "молочний", "мітки_речі": {"місце": "верх", "код": {
            "kind": "blouse", "colour": [{"shade": "pale_yellowish_pink", "share": 0.7},
                                         {"shade": "yellowish_white", "share": 0.2}, {"shade": "black", "share": 0.1}]}}})
        (перший, частка), (другий, _) = річ.поля["колір"].значення["відтінки"]
        self.assertEqual(("yellowish_white", "black"), (перший, другий))
        self.assertAlmostEqual(0.9, частка)

    def test_доповнення_з_каталогу_має_одне_слово_в_назві_й_факті(self):
        сумка = {"id": "9185", "слот": "сумка", "url": "https://example.org/9185", "колір_назва": "молочний",
                 "колір_крамниці": "молочний", "мітки_речі": {"місце": "сумка", "код": {
                     "kind": "bag", "colour": [{"shade": "pale_yellow", "share": 1.0}]}}}
        група = додатки.Група("a1", {"name": "сумка", "kind": "bag"}, frozenset({"bag"}), "offered",
                              (("o1.a1-1", сумка),))
        товар, = додатки.вибрати((група,), {"a1": "o1.a1-1"})
        self.assertEqual("pale_yellow", товар["опора_опису"]["colour"])  # стилістці — код, як був
        склад = SimpleNamespace(речі=[товар], заяви_картки=(), дія_для_вибору=None, свідомі=(), невідоме=(), рука=1)
        межа = запит.межа_картки(склад, ситуація.порожня("2026-12-22"))
        факт, = [ф for ф in межа.факти.values() if ф["state"] == "item"]
        self.assertEqual(("молочна сумка", "молочний"), (факт["label"], факт["colour"]))

    def test_слово_зводиться_до_прикметника_з_відмінками(self):
        for поле in ("milk", "айворі", "молоко"):
            with self.subTest(поле):
                форми = НЗ.назва(_річ(поле))
                self.assertEqual(("молочна куртка", "молочної куртки", "молочною курткою"),
                                 (форми["н"], форми["р"], форми["о"]))
        self.assertEqual("темно-синя куртка", _називний("темно-синій", "dark_blue"))

    def test_без_поля_чи_з_невідомим_словом_слово_дає_код(self):
        for поле in (None, "electric leaves", "хакі"):
            with self.subTest(поле):
                self.assertEqual("жовта куртка", _називний(поле))

    def test_слово_що_суперечить_відтінку_фото_назвою_не_стає(self):
        self.assertEqual("коричнева куртка", _називний("зелений", "moderate_brown"))  # інша родина
        self.assertEqual("коричнева куртка", _називний("бежевий", "moderate_brown"))  # та сама сімʼя, далі порога
        self.assertEqual("біла куртка", _називний("рожевий", "white"))  # барвне слово на безбарвному відтінку
        self.assertEqual("білий", _колір_факту(_річ("рожевий", "white")))
        self.assertEqual("сіра куртка", _називний("бежевий", "medium_gray"))  # на фото сіре
        self.assertEqual("графітова куртка", _називний("графіт", "dark_gray"))  # сірий відтінок у блоках слова

    def test_поле_крамниці_дає_слово_лише_коли_колір_один(self):
        self.assertEqual("молочний", поле_одного_кольору({"колір_назва": "Молочний."}))
        self.assertEqual("м'ятний", поле_одного_кольору({"колір_назва": "М’ятний"}))
        for офер in ({"колір_назва": None},
                     {"колір_назва": "Чорний", "кольори_акценти": ["Червоний"]},
                     {"колір_назва": "чорний", "кольори_ряду": ["чорний", "бежевий"]},
                     {"колір_назва": "чорний", "параметри": {"~колір": "чорний, бежевий"}}):
            with self.subTest(офер):
                self.assertIsNone(поле_одного_кольору(офер))

    def test_рядок_каталогу_несе_поле_крамниці(self):
        офер = ('<offer id="1" available="true"><name>{}</name><categoryId>1</categoryId><price>900</price>'
                '<url>https://example.invalid/{}</url><picture>https://example.invalid/{}.jpg</picture>'
                '<param name="Колір">{}</param></offer>')
        фід = ('<?xml version="1.0" encoding="utf-8"?><yml_catalog><shop><categories><category id="1">Куртки</category>'
               '</categories><offers>{}</offers></shop></yml_catalog>').format(
                   офер.format("Куртка жіноча", "a", "a", escape("Молочний"))
                   + офер.replace('id="1"', 'id="2"').format("Куртка коротка", "b", "b", "чорний, білий"))
        with tempfile.TemporaryDirectory() as тека:
            шлях = os.path.join(тека, "фід.xml")
            with open(шлях, "w", encoding="utf-8") as файл:
                файл.write(фід)
            рядки = фід_каталог.прочитати_каталог(шлях, ліміт_фото=0, кеш=os.path.join(тека, "кеш.json"))["каталог"]
        self.assertEqual({"1": "молочний", "2": None}, {р["id"].split("@")[0]: р["колір_крамниці"] for р in рядки})


if __name__ == "__main__":
    unittest.main()
