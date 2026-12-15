"""Повний факт у таблиці складання після підстановки з резерву."""
import json
import unittest

from ядро import записи_речей, запит, пул
from ядро.поняття import Ситуація, Запит


class СкладЗапиту(unittest.TestCase):
    def test_резерв_приносить_свій_факт_і_знімає_факт_заміненої_речі(self):
        """Підставляє коротше пальто та звіряє таблицю за остаточними адресами."""
        день = Ситуація(1)
        каталог, мітки = [], {}
        довге, резерв = "coat-10", "coat-12"  # сід 37: останнє з жеребу й перше поза ним
        for номер in range(21):
            ід = f"coat-{номер:02d}"
            каталог.append({"id": ід, "слот": "верхній_шар", "фото_ід": ід, "ціна": 500})
            мітки[ід] = {"місце": "верхній_шар", "код": {"kind": "coat"}, "опис": "Black coat."}
        мітки[довге]["опис"] = "Black coat. " + "A row of buttons runs down the front. " * 60
        мітки[довге]["код"]["shop_measurements"] = [{"what": "sleeve_length", "value": 62, "size": "M"}]
        мітки[довге]["крамниця"] = ["shop_measurements"]
        мітки[резерв]["код"]["water_resistance"] = "water_repellent"
        мітки[резерв]["крамниця"] = ["water_resistance"]
        мітки[резерв]["свідчення"] = {"water_resistance": {"цитата": "water repellent"}}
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
