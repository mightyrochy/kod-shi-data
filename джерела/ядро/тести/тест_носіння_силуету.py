"""Перевіряємо одні й ті самі речі з різним носінням від пулу до тексту картки."""
import json
from unittest import TestCase

from ядро import величини, запит, картка, пул, розбір, суд
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.поняття import Ситуація
from ядро.тести.тест_н2 import _відповідь, _запис
from ядро.тести.записи_проб import місце_слота


class НосінняСилуету(TestCase):
    def setUp(self):
        self.день = Ситуація(1)
        self.рядки = [{**_запис(ід, слот, мітки_речі={"місце": слот, "код": {"kind": вид}}),
                       "запис": {"редакція": РЕДАКЦІЯ, "рядки": f"place {місце_слота(слот)} | {рядки}"}}
                      for ід, слот, вид, рядки in (
                          ("a", "верх", "shirt", "kind shirt | fit top voluminous; waist loose"),
                          ("b", "низ", "skirt", "kind skirt | fit hips loose | toward hem flares"))]
        self.пул = пул.зібрати(self.день, 1, 37, self.рядки)
        self.верх, self.низ = [next(р["н"] for р in self.пул.речі if р["ід"] == ід) for ід in ("a", "b")]

    def _склад(self, носіння, старий=None, вирок=None):
        вид = "ремонт" if старий else "складання"
        образи = (старий,) if старий else ()
        з = запит.запит(вид, self.пул, self.день, {}, образи=образи,
                       вироки={старий.ід: вирок} if старий else None)
        правила = json.loads(з.модель["messages"][0]["content"])["task"]["rules"]
        self.assertIn("visible_line", " ".join(правила))
        відповідь = _відповідь(outfits=[{"id": "o1", "items": [self.верх, self.низ], "worn": носіння}])
        результат = розбір.прочитати(відповідь, вид, self.пул, образи=образи)
        self.assertIsInstance(результат, tuple, результат)
        образ, = результат
        висновок = суд.судити(образ, self.день, self.пул, {})
        показ = картка.зібрати(образ, висновок, None, self.пул, (), ситуація=self.день)
        return образ, висновок, [з for з in показ.заяви_картки if з["правило"] == "K-SIL-03"]

    def test_носіння_змінює_висновок_без_заміни_речей(self):
        як = [{"item": self.верх, "visible_line": "none"}, {"item": self.верх, "hem_visible": "yes"},
              {"item": self.низ, "visible_line": "none"}]
        образ, вирок, заяви = self._склад(як)
        заява, = заяви
        self.assertEqual(заява["речі"], ("a", "b"))
        self.assertEqual(заява["для_неї"], величини.слова(заява["код"], заява["значення"]))
        інше = [{"item": self.верх, "visible_line": "exposed_wrist"}, *як[1:]]
        оновлений, _, заяви = self._склад(інше, образ, вирок)
        self.assertEqual(оновлений.речі, образ.речі)
        self.assertFalse(заяви)

    def test_пропуск_і_суперечність_не_доводять_відсутності(self):
        як = [{"item": self.низ, "visible_line": "none"}]
        конфлікт = [{"item": self.верх, "visible_line": в} for в in ("defined_waist", "none")]
        for рядки in (як, як + конфлікт, як + конфлікт[::-1]):
            заява, = self._склад(рядки)[2]
            # Лінії не названо: питання йде стилістці, а вона про «без акценту» не чує.
            self.assertEqual(заява["значення"]["visible_line"], "not_stated")
            self.assertNotIn("для_неї", заява)
