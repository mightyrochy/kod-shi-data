"""Певний носій обраної основи доходить із суду до фактів опису картки."""
import json
from unittest import TestCase

import вибір_дня
from ядро import запит, картка, палітра_дня, пул, розбір, ситуація, суд
from ядро.поняття import Вирок, НЕВІДОМО, НЕ_ПЕВНИЙ, Ситуація, СкладКартки
from ядро.тести.тест_н2 import _відповідь, _запис, _облік


def _одяг(ід, слот, вид, відтінок):
    колір = [{"shade": відтінок, "share": 1}] if відтінок else "невідомо"
    return _запис(ід, слот, мітки_речі={"місце": слот, "код": {"kind": вид, "colour": колір}})


class ПідставаОснови(TestCase):
    def setUp(self):
        день = Ситуація(1)
        вхід = {"контекст_ядра": {"case": {"occasion": "work"}, "day": {"season": "autumn"}}}
        вибір = вибір_дня.прийняти(вхід, json.dumps({
            "scheme": "tonal", "scheme_reasons": ["why_occasion"],
            "base": "black", "base_reasons": ["why_weather"],
        }))
        self.assertEqual(вибір["відхилено"], [])
        вхід = палітра_дня.з_вибором(вхід, вибір)
        риси, план = палітра_дня.портрет_і_палітра(вхід, день)
        self.день = ситуація.з_профілем(день, палітра_дня.з_рішенням(план, вибір), риси)

    def _пройти(self, колір_верху, видимість, носії, *, колір_низу="medium_gray"):
        каталог = (
            _одяг("верх", "верх", "shirt", колір_верху),
            _одяг("низ", "низ", "trousers", колір_низу),
            _одяг("пальто", "верхній_шар", "coat", "medium_gray"),
            _одяг("чоботи", "взуття", "boots", "black"),
        )
        кандидати = пул.зібрати(self.день, 1, 37, каталог)
        адреси = _облік(кандидати)
        факт_кольору = кандидати.записи[адреси["верх"]].поля["колір"]
        if колір_верху is None:
            self.assertEqual(факт_кольору.значення, НЕВІДОМО)
        elif isinstance(колір_верху, dict):
            self.assertEqual(факт_кольору.значення, НЕ_ПЕВНИЙ)
            self.assertCountEqual(факт_кольору.межі["відтінки"], колір_верху["uncertain"])
        носіння = [{"item": адреси["низ"], "visible_under_coat": "yes"}]
        if видимість is not None:
            носіння.append({"item": адреси["верх"], "visible_under_coat": видимість})
        відповідь = _відповідь(outfits=[{"id": "o1", "items": list(адреси.values()), "worn": носіння}])
        образ, = розбір.прочитати(відповідь, "складання", кандидати)
        вирок = суд.судити(образ, self.день, кандидати, {})
        self.assertIsInstance(вирок, Вирок)
        self.assertCountEqual(вирок.носії_основи, носії)
        збережений_вирок = Вирок.з_json(json.loads(json.dumps(вирок.в_json())))
        self.assertCountEqual(збережений_вирок.носії_основи, носії)

        склад = картка.зібрати(образ, збережений_вирок, None, кандидати, (), ситуація=self.день)
        self.assertIsInstance(склад, СкладКартки)
        self.assertCountEqual(склад.суд["носії_основи"], носії)
        склад = СкладКартки.з_json(json.loads(json.dumps(склад.в_json())))
        без_вироку = склад.в_json()
        без_вироку.pop("суд")
        раніше = запит.межа_картки(СкладКартки.з_json(без_вироку), self.день, записи=кандидати.записи)
        self.assertFalse(any(ф.get("part") == "base" for ф in раніше.факти.values()))
        межа = запит.межа_картки(склад, self.день, записи=кандидати.записи)
        вибори = {ф["state"]: ф for ф in межа.факти.values() if ф["state"].startswith("stylist_chose_")}
        схема = вибори["stylist_chose_scheme"]
        self.assertEqual(схема["values"]["scheme"], "tonal")
        self.assertNotIn("items", схема)
        self.assertEqual([межа.факти[н]["state"] for н in схема["because"]], ["why_occasion"])

        if носії:
            основа = вибори["stylist_chose_base"]
            self.assertEqual(основа["values"]["base"], "чорний")
            self.assertCountEqual(основа["items"], [межа.реєстр[ід] for ід in носії])
            self.assertEqual([межа.факти[н]["state"] for н in основа["because"]], ["why_weather"])
        else:
            self.assertNotIn("stylist_chose_base", вибори)
            self.assertFalse(any(ф.get("part") == "base" for ф in межа.факти.values()))

    def test_певні_носії_основи_з_адресами_і_причиною(self):
        self._пройти("black", "yes", ("верх", "низ"), колір_низу="black")
        self._пройти("black", "no", ("низ",), колір_низу="black")

    def test_схема_залишається_без_підтвердження_основи(self):
        for назва, колір, видно in (
            ("кольору нема", None, "yes"),
            ("дві можливі барви", {"uncertain": ["black", "medium_gray"]}, "yes"),
            ("річ під пальтом", "black", "no"),
            ("видимість невідома", "black", None),
            ("інша нейтраль", "medium_gray", "yes"),
        ):
            with self.subTest(сцена=назва):
                self._пройти(колір, видно, ())
