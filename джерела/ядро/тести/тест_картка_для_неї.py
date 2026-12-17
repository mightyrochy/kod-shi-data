"""Запит картки каже, чому ці речі для неї, а не переказує запис речі (#6352). Без моделі, на записаному вході."""
import json
from pathlib import Path
from unittest import TestCase

from ядро import картка, пул, розбір, суд, запит
from ядро import ситуація
from ядро.поняття import Факт, Збій
from ядро.тести import ситуації
from ядро.тести.тест_н2 import _запис, _збір

_ФІКСТУРИ = Path(__file__).with_name("фікстури")


def _вхід(назва):
    return json.loads((_ФІКСТУРИ / назва).read_text(encoding="utf-8"))


def _рядок(запис):
    return _запис(запис["id"], запис["слот"], тип=запис["тип"], назва=запис["назва"],
                  фото=запис["фото"], мітки_речі=запис["запис"])


class КарткаДляНеї(TestCase):
    """Рука 1 ж2_похорон_срібло: сукня з вовни, пояс, човники, сережки; її слова — «прикраси хочу срібні»."""

    @classmethod
    def setUpClass(cls):
        обмін = _вхід("розмова_ж2_похорон_срібло-sonnet-1012.json")
        репліки = [{"хто": "вона", "текст": р["text"]} for р in обмін["conversation"]]
        cls.день, збій, _ = ситуації.прогнати(репліки, [{"текст": обмін["відповідь"]}])
        assert збій is None
        вхід = _вхід("метал_прохання_ж2.json")
        cls.речі = [_рядок(р) for р in вхід["речі"]]
        cls.срібні = _рядок(вхід["срібні"])

    def _межа(self, день=None, склад=None, **ключі):
        день = день or self.день
        рядки = склад or [*self.речі[:3], self.срібні]
        добір = пул.зібрати(день, 1, 37, рядки)
        образи = розбір.прочитати(_збір(добір, *(р["id"] for р in рядки)), "складання", добір)
        self.assertNotIsInstance(образи, Збій)
        образ, = образи
        вирок = суд.судити(образ, день, добір, {})
        self.assertNotIsInstance(вирок, Збій)
        показ = картка.зібрати(образ, вирок, None, добір, (), ситуація=день)
        межа = запит.межа_картки(показ, день, записи=добір.записи, укладка=образ.носіння, **ключі)
        return показ, межа

    def _речі_запиту(self, межа):
        return [ф for ф in межа.факти.values() if ф["state"] == "item"]

    def test_її_прохання_обовязковий_факт_із_речами_що_його_закривають(self):
        _, межа = self._межа()
        (н, факт), = [(н, ф) for н, ф in межа.факти.items() if ф["state"] == "her_request"]
        self.assertEqual(факт["quote"], "прикраси хочу срібні")
        (річ_,) = факт["items"]
        self.assertEqual(межа.факти[річ_]["label"], "сережки-гвоздики")
        self.assertIn(н, межа.мусить_у_тексті)
        self.assertIn(н, межа.обовʼязкові())
        # у known її прохання кодами не йде
        self.assertNotIn("бажання", {ф.get("field") for ф in межа.факти.values()})
        self.assertNotIn("metal_tone", json.dumps(межа.факти))

    def test_прохання_без_речей_складу_лишається_фактом_без_речей(self):
        _, межа = self._межа(склад=self.речі[:3])
        (н, факт), = [(н, ф) for н, ф in межа.факти.items() if ф["state"] == "her_request"]
        self.assertEqual((факт["quote"], факт.get("items", [])), ("прикраси хочу срібні", []))
        self.assertIn(н, межа.обовʼязкові())

    def test_її_ситуація_її_словами_а_не_кодами(self):
        _, межа = self._межа()
        поля = {ф.get("field") for ф in межа.факти.values()}
        for службове in ("роль", "етапи", "день_тижня", "опис_дня", "бажання"):
            self.assertNotIn(службове, поля)
        self.assertIn("подія", поля)
        self.assertNotIn("mourner_close", json.dumps(межа.факти, ensure_ascii=False))
        self.assertNotIn("thursday", json.dumps(межа.факти, ensure_ascii=False))

    def test_опису_речі_нема_будови_спадання_і_сантиметрів_крамниці(self):
        _, межа = self._межа()
        речі = self._речі_запиту(межа)
        self.assertEqual(len(речі), 4)
        for ф in речі:
            for поле in ("structure", "drape", "shop_measurements", "size_chart", "garment_length"):
                self.assertNotIn(поле, ф, (ф["label"], поле))
        # висота підбора лишається
        self.assertEqual([ф["heel"] for ф in речі if "heel" in ф], [10.0])
        правила = " ".join(запит.договір_картки(межа, "uk")["rules"])
        self.assertNotIn("structure", правила)
        self.assertNotIn("drape", правила)
        self.assertNotIn("Знання", правила)

    def test_тканина_й_тепло_лише_коли_в_дні_є_погода(self):
        ознаки = ("fabric_type", "fiber", "material", "warmth", "sole", "insulation", "fabric_season")
        _, межа = self._межа()
        for ф in self._речі_запиту(межа):
            self.assertEqual([о for о in ознаки if о in ф], [], ф["label"])
        правила = " ".join(запит.договір_картки(межа, "uk")["rules"])
        self.assertNotIn("під погоду її дня", правила)
        день = ситуація.скласти(1, {**{п: Факт(з["значення"], "її_слова", з["уривок"])
                                      for п, з in self.день.в_json()["сказала"].items()
                                      if п in ("подія",) and isinstance(з, dict)},
                                     "смуга_погоди": Факт("cold", "форма")}, None)
        _, межа = self._межа(день)
        є = {о for ф in self._речі_запиту(межа) for о in ознаки if о in ф}
        self.assertTrue({"fiber", "material", "warmth"} <= є, є)
        for ф in self._речі_запиту(межа):
            self.assertNotIsInstance(ф.get("warmth"), dict)
        правила = запит.договір_картки(межа, "uk")["rules"]
        одне, = [п for п in правила if "під погоду її дня" in п]
        self.assertIn("Одне речення в text", одне)
        self.assertEqual(sum("під погоду її дня" in п for п in правила), 1)

    def test_назва_на_картці_та_сама_що_label_у_запиті(self):
        показ, межа = self._межа()
        label = {ф["label"] for ф in self._речі_запиту(межа)}
        self.assertEqual({р["назва"] for р in показ.речі}, label)

    def test_ціль_силуету_обовязкова_і_без_обовязкового_речення_про_крій(self):
        день = ситуація.скласти(1, {
            "подія": Факт("work", "її_слова", "робота"),
            "мета": Факт("conceal", "її_слова", "хочу приховати живіт"),
            "мета_зони": Факт(("belly",), "її_слова", ("живіт",)),
            "мета_важливо": Факт(("comfort",), "форма")}, None)
        _, межа = self._межа(день, профіль_силуету={})
        ціль = [н for н, ф in межа.факти.items() if ф.get("field") == "silhouette_goal"]
        self.assertTrue(ціль)
        self.assertTrue(set(ціль) <= set(межа.мусить_у_тексті))
        правила = " ".join(запит.договір_картки(межа, "uk")["rules"])
        self.assertNotIn("окреме речення про видиму форму", правила)
        self.assertNotIn("silhouette_missing", правила)
