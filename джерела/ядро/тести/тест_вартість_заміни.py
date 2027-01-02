"""#7861. Справжній запит кнопки до стилістки, без моделі."""
import json
from dataclasses import replace
from unittest import TestCase

from .тест_заміна_на_інший_вид import _заміна, _образ, _рядок, _тіло


class Вартість(TestCase):
    def test_ціна_заміни_і_всього_образу(self):
        from .. import руки
        from ..поняття import Факт
        from .тест_не_ця_з_причиною import МОДЕЛЬ

        каталог = [dict(_рядок("dress-1", "сукня", "dress"), ціна=3188),
                   dict(_рядок("shoes-1", "взуття", "shoes"), ціна=450),
                   dict(_рядок("shoes-2", "взуття", "shoes"), ціна=1920)]
        образ, початок, _, номери = _образ(("dress-1", "shoes-1"), каталог)
        for текст in ("He has up to 3200 UAH to spend.", "His budget is 3200 hryvnias."):
            слова = "Маю до 3200 грн"
            опис = Факт(({"текст": текст, "про": "outfit_budget", "грн": 3200, "уривок": слова},), "вивела", (слова,))
            день = replace(початок, сказала=dict(початок.сказала, опис_дня=опис))
            хід = руки.заміна(образ, день, 37, каталог, {}, МОДЕЛЬ, [], "shoes-1", ())
            next(хід)
            тіло = _тіло(хід.send({"текст": json.dumps({"item": номери["shoes-2"]})}))
            self.assertEqual([ф["value"] for ф in тіло["facts"].values() if ф.get("field") == "outfit_cost_uah"],
                             [{"limit": 3200, "total": 5108, "over": 1908}])

    def test_вибір_взуття(self):
        for скільки in (20, 2, 0):
            with self.subTest(скільки=скільки):
                каталог = [_рядок("d", "сукня", "dress"), *[
                    dict(_рядок(f"s-{і}", "взуття", "shoes"), ціна=(і or 123) * 100) for і in range(скільки + 1)]]
                з, хід, номери = _заміна(("d", "s-0"), "s-0", None, каталог)
                if not скільки:
                    self.assertIsNone(хід)
                    self.assertEqual(з.вид, "заміни_нема")
                    continue
                тіло = _тіло(з)
                в = тіло["candidates"]
                ряд = [р[в["cols"].index("n")] for р in в["rows"]]
                self.assertEqual(len(ряд), min(8, скільки))
                self.assertEqual(len(set(ряд)), len(ряд))
                self.assertIn(номери["s-1"], ряд)
                self.assertNotIn(номери["s-0"], ряд)
                self.assertIn("budget", " ".join(тіло["task"]["rules"]))

    def test_пояснення_отримує_ціну_лише_вибраної_речі(self):
        from .. import руки
        from .тест_не_ця_з_причиною import МОДЕЛЬ
        from ..поняття import Факт

        каталог = [_рядок("dress-1", "сукня", "dress"),
                   dict(_рядок("shoes-1", "взуття", "shoes"), ціна=450),
                   dict(_рядок("shoes-2", "взуття", "shoes"), ціна=750)]
        образ, звичайний, _, номери = _образ(("dress-1", "shoes-1"), каталог)
        for слова in ("на взуття до 500 гривень", "хочу на прогулянку"):
            опис_дня = Факт(({"текст": слова, "про": "other", "уривок": слова},), "вивела", (слова,))
            день = replace(звичайний, сказала=dict(звичайний.сказала, опис_дня=опис_дня))
            хід = руки.заміна(образ, день, 37, каталог, {}, МОДЕЛЬ, [], "shoes-1", ())
            вибір = _тіло(next(хід))
            опис = _тіло(хід.send({"текст": json.dumps({"item": номери["shoes-2"]})}))
            self.assertIn(слова, json.dumps(опис["facts"], ensure_ascii=False))
            self.assertEqual([ф["replacement_price_uah"] for ф in опис["facts"].values()
                              if "replacement_price_uah" in ф], [750])
            self.assertIn("не назвала", " ".join(опис["task"]["rules"]))
            self.assertNotIn("explain the overrun", " ".join(вибір["task"]["rules"]))

        точна = руки.заміна(образ, день, 37, каталог, {}, МОДЕЛЬ, [], "shoes-1", (), нове={"id": "shoes-2"})
        запит = next(точна)
        self.assertEqual(запит.вид, "опис")
        self.assertNotIn("replacement_price_uah", запит.модель["messages"][0]["content"])

    def test_пояснення_пари_має_обидві_ціни(self):
        каталог = [dict(_рядок(ід, слот, вид), ціна=ціна) for ід, слот, вид, ціна in (
            ("dress-1", "сукня", "dress", 1800), ("shoes-1", "взуття", "shoes", 900),
            ("jacket-1", "верхній_шар", "jacket", 600), ("shirt-1", "верх", "shirt", 320),
            ("trousers-1", "низ", "trousers", 970))]
        _, хід, номери = _заміна(("dress-1", "shoes-1", "jacket-1"), "dress-1", "низ", каталог)
        вибір = {"item": номери["trousers-1"], "also": номери["shirt-1"]}
        опис = _тіло(хід.send({"текст": json.dumps(вибір)}))
        self.assertCountEqual([ф["replacement_price_uah"] for ф in опис["facts"].values()
                               if "replacement_price_uah" in ф], [320, 970])

    def test_мінімум_суми(self):
        каталог = [_рядок("d", "сукня", "dress"), _рядок("s", "взуття", "shoes"), _рядок("j", "верхній_шар", "jacket")]
        for слот, вид in (("верх", "shirt"), ("низ", "trousers")):
            каталог.extend(dict(_рядок(f"{вид}-{і}", слот, вид), ціна=і*100) for і in range(1, 13))
        з, _, номери = _заміна(("d", "s", "j"), "d", "низ", каталог)
        пари = _тіло(з)["completing"]["fits"]
        self.assertEqual(len(пари), 8)
        self.assertIn(номери["shirt-1"], пари[номери["trousers-1"]])

    def test_відмова_наявність_ціна_й_невідоме(self):
        from types import SimpleNamespace
        from ..зміна_образу import _для_кнопки

        записи = {н: SimpleNamespace(ціна=ціна) for н, ціна in enumerate([None, 50, 40, 30, 10, 20])}
        ряд = [0, 1, 2, 3, 4, 5]
        вибір, дешева = _для_кнопки(ряд, None, lambda н: н != 3, записи, {4: 1}, {5})
        self.assertEqual(вибір, (0, 1, 2, 4))
        self.assertEqual(дешева, 2)
        вибір, дешева = _для_кнопки(ряд, None, lambda н: н == 5, записи, {}, {5})
        self.assertEqual((вибір, дешева), ((5,), 5))
        self.assertEqual(_для_кнопки(ряд, None, lambda н: н == 0, записи, {}, set()), ((0,), None))

    def test_сума_лише_сумісної_пари(self):
        from types import SimpleNamespace
        from ..зміна_образу import _для_кнопки

        записи = {н: SimpleNamespace(ціна=ціна) for н, ціна in enumerate([10, 20, 15, 100, 30, 5])}
        пари, дешева = _для_кнопки([0, 1, 2], [3, 4, 5], lambda а, б: а + 3 == б, записи, {}, {5})
        self.assertEqual(пари, {0: (3,), 1: (4,)})
        self.assertEqual(дешева, 1)

    def test_одна_стеля_для_ціни_жеребу_й_запасу(self):
        from types import SimpleNamespace
        from ..зміна_образу import _для_кнопки

        перші, другі = range(100), range(100, 170)
        записи = {н: SimpleNamespace(ціна=200 - н) for н in (*перші, *другі)}
        for допустити in (None, 98, 99):
            спроби = []

            def годиться(а, б):
                спроби.append((а, б))
                return а == допустити

            пари, дешева = _для_кнопки(перші, другі, годиться, записи, {}, {99})
            self.assertLessEqual(len(спроби), len(перші) + len(другі))
            self.assertEqual(len(спроби), len(set(спроби)))
            self.assertEqual(дешева, допустити)
            if допустити is not None:
                self.assertIn(169, пари[допустити])
                self.assertLessEqual(len(пари[допустити]), 3)

    def test_ціна_не_вичерпує_примірки_для_жеребу(self):
        from types import SimpleNamespace
        from ..зміна_образу import _для_кнопки

        записи = {н: SimpleNamespace(ціна=100 - н) for н in range(60)}
        пари, дешева = _для_кнопки(range(30), range(30, 60), lambda а, б: а < 8, записи, {}, set())
        self.assertEqual(len(пари), 8)
        self.assertEqual(дешева, 7)
        self.assertTrue(all(1 <= len(верх) <= 3 for верх in пари.values()))

class СумаДня(TestCase):
    def test_зняти_суму_з_опису_дня(self):
        from ..кошти import порівняти, межі
        from .тест_зміна_дня import вона
        from .ситуації import прогнати, _в

        слова = "Маю до 3200 грн"
        запис = {"about": "outfit_budget", "text": "He has up to 3200 UAH to spend.", "quote": слова, "limit_uah": 3200}
        день, збій, _ = прогнати(вона(слова), [{"текст": _в(story=[запис])}])
        self.assertIsNone(збій)
        self.assertEqual(порівняти(межі(день).get("outfit"), 3188), {"limit": 3200, "total": 3188, "over": 0})
        день, збій, _ = прогнати(вона(слова, "Межі більше немає"), [{"текст": _в(story_ended=[1])}], день)
        self.assertIsNone(збій)
        self.assertIsNone(порівняти(межі(день).get("outfit"), 5108))

    def test_спільна_межа_й_окрема_на_взуття(self):
        from .. import кошти, розбір, суд, руки, запит
        from .тест_зміна_дня import вона
        from .ситуації import прогнати, _в

        запис = {"about": "outfit_budget", "text": "Shoes up to 700 UAH.", "quote": "Взуття до 700 грн",
                 "limit_uah": 700, "limit_slot": "shoes"}
        день, збій, _ = прогнати(вона(запис["quote"]), [{"текст": _в(story=[запис])}])
        self.assertIsNone(збій)
        межі = кошти.межі(день)
        self.assertEqual(межі, {"shoes": 700})
        self.assertEqual(кошти.для_пошуку(день, {"record": {"kind": ["loafers"]}})["max_price"], 700)
        self.assertNotIn("max_price", кошти.для_пошуку(день, {"record": {"kind": ["dress"]}}))
        каталог = [dict(_рядок("d", "сукня", "dress"), ціна=1200),
                   *(dict(_рядок(ід, "взуття", "shoes"), ціна=ц)
                     for ід, ц in (("s", 1600), ("a", 680), ("b", 400), ("c", 900)))]
        о, порожній, п, н = _образ(("d", "s"), каталог)
        self.assertEqual(запит._випадок(день)["limits_uah"], межі)
        self.assertNotIn("limits_uah", запит._випадок(порожній))
        ряд = tuple({"н": н[к]} for к in "abc")
        self.assertEqual(кошти.на_заміну(день, о, п, н["s"], ряд), ряд[:2])
        self.assertIs(кошти.на_заміну(порожній, о, п, н["s"], ряд), ряд)
        образи = [розбір.замінити(о, п, н["s"], н[к], к) for к in "abc"]
        self.assertEqual(кошти.кращі({"outfit": 1900}, образи, п), tuple(образи[:2]))
        self.assertEqual(кошти.кращі({"outfit": 1300}, образи, п), (образи[1],))

        день = replace(день, версія=о.версія_ситуації)

        def звірити(образ):
            return суд.судити(образ, день, п, {}, каталог=каталог)

        вироки = {о.ід: звірити(о)}
        новий = кошти.за_межею(межі, о, п, вироки, звірити)
        self.assertEqual(кошти.понад(межі, кошти.покупки(новий, п)), 0)
        self.assertEqual(руки._прийнятий_ремонт(новий, о, вироки, [], 1, день, п, {}, (), каталог).ід, новий.ід)
