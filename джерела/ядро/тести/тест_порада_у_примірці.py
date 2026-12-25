"""K-SIL-09 лишається у вироку, а примірка відмовляє лише за іншу ваду."""
from unittest import TestCase

from ядро import картка, пул, розбір, суд
from ядро.поняття import Вирок
from ядро.річ_таблиці import Крамниця
from ядро.тести.величини_спільне import _ситуація
from ядро.тести.тест_н2 import _відповідь, _запис, _облік
from ядро.тести.записи_проб import деталь, збережений


_ПОРАДА = "outfit_dress_alone"
_НЕ_ДО_НАГОДИ = "outfit_dressiness_off_occasion"
_ВИШИТА = "embroidered-dress"
_ГЛАДКА = "plain-dress"
_БУДЕННА = "plain-everyday-dress"
_ВЗУТТЯ = "fixture-shoes"
_СУКНЯ = "place dress | kind dress | hem widest calf | toward hem flares | warms moderately\npattern none"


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
