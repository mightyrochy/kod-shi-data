"""Сукня → штани, штани → сукня: образ після заміни цілий, а відмова каже, чого забракло (#6828)."""
from dataclasses import replace
import json
from unittest import TestCase

from .. import зміна_образу, пул, розбір, руки
from ..поняття import Збій, Ситуація
from .тест_вимоги_дня import _рядок
from .тест_н2 import _відповідь
from .тест_склад_вимог import _номери

КАТАЛОГ = [_рядок(ід, слот, вид) for ід, слот, вид in (
    ("dress-1", "сукня", "dress"), ("dress-2", "сукня", "dress"), ("trousers-1", "низ", "trousers"), ("jeans-1", "низ", "jeans"),
    ("blouse-1", "верх", "blouse"), ("shirt-1", "верх", "shirt"), ("shoes-1", "взуття", "shoes"), ("jacket-1", "верхній_шар", "jacket"))]


def _образ(речі, каталог, рука=1, носіння=()):
    день = Ситуація(1)
    добір = пул.зібрати(день, рука, 37, каталог)
    номери = _номери(добір)
    образ, = розбір.прочитати(_відповідь(outfits=[{
        "id": "o1", "items": [номери[ід] for ід in речі],
        "worn": [dict(з, item=номери[з["item"]]) for з in носіння]}]), "складання", добір)
    return образ, день, добір, номери


def _заміна(речі, стара, слот, каталог=КАТАЛОГ, рука=1, носіння=()):
    """Доводить заміну до першого запиту стилістці: (запит, продовження, номери) або (збій, None, номери)."""
    образ, день, _, номери = _образ(речі, каталог, рука, носіння)
    хід = руки.заміна(образ, день, 37, каталог, {}, {"вікно": 100_000, "джерело_вікна": "model_docs", "вихід": 4_000,
                                                     "мова_картки": "uk"}, [], стара, (), слот_нової=слот)
    try:
        return next(хід), хід, номери
    except StopIteration as кінець:
        return кінець.value.збій, None, номери


def _тіло(запит):
    return json.loads(запит.модель["messages"][0]["content"])


class ЗамінаНаІншийВид(TestCase):
    def test_штани_замість_сукні_приходять_із_верхом(self):
        for рука in (1, 2):
            with self.subTest(рука=рука):
                запит, хід, номери = _заміна(("dress-1", "shoes-1", "jacket-1"), "dress-1", "низ", рука=рука,
                                             носіння=[{"item": "dress-1", "material_role": "flow"}])
                тіло = _тіло(запит)
                верхи = {номери["blouse-1"], номери["shirt-1"]}
                self.assertEqual(тіло["completing"]["kind"], "top")
                self.assertEqual({н: set(ряд) for н, ряд in тіло["completing"]["fits"].items()},
                                 {номери["trousers-1"]: верхи, номери["jeans-1"]: верхи})
                self.assertEqual(set(запит.номери), {номери["trousers-1"], номери["jeans-1"], *верхи})
                # Сам номер штанів — ще не образ: верх стилістка називає разом із ними.
                повтор = хід.send({"текст": json.dumps({"item": номери["trousers-1"], "also": None})})
                self.assertEqual(_тіло(повтор)["retry"]["field"], "also")
                далі = хід.send({"текст": json.dumps({"item": номери["trousers-1"], "also": номери["shirt-1"]})})
                self.assertEqual(далі.вид, "опис")

    def test_сукня_замість_штанів_знімає_верх_під_нею(self):
        запит, хід, номери = _заміна(("blouse-1", "trousers-1", "shoes-1"), "trousers-1", "сукня")
        тіло = _тіло(запит)
        self.assertEqual(тіло["replacement"]["leaves_with_old"],
                         {номери[ід]: [номери["blouse-1"]] for ід in ("dress-1", "dress-2")})
        self.assertNotIn("completing", тіло)
        self.assertEqual(тіло["answer_schema"]["required"], ["item"])
        self.assertEqual(хід.send({"текст": json.dumps({"item": номери["dress-1"]})}).вид, "опис")

    def test_шар_що_був_зі_старою_річчю_лишається(self):
        """Сорочка під сукнею — її задум: на місці сукні стають штани, а другого верху образ не просить."""
        запит, _, номери = _заміна(("dress-1", "shirt-1", "shoes-1"), "dress-1", "низ")
        self.assertNotIn("completing", _тіло(запит))
        self.assertEqual(set(запит.номери), {номери["trousers-1"], номери["jeans-1"]})

    def test_відмова_каже_чого_забракло(self):
        без = lambda *слоти: [р for р in КАТАЛОГ if р["слот"] not in слоти]
        for каталог, речі, стара, слот, дані in (
                (без("низ"), ("dress-1", "shoes-1"), "dress-1", "низ", {"бракує": ["bottom"]}),
                (без("верх"), ("dress-1", "shoes-1"), "dress-1", "низ", {"бракує": ["top"]}),
                (без("низ", "верх"), ("dress-1", "shoes-1"), "dress-1", "низ", {"бракує": ["bottom", "top"]}),
                (без("сукня"), ("blouse-1", "trousers-1", "shoes-1"), "trousers-1", "сукня", {"бракує": ["dress"]}),
                (КАТАЛОГ[:1] + КАТАЛОГ[2:], ("dress-1", "shoes-1"), "dress-1", "сукня", {})):
            with self.subTest(дані=дані):
                збій, _, _ = _заміна(речі, стара, слот, каталог)
                self.assertIsInstance(збій, Збій)
                self.assertEqual((збій.вид, збій.дані), ("заміни_нема", дані))

    def test_її_власний_верх_сукня_не_знімає(self):
        образ, _, добір, номери = _образ(("blouse-1", "trousers-1", "shoes-1"), КАТАЛОГ)
        добір = replace(добір, її_речі=(номери["blouse-1"],))
        збій = розбір.замінити(образ, добір, номери["trousers-1"], номери["dress-1"], "заміна")
        self.assertEqual((збій.вид, збій.дані), ("схема", {"бракує": "top"}))
        self.assertEqual(зміна_образу.чого_забракло(добір, КАТАЛОГ, образ, номери["trousers-1"], "сукня", ()),
                         {"потрібне": "top", "прохання": True})

    def test_заміна_того_самого_виду_йде_як_ішла(self):
        запит, хід, номери = _заміна(("dress-1", "shoes-1"), "dress-1", None)
        self.assertEqual(запит.номери, (номери["dress-2"],))
        self.assertNotIn("completing", _тіло(запит))
        self.assertNotIn("leaves_with_old", _тіло(запит)["replacement"])
        self.assertEqual(хід.send({"текст": json.dumps({"item": номери["dress-2"]})}).вид, "опис")
