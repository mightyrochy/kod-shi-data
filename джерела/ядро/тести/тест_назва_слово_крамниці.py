# -*- coding: utf-8 -*-
"""СЛОВО КОЛЬОРУ КРАМНИЦІ В НАЗВІ РЕЧІ (#6779).

Прогін 21.12: молочні куртку (vmma, `molochna-kurtka-z-utepliuvachem-g-loft`) і сумку (welfare, `9185-milk`) картка
звала «жовта куртка», «жовта сумка» — код відтінку обох `pale_yellow`, а поле «Колір» крамниці — «молочний». Поле,
відтінки й види тут — із запису цих двох речей. Модель не кличеться."""
import os
import tempfile
import unittest
from xml.sax.saxutils import escape

import фід_каталог
from фід_варіант import поле_одного_кольору
from ядро import назва_з_запису as НЗ
from ядро.запит import _ознаки_коду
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
