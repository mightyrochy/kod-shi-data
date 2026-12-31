"""K-SIL-09 лишається у вироку, а примірка відмовляє лише за іншу ваду."""
from unittest import TestCase

from ядро import додатки, картка, пул, розбір, суд
from ядро.величини import акцент
from ядро.поняття import Вирок, Ситуація, Факт
from ядро.річ_таблиці import Крамниця
from ядро.тести.величини_спільне import _план, _ситуація
from ядро.тести.тест_н2 import _відповідь, _запис, _облік
from ядро.тести.записи_проб import деталь, збережений


_ПОРАДА = "outfit_dress_alone"
_НЕ_ДО_НАГОДИ = "outfit_dressiness_off_occasion"
_ВИШИТА = "embroidered-dress"
_ГЛАДКА = "plain-dress"
_БУДЕННА = "plain-everyday-dress"
_ВЗУТТЯ = "fixture-shoes"
_СУКНЯ = "place dress | kind dress | hem widest calf | toward hem flares | warms moderately\npattern none"

_СИНЯ = "c base, main, navy, blue, dark, muted, cool: темно-синя"
_БІЛА = "c base, main, white, white, very light, muted, neutral: біла"


def _річ(ід, слот, рядки):
    return _запис(ід, слот, запис=збережений(рядки))


class ПорадаУПримірці(TestCase):
    def setUp(self):
        self.день = _ситуація("smart")
        взуття = збережений("place shoes | kind pumps | warms moderately", Крамниця(підбор_см=2))
        каталог = (
            _річ(_ВИШИТА, "сукня", деталь("embroidery") + _СУКНЯ + "\ndressiness smart"),
            _річ(_ГЛАДКА, "сукня", _СУКНЯ + "\ndressiness smart\ndetails none"),
            _річ(_БУДЕННА, "сукня", _СУКНЯ + "\ndressiness everyday\ndetails none"),
            _запис(_ВЗУТТЯ, "взуття", запис=взуття),
        )
        self.пул = пул.зібрати(self.день, 1, 37, каталог)
        self.адреси = _облік(self.пул)

    def _образ(self, ід, старий=None):
        сукня = self.адреси[ід]
        відповідь = _відповідь(outfits=[{"id": "o1", "items": [сукня, self.адреси[_ВЗУТТЯ]]}])
        образ, = розбір.прочитати(відповідь, "ремонт" if старий else "складання", self.пул,
                                  образи=(старий,) if старий else ())
        return образ

    def _суд(self, образ):
        вирок = суд.судити(образ, self.день, self.пул, {})
        self.assertIsInstance(вирок, Вирок, вирок)
        return вирок

    def test_порада_лишається_у_вироку_і_дозволяє_заміну(self):
        образ = self._образ(_ВИШИТА)
        до = self._суд(образ)
        self.assertNotIn(_ПОРАДА, {з.код for з in до.заяви})

        номери = [self.адреси[ід] for ід in (_ГЛАДКА, _БУДЕННА)]
        кандидати = {н: self.пул.записи[н] for н in номери}
        примірка = суд.примірка(образ, self.день, self.пул, {}, до=до, прибрати=self.адреси[_ВИШИТА])
        self.assertEqual(примірка("dress", кандидати), (self.адреси[_ГЛАДКА],))

        повтор = self._образ(_ГЛАДКА, образ)
        після = self._суд(повтор)
        порада, = [з for з in після.заяви if з.код == _ПОРАДА]
        self.assertEqual((порада.правило, порада.речі), ("K-SIL-09", (self.адреси[_ГЛАДКА],)))
        self.assertEqual(порада.дії, ())
        self.assertFalse(суд.потребує_ремонту(після))
        self.assertIsNone(суд.вада_примірки(до, після))
        показ = картка.зібрати(повтор, після, None, self.пул, (), ситуація=self.день)
        рядок, = [з for з in показ.заяви_картки if з["код"] == _ПОРАДА]
        self.assertEqual(рядок["речі"], (_ГЛАДКА,))
        self.assertNotIn("для_неї", рядок)  # оцінка складу без дії (#6778)

    def test_інша_вада_лишається_підставою_відмови_примірки(self):
        образ = self._образ(_ВИШИТА)
        до = self._суд(образ)
        після = self._суд(self._образ(_БУДЕННА, образ))
        self.assertIn(_ПОРАДА, {з.код for з in після.заяви})
        вада, = [з for з in після.заяви if з.код == _НЕ_ДО_НАГОДИ]
        self.assertIn(self.адреси[_БУДЕННА], вада.речі)
        self.assertEqual(суд.вада_примірки(до, після), "lost_evidence")


class СорочкаДоКостюма(TestCase):
    """#7119: костюм із пальтом просить сорочку, а кожну відкидали вади, які до сорочки не належать."""

    def _дібрати(self, план=None):
        """(Вирок до, стан групи, код поради на пальті з приміряною сорочкою)."""
        день = Ситуація(1, {"смуга_погоди": Факт("frost", "форма")}, план=план)
        крамниця = {"url": "https://example.org/x"}
        каталог = (
            _річ("піджак", "верх", "place top | kind blazer | warms moderately\npattern none\n" + _СИНЯ),
            _річ("штани", "низ", "place bottom | kind trousers | warms moderately\npattern none\n" + _СИНЯ),
            _річ("взуття", "взуття", "place shoes | kind flat ankle boots | warms strongly\npattern none\n" + _СИНЯ),
            _річ("пальто", "верхній_шар", "place outerwear | kind coat | fit.top close | warms strongly\npattern none\n" + _СИНЯ),
            dict(_річ("сорочка", "верх", "place top | kind shirt | sleeve wrist | warms slightly\nmaterial cotton shirting | thickness thin\npattern none\n" + _БІЛА), **крамниця),
        )
        добір = пул.зібрати(день, 1, 37, каталог)
        номери = _облік(добір)
        образ, = розбір.прочитати(_відповідь(outfits=[{"id": "o1", "items": [
            номери[ід] for ід in ("піджак", "штани", "взуття", "пальто")]}]), "складання", добір)
        до = суд.судити(образ, день, добір, {})
        група, = додатки.для_образу(добір, [{"name": "біла сорочка", "kind": "shirt"}],
                                    (р["ід"] for р in образ.речі), пул.рядки_за_ід(каталог),
                                    суд.примірка(образ, день, добір, {}), номер_образу=образ.номер)
        з_нею = суд._суд_складу(образ, день, добір, {}, (), примірка=True,
                                додати=(номери["сорочка"], добір.записи[номери["сорочка"]]))
        return до, група, з_нею, номери

    def test_порада_приміряти_пальто_не_відкидає_сорочки(self):
        до, група, з_нею, номери = self._дібрати()
        порада = [з for з in з_нею.заяви if з.код == "close_winter_layer_needs_room"]
        self.assertEqual([з.речі for з in порада], [(номери["пальто"],)])
        self.assertNotIn("close_winter_layer_needs_room", {з.код for з in до.заяви})
        self.assertEqual(група.стан, "offered")

    def test_біла_сорочка_не_посилює_браку_акценту(self):
        до, група, з_нею, _ = self._дібрати(_план(місце_акценту="clothing"))
        for вирок in (до, з_нею):
            self.assertTrue({акцент.ЗАЯВА, акцент.БЕЗ_ПУЛУ} & {з.код for з in вирок.заяви}, вирок.заяви)
        self.assertEqual(група.стан, "offered")
