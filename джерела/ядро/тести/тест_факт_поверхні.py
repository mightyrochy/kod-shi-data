"""Кількість блискучих поверхонь не потребує виправдання (ж7, 14.12, хмара 3)."""
from dataclasses import replace
from unittest import TestCase

from ядро import запит, картка, пул, розбір, суд
from ядро.поняття import Збій, Ситуація
from ядро.тести.записи_проб import місце_слота, рядок_запису
from ядро.тести.тест_н2 import _збір


class ВідВиміруДоТексту(TestCase):
    def setUp(self):
        self.день = Ситуація(1)
        рядки = [рядок_запису(ід, f"place {місце_слота(слот)} | shine amount {блиск}")
                 for ід, слот, блиск in (("a", "верх", "faint"), ("b", "низ", "faint"),
                                         ("c", "сумка", "shiny"), ("d", "взуття", "shiny"))]
        self.пул = пул.зібрати(self.день, 1, 37, рядки)
        self.образ, = розбір.прочитати(_збір(self.пул, "a", "b", "c", "d"), "складання", self.пул)
        self.вирок = суд.судити(self.образ, self.день, self.пул, {})
        self.вироки = {self.образ.ід: self.вирок}
        заяви = {з.код: з.ід for з in self.вирок.заяви}
        self.число = заяви["outfit_shine_surfaces"]
        self.тло = заяви["outfit_lustre_backgrounds_several"]

    def test_можна_прийняти_зауваження_про_тло_окремо_від_числа(self):
        з = запит.запит("вибір", self.пул, self.день, {}, образи=(self.образ,), вироки=self.вироки)
        поля = з.модель["response_format"]["json_schema"]["schema"]["properties"]
        можна = поля["accept"]["items"]["properties"]["finding"]["enum"]
        self.assertIn(self.тло, можна)
        self.assertNotIn(self.число, можна)
        self.assertEqual(self.вирок.чекліст["excess.shine_budget"], {"стан": "суджено", "результат": 1})

    def test_чуже_порівняння_не_стає_підставою_картки(self):
        старе = [{"finding": self.число, "why": "An unverified comparison."},
                 {"finding": self.тло, "why": "A deliberate echo."}]

        def вибір(відповідь):
            return суд.вибір({"chosen": self.образ.номер, "accept": відповідь}, (self.образ,), self.вироки, 1)

        self.assertEqual(вибір(старе).прийнято, (старе[1],))
        self.assertIsInstance(вибір([{"finding": "інший склад", "why": "X"}]), Збій)
        # Повтор давнього вибору і deliberate зі складання не обходять цю межу.
        образ = replace(self.образ, свідомі=({"заява": self.число, "чому_en": старе[0]["why"]},))
        показ = картка.зібрати(образ, self.вирок, None, self.пул, (), старе, ситуація=self.день)
        межа = запит.межа_картки(показ, self.день, записи=self.пул.записи)
        # лічильник блиску слів для картки не має (#6778)
        self.assertNotIn(self.число, межа.реєстр)
        self.assertNotIn(старе[0]["why"], str(межа.факти))
        # тло блиску слів для картки теж не має, тож і згода стилістки про нього на картку не йде (#6778)
        self.assertNotIn(старе[1]["why"], str(межа.факти))
