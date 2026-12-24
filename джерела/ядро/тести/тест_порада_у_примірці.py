"""K-SIL-09 лишається у вироку, а примірка відмовляє лише за іншу ваду."""
from unittest import TestCase

from ядро import картка, пул, розбір, суд
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.поняття import Вирок
from ядро.тести.величини_спільне import _ситуація
from ядро.тести.тест_н2 import _відповідь, _запис, _облік
from ядро.тести.записи_проб import деталь, місце_слота


_ПОРАДА = "outfit_dress_alone"
_ДЕТАЛІ = {"embroidery": "embroidery"}
_НЕ_ДО_НАГОДИ = "outfit_dressiness_off_occasion"
_ВИШИТА = "embroidered-dress"
_ГЛАДКА = "plain-dress"
_БУДЕННА = "plain-everyday-dress"
_ВЗУТТЯ = "fixture-shoes"


def _річ(ід, слот, рівень=None, **код):
    """Рядок зі старим кодом і записом за таблицею: деталі — з коду (`none` — жодної), рисунка нема, щабель — `рівень`."""
    деталі = код.get("details") if isinstance(код.get("details"), list) else ()
    рядки = [деталь(_ДЕТАЛІ[д]).strip() for д in деталі]
    рядки.append(f"place {місце_слота(слот)} | kind {'dress' if слот == 'сукня' else 'pumps'} | warms moderately"
                 + (f" | dressiness {рівень}" if рівень else ""))
    return _запис(ід, слот, мітки_речі={"місце": слот, "код": код},
                  запис={"редакція": РЕДАКЦІЯ, "рядки": "\n".join(рядки)})


class ПорадаУПримірці(TestCase):
    def setUp(self):
        self.день = _ситуація("smart")
        сукня = dict(kind="dress", length="mid_calf", silhouette="a_line", print="none", warmth="medium")
        каталог = (
            _річ(_ВИШИТА, "сукня", **сукня, details=["embroidery"], рівень="smart"),
            _річ(_ГЛАДКА, "сукня", **сукня, details="none", рівень="smart"),
            _річ(_БУДЕННА, "сукня", **сукня, details="none", рівень="everyday"),
            _річ(_ВЗУТТЯ, "взуття", kind="shoes", heel_cm=2, shoe_height="foot"),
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
