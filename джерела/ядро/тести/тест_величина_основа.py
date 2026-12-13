"""K-COL-03 (тема 4: «Check whether the outfit carries the chosen colour families on the required surfaces»): основа
палітри, яку обрали вона чи стилістка, мусить бути хоч на одній великій речі образу (прогін 13.12-4: картка
називала основу, якої в образі не було)."""
import unittest
from types import SimpleNamespace

from ядро.величини import основа
from ядро.річ import читати
from ядро.тести.тест_н2 import _запис, _колір_запису

_ЗЕЛЕНА = "#3f8a3a"


def _річ(ід, слот, lab, вид):
    return читати(_запис(ід, слот, мітки_речі=_колір_запису(слот, lab, kind=вид)))


def _день(hex_=_ЗЕЛЕНА):
    return SimpleNamespace(ситуація=SimpleNamespace(план_палітри={"основа": {"hex": hex_}} if hex_ else {}))


class ОсноваНаВеликихРечах(unittest.TestCase):
    коричневий = _річ("коричневий", "верх", (40, 30, 20), "sweater")
    сірі = _річ("сірі", "низ", (55, 0, 0), "trousers")
    зелені = _річ("зелені", "низ", (50, -40, 30), "trousers")
    зелена_сумка = _річ("сумка", "сумка", (50, -40, 30), "bag")

    def test_основи_нема_на_жодній_великій_речі(self):
        заява, = основа.причини([self.коричневий, self.сірі], _день())[0]
        self.assertEqual(заява[:3], ("palette_base_missing_on_big_items", {"base": "green"}, ("коричневий", "сірі")))
        # аксесуар основи великої поверхні не замінює
        self.assertTrue(основа.причини([self.коричневий, self.сірі, self.зелена_сумка], _день())[0])

    def test_основа_на_великій_речі_чи_без_обраної_основи_мовчить(self):
        self.assertEqual(основа.причини([self.коричневий, self.зелені], _день())[0], ())
        self.assertEqual(основа.причини([self.коричневий, self.сірі], _день(None))[0], ())
        # річ без запису в образі — невідомо, а не заява
        self.assertEqual(основа.причини([self.коричневий, self.сірі], _день(), поза_каталогом=1),
                         ((), frozenset({"palette_base_missing_on_big_items"})))


if __name__ == "__main__":
    unittest.main()
