"""K-SIL-09 лишається у вироку, а примірка зберігає виконаний задум лінії."""
from unittest import TestCase

from ядро import картка, пул, розбір, суд
from ядро.поняття import Вирок, Ситуація, Факт
from ядро.тести.тест_н2 import _відповідь, _запис, _облік


_ПОРАДА = "outfit_dress_alone"
_СУПЕРЕЧНІСТЬ = "material_role_conflict"
_ВИШИТА = "embroidered-dress"
_ПЛИННА = "plain-fluid-dress"
_ЖОРСТКА = "plain-rigid-dress"
_ВЗУТТЯ = "fixture-shoes"


def _річ(ід, слот, **код):
    return _запис(ід, слот, мітки_речі={"місце": слот, "код": код})


class ПорадаУПримірці(TestCase):
    def setUp(self):
        self.день = Ситуація(1, {"смуга_погоди": Факт("mild", "форма")})
        сукня = dict(kind="dress", length="mid_calf", silhouette="a_line", print="none", warmth="medium")
        каталог = (
            _річ(_ВИШИТА, "сукня", **сукня, details=["embroidery"], structure="soft", drape="fluid"),
            _річ(_ПЛИННА, "сукня", **сукня, details="none", structure="soft", drape="fluid"),
            _річ(_ЖОРСТКА, "сукня", **сукня, details="none", structure="rigid", drape="crisp"),
            _річ(_ВЗУТТЯ, "взуття", kind="shoes", heel_cm=2, shoe_height="foot"),
        )
        self.пул = пул.зібрати(self.день, 1, 37, каталог)
        self.адреси = _облік(self.пул)

    def _образ(self, ід, старий=None, *, лінія=True):
        сукня = self.адреси[ід]
        як = [{"item": сукня, "material_role": "flow"}] if лінія else []
        відповідь = _відповідь(outfits=[{"id": "o1", "items": [сукня, self.адреси[_ВЗУТТЯ]], "worn": як}])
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

        номери = [self.адреси[ід] for ід in (_ПЛИННА, _ЖОРСТКА)]
        кандидати = {н: self.пул.записи[н] for н in номери}
        примірка = суд.примірка(образ, self.день, self.пул, {}, до=до, прибрати=self.адреси[_ВИШИТА])
        self.assertEqual(примірка("dress", кандидати), (self.адреси[_ПЛИННА],))

        повтор = self._образ(_ПЛИННА, образ)
        після = self._суд(повтор)
        порада, = [з for з in після.заяви if з.код == _ПОРАДА]
        self.assertEqual((порада.правило, порада.речі), ("K-SIL-09", (self.адреси[_ПЛИННА],)))
        self.assertEqual(порада.дії, ())
        self.assertFalse(суд.потребує_ремонту(після))
        self.assertIsNone(суд.вада_примірки(до, після))
        показ = картка.зібрати(повтор, після, None, self.пул, (), ситуація=self.день)
        рядок, = [з for з in показ.заяви_картки if з["код"] == _ПОРАДА]
        self.assertEqual(рядок["речі"], (_ПЛИННА,))
        self.assertNotIn("для_неї", рядок)  # оцінка складу без дії (#6778)

    def test_інша_вада_лишається_підставою_відмови_примірки(self):
        for лінія, причина in ((True, "lost_evidence"), (False, "new_value_finding")):
            with self.subTest(підтверджена_лінія=лінія):
                образ = self._образ(_ВИШИТА, лінія=лінія)
                до = self._суд(образ)
                повтор = self._образ(_ЖОРСТКА, образ)
                після = self._суд(повтор)
                self.assertIn(_ПОРАДА, {з.код for з in після.заяви})
                вада, = [з for з in після.заяви if з.код == _СУПЕРЕЧНІСТЬ]
                self.assertEqual((вада.правило, вада.речі), ("K-MAT-02", (self.адреси[_ЖОРСТКА],)))
                self.assertEqual(суд.вада_примірки(до, після), причина)
