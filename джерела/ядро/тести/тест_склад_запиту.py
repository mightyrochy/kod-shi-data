"""Повний факт у таблиці складання після підстановки з резерву."""
import json
import unittest

from ядро import записи_речей, запит, пул
from ядро.поняття import Ситуація, Запит


def _пальта(кількість):
    """Готує товари й записи одного місця, ярусу та класу палітри."""
    каталог, мітки = [], {}
    for номер in range(кількість):
        ід = f"coat-{номер:02d}"
        каталог.append({"id": ід, "слот": "верхній_шар", "фото_ід": ід, "ціна": 500})
        мітки[ід] = {"місце": "верхній_шар", "код": {"kind": "coat"}, "опис": "Black coat."}
    return каталог, мітки


def _захист_від_води(мітка):
    """Додає записану заяву крамниці про захист від води."""
    мітка["код"]["water_resistance"] = "water_repellent"
    мітка["крамниця"] = ["water_resistance"]
    мітка["свідчення"] = {"water_resistance": {"цитата": "water repellent"}}


class СкладЗапиту(unittest.TestCase):
    def test_резерв_приносить_свій_факт_і_знімає_факт_заміненої_речі(self):
        """Підставляє коротше пальто та звіряє таблицю за остаточними адресами."""
        день = Ситуація(1)
        каталог, мітки = _пальта(21)
        довге, резерв = "coat-10", "coat-12"  # сід 37: останнє з жеребу й перше поза ним
        мітки[довге]["опис"] = "Black coat. " + "A row of buttons runs down the front. " * 60
        каталог[10]["мірки_крамниці"] = {"рукав": {"value": 62, "unit": "cm", "source": "крамниця",
                                                   "name": "Довжина рукава"}}
        _захист_від_води(мітки[резерв])
        добір = пул.зібрати(день, 1, 37, записи_речей.вкласти(каталог, мітки))
        адреси = {р.ід: н for н, р in добір.записи.items()}
        зняти, узяти = адреси[довге], адреси[резерв]

        def складання(**поля):
            """Повертає запит і тіло повідомлення для стилістки."""
            з = запит.запит("складання", добір, день, {}, **поля)
            self.assertIsInstance(з, Запит)
            return з, json.loads(з.модель["messages"][0]["content"])

        початковий, тіло_жеребу = складання()
        self.assertIn(зняти, початковий.номери)
        self.assertNotIn(узяти, початковий.номери)
        self.assertIn("shop_measurements", тіло_жеребу["pool"]["cols"])
        self.assertNotIn("shop_weather", тіло_жеребу["pool"]["cols"])
        заміна = (set(початковий.номери) - {зняти}) | {узяти}
        еталон, тіло_заміни = складання(дозволені=заміна)
        # Обидві версії можуть підставити короткий рядок за цієї стелі.
        межа = еталон.розмір["messages_utf16_units"] + 1_100
        self.assertLess(межа, початковий.розмір["messages_utf16_units"])

        тісний, тіло = складання(модель={"межа_повідомлень": межа})
        self.assertCountEqual(тісний.номери, заміна)
        self.assertEqual(тісний.розмір["substitutions_for_size"], 1)
        self.assertLessEqual(тісний.розмір["messages_utf16_units"], межа)
        таблиця = тіло["pool"]
        рядки = [dict(zip(таблиця["cols"], поля, strict=True)) for поля in таблиця["rows"]]
        self.assertCountEqual([ряд["n"] for ряд in рядки], заміна)
        рядки = {ряд["n"]: ряд for ряд in рядки}
        self.assertIn("shop_weather", таблиця["cols"])
        self.assertEqual(рядки[узяти]["shop_weather"], {"water_resistance": "water_repellent"})
        self.assertIn("shop_weather", тіло["pool_keys"])
        self.assertNotIn("shop_measurements", таблиця["cols"])
        self.assertNotIn("shop_measurements", тіло["pool_keys"])
        self.assertEqual(таблиця["cols"], тіло_заміни["pool"]["cols"])
        self.assertCountEqual(таблиця["rows"], тіло_заміни["pool"]["rows"])
        self.assertEqual(тіло["pool_keys"], тіло_заміни["pool_keys"])

    def test_перша_підстановка_вміщує_всі_речі(self):
        """Зберігає 20 місць, коли друга підстановка додає колонку й перевищує межу."""
        день = Ситуація(1)
        каталог, мітки = _пальта(22)
        мітки["coat-20"]["опис"] += " A row of buttons runs down the front." * 5
        мітки["coat-01"]["опис"] += " A row of buttons runs down the front." * 2
        _захист_від_води(мітки["coat-12"])
        добір = пул.зібрати(день, 1, 37, записи_речей.вкласти(каталог, мітки))
        адреси = {р.ід: н for н, р in добір.записи.items()}

        def складання(**поля):
            """Будує звичайний запит складання з указаними обмеженнями."""
            з = запит.запит("складання", добір, день, {}, **поля)
            self.assertIsInstance(з, Запит)
            return з

        жереб = складання()
        self.assertEqual(len(жереб.номери), 20)
        self.assertEqual(set(адреси.values()) - set(жереб.номери), {адреси["coat-10"], адреси["coat-12"]})
        перша = (set(жереб.номери) - {адреси["coat-20"]}) | {адреси["coat-10"]}
        обидві = (перша - {адреси["coat-01"]}) | {адреси["coat-12"]}
        запит_першої = складання(дозволені=перша)
        запит_обох = складання(дозволені=обидві)
        self.assertCountEqual(запит_першої.номери, перша)
        self.assertCountEqual(запит_обох.номери, обидві)
        тіло_першої = json.loads(запит_першої.модель["messages"][0]["content"])
        тіло_обох = json.loads(запит_обох.модель["messages"][0]["content"])
        self.assertNotIn("shop_weather", тіло_першої["pool"]["cols"])
        self.assertIn("shop_weather", тіло_обох["pool"]["cols"])
        межа = запит_першої.розмір["messages_utf16_units"]
        self.assertLess(межа, жереб.розмір["messages_utf16_units"])
        self.assertLess(межа, запит_обох.розмір["messages_utf16_units"])

        тісний = складання(модель={"межа_повідомлень": межа})
        self.assertEqual(len(тісний.номери), 20)
        self.assertCountEqual(тісний.номери, перша)
        self.assertEqual(тісний.розмір["substitutions_for_size"], 1)
        self.assertLessEqual(тісний.розмір["messages_utf16_units"], межа)
