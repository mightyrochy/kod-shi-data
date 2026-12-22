"""Тема 11: факти будови з каталогу записів проходять у заяви величини."""

import unittest

from ядро import величини
from ядро.поняття import Факт, Ситуація
from ядро.тести.величини_спільне import _одяг


class НосінняВерхньогоШару(unittest.TestCase):
    def test_пояс_і_капюшон_записаних_речей(self):
        жилет = _одяг("ж-04643@wearme.ua", "верхній_шар", kind="vest", hood="detachable",
                      front_closure="single_breasted", extras=[{"what": "pouch", "detachable": "no"}])
        пальто = _одяг("ж-04759@feelyou.com.ua", "верхній_шар", kind="coat", hood="none",
                       front_closure="double_breasted", extras=[{"what": "belt", "detachable": "yes"}])
        куртка = _одяг("ж-02759@sunwin-store.com", "верхній_шар", kind="jacket", hood="none",
                       front_closure="double_breasted", extras=[{"what": "belt", "detachable": "no"}])
        речі = [жилет, пальто, куртка]
        адреси = {р.ід: str(i) for i, р in enumerate(речі, 1)}
        for смуга, відкрити in (("cool", True), ("frost", False)):
            with self.subTest(смуга=смуга):
                день = Ситуація(1, {"смуга_погоди": Факт(смуга, "її_слова", смуга)})
                заяви = {код: (н, дані["факти"]) for _, код, н, дані in величини.заяви(адреси, день, речі)}
                self.assertEqual(заяви["detachable_hood_configuration_axis"], (("1",), {}))
                self.assertEqual(заяви.get("double_breasted_outer_can_be_worn_open"),
                                 (("2",), {"belt": "detachable"}) if відкрити else None)
