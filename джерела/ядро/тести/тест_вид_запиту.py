"""Договір виду названого доповнення на запиті й відповіді складання."""
import json
import unittest

from ядро import запит, пул, розбір, види_доповнень
from ядро.тести.ситуації import ситуація


class ВидДоповнення(unittest.TestCase):
    def setUp(self):
        """Готує день і малий пул для запиту складання без моделі."""
        self.день = ситуація("ж3")
        каталог = [
            {"id": "dress", "слот": "сукня", "тип": "сукня", "назва": "Сукня"},
            {"id": "shoes", "слот": "взуття", "тип": "туфлі", "назва": "Туфлі"},
        ]
        self.пул = пул.зібрати(self.день, 1, 37, каталог)
        self.запит = запит.запит("складання", self.пул, self.день, {})

    def test_складання_отримує_допустимі_коди_виду(self):
        """Однакові коди отримують модель через текст і локальний декодер через схему."""
        модель = self.запит.модель
        тіло = json.loads(модель["messages"][0]["content"])
        схема = модель["response_format"]["json_schema"]["schema"]
        рядок = схема["properties"]["outfits"]["items"]["properties"]
        поля = рядок["additions"]["items"]["properties"]
        коди = [*види_доповнень.КОДИ, "other"]
        self.assertEqual(поля["kind"]["enum"], коди)
        self.assertEqual(тіло["addition_kinds"], коди)
        for код in ("chain", "beads"):
            self.assertNotIn(код, коди)
            self.assertIn(f"necklace.{код}", коди)
            self.assertIn(f"bracelet.{код}", коди)
        self.assertNotIn("enum", поля["name"])
        обіцянка = тіло["answer_schema"]["properties"]["outfits"]["items"]["properties"]["additions"]
        self.assertEqual(обіцянка["items"]["properties"]["must_match"], поля["must_match"])

    def test_відповідь_із_кодом_і_записана_з_назвою(self):
        """Приймає код із підкресленням, резервний код і назву зі старого запису."""
        доповнення = [{"name": "Сумка на пояс", "kind": "belt_bag"},
                      {"name": "Парасоля", "kind": "other"},
                      {"name": "Вовняний шарф", "kind": "шарф"}]
        текст = json.dumps({"version": "1", "outfits": [
            {"id": "o1", "items": self.запит.номери, "additions": доповнення}
        ]}, ensure_ascii=False)
        образ, = розбір.прочитати({"текст": текст}, "складання", self.пул)
        self.assertEqual(образ.запити_доповнень, tuple(доповнення))

    def test_вимоги_проходять_від_схеми_через_примірку_до_запиту_ремонту(self):
        """До суду доходять лише товари потрібного виду з доведеними обов’язковими ознаками."""
        from ядро import додатки
        from ядро.поняття import Ситуація
        from ядро.тести.тест_н2 import _запис, _збір

        def товар(ід, тон="dark_brown", матеріал="leather", тепло="warm"):
            код = {"kind": "gloves", "material": матеріал, "colour": [{"shade": тон, "share": 1}]}
            if тепло:
                код["warmth"] = тепло
            return _запис(ід, "рукавички", мітки_речі={"місце": "рукавички", "код": код},
                          url="https://example.org/" + ід)

        каталог = [_запис("с", "сукня"), _запис("в", "взуття"), товар("разом"), товар("тон", тон="light_gray"),
                   товар("інше", матеріал="textile"), товар("невідоме", тепло=None), товар("межі", тепло="medium–warm")]
        добір = пул.зібрати(Ситуація(1), 1, 37, каталог)
        вимоги = {"colour_family": "brown", "material": "leather", "warmth": "warm"}
        відповідь = _збір(добір, "с", "в")
        тіло = json.loads(відповідь["текст"])
        тіло["outfits"][0]["additions"] = [{"kind": "gloves", "name": "рукавиці", "must_match": вимоги}]
        образ, = розбір.прочитати({"текст": json.dumps(тіло, ensure_ascii=False)}, "складання", добір)

        def приміряти(вид, кандидати):
            self.assertEqual(вид, "gloves")
            self.assertEqual([р.ід for р in кандидати.values()], ["разом"])
            return tuple(кандидати)

        групи = додатки.для_образу(добір, образ.запити_доповнень, (), пул.рядки_за_ід(каталог), приміряти,
                                   номер_образу=образ.номер)
        група, = json.loads(json.dumps(додатки.для_ремонту(групи)))
        self.assertEqual((група["id"], група["status"]), ("a1", "offered"))
        self.assertEqual(група["must_match"], вимоги)
        self.assertEqual(група["options"][0]["warmth"], "warm")
        self.assertEqual(група["options"][0]["colour"], "dark_brown")
        відсіяна, = додатки.для_образу(добір, образ.запити_доповнень, ("разом",),
                                      пул.рядки_за_ід(каталог), приміряти, номер_образу=образ.номер)
        self.assertEqual((відсіяна.номер, відсіяна.назване, відсіяна.стан, відсіяна.товари),
                         ("a1", образ.запити_доповнень[0], "no_pool_match", ()))

    def test_обовязкову_ознаку_не_можна_мовчки_пропустити(self):
        """Хибне поле поряд зі справним не послаблює умову до одного відомого поля."""
        from ядро.поняття import Збій
        for хибне in ({"color_family": "brown"}, {"warmth": "unknown"}):
            addition = {"kind": "gloves", "name": "рукавиці", "must_match": {"material": "leather", **хибне}}
            текст = json.dumps({"outfits": [{"id": "o1", "items": self.запит.номери, "additions": [addition]}]})
            в = розбір.прочитати({"текст": текст}, "складання", self.пул)
            self.assertIsInstance(в, Збій)
            self.assertIn("must_match", str(в))

    def test_тепло_без_шкали_за_утепленням(self):
        """Те, що стилістка читає як відоме утеплення, можна запитати в доповненні."""
        from ядро.тести.величини_спільне import _одяг
        for ступінь, підходить in (("warm", True), ("light", False), ("none", False)):
            пара = _одяг("ч", "взуття", kind="boots", insulation={"degree": ступінь})
            self.assertEqual(види_доповнень.відповідає(пара, {"warmth": "warm"}), підходить)


    def test_різні_названі_види_на_однаковій_адресі_мають_різні_входи_суду(self):
        from ядро import суд

        рядки = [{"id": н, "items": self.запит.номери, "additions": [{"name": ім, "kind": код}]}
                 for н, ім, код in (("o1", "Сережки", "drops"), ("o2", "Шапка", "beanie"))]
        перший, другий = розбір.прочитати({"текст": json.dumps({"outfits": рядки})}, "складання", self.пул)
        self.assertEqual(перший.додатки[0]["н"], другий.додатки[0]["н"])
        self.assertNotEqual(суд.вхід_складу(перший), суд.вхід_складу(другий))

    def test_непевний_вид_без_місця_не_зникає_мовчки(self):
        from ядро.поняття import Збій

        for вид in ("chain", "no_such_kind"):
            з = {"id": "o1", "items": self.запит.номери, "additions": [{"name": "Прикраса", "kind": вид}]}
            результат = розбір.прочитати({"текст": json.dumps({"outfits": [з]})}, "складання", self.пул)
            self.assertIsInstance(результат, Збій)
