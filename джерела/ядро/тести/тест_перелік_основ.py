"""Перелік основ стилістці — блоки словника без відсіву за очима й без лічби одягу (#6197, #6213)."""
import json
import unittest
from pathlib import Path

import вибір_дня as ВД
from ядро.відтінки import ВІДТІНКИ
from ядро.кольори_схеми import нейтральний_блок, нейтраль_за_назвою

_СТЕНД = Path(__file__).resolve().parents[2] / "стенд_вх.json"


def _вхід(**зміни):
    """Повертає профіль стенда з заданими змінами."""
    with _СТЕНД.open(encoding="utf-8") as файл:
        вхід = json.load(файл)
    вхід.pop("каталог", None)
    return dict(вхід, **зміни)


class ПерелікОсновБезОдягу(unittest.TestCase):
    def test_усі_блоки_по_одному_незалежно_від_кольориту(self):
        перший = ВД.перелік(_вхід())
        інший = ВД.перелік(_вхід(самозвіт={"білий": "вершковий", "нейтралі": "теплі"}, очі="#305091"))
        self.assertEqual(перший["основи"], інший["основи"])
        self.assertCountEqual((о["id"] for о in перший["основи"]), ВІДТІНКИ.keys())

    def test_усі_нейтралі_доступні_в_кожній_гамі(self):
        нейтралі = {к for к in ВІДТІНКИ if нейтральний_блок(к) or нейтраль_за_назвою(к)}
        for код, гама in ВД.ГАМИ.items():
            with self.subTest(гама=гама):
                основи = ВД.перелік(_вхід(вибір_кольору={"насиченість": гама}))["основи"]
                self.assertEqual({о["id"] for о in основи if о["neutral"]}, нейтралі)
                self.assertTrue(all(о["saturation"] == код for о in основи if not о["neutral"]))

    def test_одягу_дня_і_рангів_у_запиті_нема(self):
        звичайний = ВД.промпт(_вхід())
        з_речами = ВД.промпт(_вхід(каталог=[{"назва": "Блакитна сукня"}]))
        self.assertEqual(звичайний, з_речами)
        запит = json.loads(звичайний["промпт"])
        self.assertEqual(set(запит["bases"][0]), {"id", "families", "lightness", "saturation", "neutral"})
        self.assertTrue(all(isinstance(код, str) for код in запит["schemes"]))

    def test_тепла_нейтраль_і_чорна_не_задають_гаму(self):
        for основа in ("moderate_brown", "black"):
            with self.subTest(основа=основа):
                сира = json.dumps({"scheme": "tonal", "base": основа, "saturation": "vivid"})
                вихід = ВД.прийняти(_вхід(), сира)["вибір"]
                self.assertEqual(вихід["гама"], "насичені")
                self.assertEqual(вихід["вибір_кольору"]["база"], основа)
                self.assertEqual(вихід["вибір_кольору"]["база_тип"], "нейтраль")


if __name__ == "__main__":
    unittest.main()
