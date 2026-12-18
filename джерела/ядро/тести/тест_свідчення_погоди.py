"""Крамничні параметри, які не можна вивести з теплоти речі."""
import json
import unittest

from ядро import запит, записи_речей, пул, річ
from ядро.поняття import Ситуація, Факт


def офер(доказ, *, утеплення="none", вода="невідомо", джерела=None):
    код = {"kind": "coat", "warmth": "medium–warm", "water_protection": "not_protected",
           "shop_season": ["spring_autumn"], "insulation": утеплення, "water_resistance": вода}
    опис = "Long black wool coat."
    пальто = {"місце": "верхній_шар", "код": код, "опис": опис, "свідчення": доказ,
              "крамниця": ["shop_season", "insulation", "water_resistance"] if джерела is None else джерела}
    товар, = записи_речей.вкласти([{"id": "1", "слот": "верхній_шар", "фото_ід": "1"}], {"1": пальто})
    return json.loads(json.dumps(товар))


def кандидат(доказ, **поля):
    готовий = річ.читати(офер(доказ, **поля))
    return запит._рядок(1, готовий, {"за": None})


class Погода(unittest.TestCase):
    def test_пальто_і_дві_окремі_заяви(self):
        доказ = {"shop_season": {"параметри": [[59, "~Сезон", "осінь, весна"]]},
                 "insulation": {"параметри": [[36, "~Утеплювач", "без утеплювача"]]}}
        рядок = кандидат(доказ)
        self.assertEqual(рядок["warmth"], "medium–warm")
        self.assertEqual(рядок["description"], "Long black wool coat.")
        self.assertEqual(рядок["shop_weather"], {"season": ["spring_autumn"], "insulation": "none"})
        колонки = запит._колонки_з_фактом(запит._КОЛОНКИ, [рядок])
        self.assertIn("shop_weather", запит._ключі_пулу(колонки))
        self.assertEqual(кандидат(доказ, джерела=[])["shop_weather"], "unknown")

    def test_немає_свідчення_або_інше_значення(self):
        for доказ in ({}, {"shop_season": {"параметри": []}},
                      {"insulation": {"параметри": [[1, "Наповнювач", "пух"]], "інше_значення": "down"}},
                      {"water_resistance": {"про": "немає_заяви"}}):
            рядок = кандидат(доказ)
            self.assertNotIn("shop_weather", запит._колонки_з_фактом(запит._КОЛОНКИ, [рядок]))

    def test_захист_і_наповнювач_без_виведеного_ступеня(self):
        доказ = {"water_resistance": {"цитата": "water repellent"},
                 "insulation": {"параметри": [[12, "Наповнювач", "синтепон"]], "ступінь_за": "shop_season"}}
        утеплення = {"filling": "synthetic", "degree": "warm"}
        рядок = кандидат(доказ, утеплення=утеплення, вода="water_repellent")
        self.assertEqual(рядок["shop_weather"], {"water_resistance": "water_repellent", "filling": "synthetic"})

    def test_у_повідомленні_стилістці(self):
        доказ = {"insulation": {"параметри": [[36, "~Утеплювач", "без утеплювача"]]}}
        день = Ситуація(1, {"смуга_погоди": Факт("cold", "її_слова", "холодно")})
        товар = офер(доказ)
        товар.update(тип="пальто", фото=["https://example.org/coat.jpg"], ціна=500)
        кандидати = пул.зібрати(день, 1, 17, [товар])
        запрошення = запит.запит("складання", кандидати, день, {})
        тіло = json.loads(запрошення.модель["messages"][0]["content"])
        таблиця = тіло["pool"]
        рядок, = таблиця["rows"]
        поля = dict(zip(таблиця["cols"], рядок, strict=True))
        self.assertEqual(поля["shop_weather"], {"insulation": "none"})
        self.assertIn("shop_weather", тіло["pool_keys"])
        self.assertEqual(поля["description"], "Long black wool coat.")
        self.assertNotIn("~Утеплювач", str(рядок))


class МіркиТекстуКартки(unittest.TestCase):
    """ж-00004@vmma.com.ua: крамниця текстом картки дає довжину 120 см від плеча для S. Мірки крамниці бере код (#6588):
    модельні `shop_measurements` зі слів картки губили назву мірки, тож стилістка їх не бачить; мірка від коду йде з
    назвою крамниці й точкою, коли її каже назва."""

    def test_стилістка_не_бачить_модельних_мірок_тексту_картки(self):
        код = {"kind": "dress", "shop_measurements": [
            {"what": "garment_length", "value": 120, "size": "S", "from": "shoulder", "to": "hem",
             "method": "невідомо", "tolerance": "невідомо", "to_value": "невідомо"},
            {"what": "model_height", "value": 178, "size": "невідомо"},
            {"what": "sleeve_length", "value": 63, "size": "XS"}, {"what": "sleeve_length", "value": 64, "size": "XL"}]}
        сукня = {"місце": "сукня", "код": код, "опис": "Long black dress.", "крамниця": ["shop_measurements"]}
        товар, = записи_речей.вкласти([{"id": "1", "слот": "сукня", "фото_ід": "1"}], {"1": сукня})
        рядок = запит._рядок(1, річ.читати(json.loads(json.dumps(товар))), {"за": None})
        self.assertEqual((рядок["shop_measurements"], рядок["garment_length"]), ("unknown", "unknown"))

    def test_мірка_від_коду_йде_з_назвою_крамниці_і_точкою(self):
        мірки = {"довжина_виробу": {"value": 120, "unit": "cm", "source": "крамниця", "name": "Довжина виробу",
                                    "reference": "шийний_хребець", "uncertainty_cm": 3.0},
                 "рукав": {"value": 63, "unit": "cm", "source": "крамниця", "name": "Довжина рукава від горловини",
                           "reference": "горловина"}}
        сукня = {"місце": "сукня", "код": {"kind": "dress"}, "опис": "Long black dress."}
        товар, = записи_речей.вкласти([{"id": "1", "слот": "сукня", "фото_ід": "1", "мірки_крамниці": мірки}],
                                      {"1": сукня})
        рядок = запит._рядок(1, річ.читати(json.loads(json.dumps(товар))), {"за": None})
        self.assertEqual(рядок["garment_length"]["name"], "Довжина виробу")
        self.assertEqual(рядок["shop_measurements"], {"рукав": мірки["рукав"]})
        колонки = запит._колонки_з_фактом(запит._КОЛОНКИ, [рядок])
        self.assertIn("name", запит._ключі_пулу(колонки)["shop_measurements"])
