"""Мірки крамниці в рядку кандидата."""
import json
import unittest

from ядро import запит, записи_речей, річ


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
        self.assertEqual(рядок["shop"], "")

    def test_мірка_від_коду_йде_з_назвою_крамниці_і_точкою(self):
        мірки = {"довжина_виробу": {"value": 120, "unit": "cm", "source": "крамниця", "name": "Довжина виробу",
                                    "reference": "шийний_хребець", "uncertainty_cm": 3.0},
                 "рукав": {"value": 63, "unit": "cm", "source": "крамниця", "name": "Довжина рукава від горловини",
                           "reference": "горловина"}}
        сукня = {"місце": "сукня", "код": {"kind": "dress"}, "опис": "Long black dress."}
        товар, = записи_речей.вкласти([{"id": "1", "слот": "сукня", "фото_ід": "1", "мірки_крамниці": мірки}],
                                      {"1": сукня})
        рядок = запит._рядок(1, річ.читати(json.loads(json.dumps(товар))), {"за": None})
        self.assertEqual(рядок["shop"], "garment length 120 ±3 cm; "
                                        "sleeve length from the neckline 63 cm")

    def test_назва_крамниці_яку_переклад_не_знає_не_йде_а_мірка_лишається(self):
        мірки = {"ширина": {"value": 26, "unit": "cm", "source": "крамниця", "name": "Ширина лоскута"},
                 "посадка_пояса": {"value": "висока", "unit": "class", "source": "крамниця"},
                 "таблиця_мірок": {"source": "крамниця", "джерело": "таблиця",
                                   "columns": [["Розмір", "size"], ["Груди, см (A)", "cm"], ["Мірка лоскута", "cm"]],
                                   "rows": [["S", 88, 30]]}}
        товар, = записи_речей.вкласти([{"id": "1", "слот": "сукня", "фото_ід": "1", "мірки_крамниці": мірки}],
                                      {"1": {"місце": "сукня", "код": {"kind": "dress"}, "опис": "Long black dress."}})
        річ_ = річ.читати(json.loads(json.dumps(товар)))
        self.assertEqual(запит._слова_крамниці(річ_), "width 26 cm; waist rise high")
        опис = запит.мірки_для_опису(річ_)
        self.assertEqual(опис["size_chart"], {"source": "shop", "rows": [["S", 88, 30]],
                                              "columns": [["size", "size"], ["bust (A)", "cm"], ["Мірка лоскута", "cm"]]})
        self.assertEqual(опис["shop_measurements"]["width"], {"value": 26, "unit": "cm", "source": "shop"})
