"""Положення корпусу групи «розмова й картка» (#7295): що з її слів і речей доходить стилістці й що каже пояснення."""
import json
import unittest
from types import SimpleNamespace

from ядро import запит, картка, під_день, річ, річ_гардероба, розбір, слова_правил, ситуація
from ядро.поняття import Вирок, Образ, Пул, Ситуація, Факт
from ядро.тести.записи_проб import збережений, рядок_запису
from ядро.тести.ситуації import _в, прогнати
from помада import СХОДИНКИ

ДАТА = "2026-12-22"
СУКНЯ = "place dress | kind dress | hem knee | fit top fitted; waist fitted; hips fitted"
ПАЛЬТО = "place outer layer | kind coat | hem below calf | fit top straight; waist straight; hips straight"
ЧОБОТИ = "place shoes | kind knee boots"


def _день(**факти):
    return Ситуація(1, {п: в if isinstance(в, Факт) else Факт(в, "її_слова", "слово") for п, в in факти.items()}, {})


class МакіяжСлів(unittest.TestCase):
    """R-MUA-04, т6 §3.8: «губи червоні» з розмови — те саме значення, що й плитка."""

    def _сказала(self, значення, слова):
        с, збій, _ = прогнати([{"хто": "вона", "текст": слова}],
                              [{"текст": _в({"makeup": {"value": значення, "quote": слова}})}], None, ДАТА)
        self.assertIsNone(збій)
        return с.сказала["макіяж"]

    def test_губи_стають_точкою_сходинки(self):
        точка = next(т for назва, _, т, _ in СХОДИНКИ if назва == "класична червона")
        факт = self._сказала({"level": "noticeable", "lips": "classic red"}, "губи будуть червоні")
        self.assertEqual((факт.значення, факт.джерело), ({"рівень": "noticeable", "губи": точка}, "її_слова"))

    def test_рівень_без_кольору_губ(self):
        self.assertEqual(self._сказала({"level": "nude", "lips": None}, "ледь помітний").значення, {"рівень": "nude"})

    def test_кожна_назва_схеми_є_серед_сходинок(self):
        назви = {назва for назва, *_ in СХОДИНКИ}
        self.assertLessEqual(set(ситуація.СХЕМА["факти"]["makeup"]["губи"].values()), назви)


class СлідиНосіння(unittest.TestCase):
    """K-MAT-05: катишки, які вона підтвердила у своїй речі, бачить стилістка; річ з пулу не зникає."""

    def _позначки(self, подія, **річ):
        прочитана = річ_гардероба._прочитати({"id": "own-1", "name": "Мій светр", "slot": "top", "photo": False,
                                              "record": збережений("place top | kind sweater"), **річ}, None)
        return [т for т in слова_правил.позначки(під_день.день(_день(подія=подія)), прочитана) if "says it" in т or "worn" in т]

    def test_слід_у_рядку_речі_а_на_ділову_нагоду_ще_й_застереження(self):
        self.assertEqual(self._позначки("walk", wear=["pilling"]), ["she says it is pilling"])
        self.assertEqual(self._позначки("work", wear=["pilling"]),
                         ["she says it is pilling", "too worn for this day unless repaired"])
        self.assertEqual(self._позначки("work"), [])


    def test_картка_каже_що_зробити_з_річчю(self):
        светр = {"id": "own-1", "name": "Мій светр", "slot": "top", "photo": False, "wear": ["pilling"],
                 "record": збережений("place top | kind sweater")}
        for річ_, чому in ((річ_гардероба._прочитати(светр, None), "з гардероба"),
                           (річ.з_фото(річ_гардероба.для_розмови(светр, "ф1", False)), "вкладена в розмову")):
            with self.subTest(чому):
                образ = Образ("o1", 1, "каталог", 1, ({"н": "1", "ід": річ_.ід},))
                склад = картка.зібрати(образ, Вирок("o1", 1, ("1",)), None, Пул(1, 3, 1, записи={"1": річ_}), ())
                межа = запит.межа_картки(склад, _день(подія="work"), записи={"1": річ_}, профіль_силуету={})
                н, = (н for н, ф in межа.факти.items() if ф.get("field") == запит.СЛІДИ_НОСІННЯ)
                self.assertEqual(межа.факти[н]["value"], "катишки")
                self.assertTrue(any(н in п and "advice" in п for п in запит.договір_картки(межа, "uk")["rules"]))


class ПитанняПередЗбором(unittest.TestCase):
    def test_коли_вона_просить_збирати_тему_не_витрачено(self):
        """Правило 17: need build нічого не питає, тож тема лишається наступній розмові."""
        слова = [{"хто": "вона", "текст": "завтра театр, збирай"}]
        факти = {"occasion": {"value": "theatre", "quote": "театр"}}
        збір, *_ = прогнати(слова, [{"текст": _в(факти, need="build")}], None, ДАТА)
        випадок, *_ = прогнати(слова, [{"текст": _в(факти)}], None, ДАТА)
        self.assertIsNone(збір.запропоновано)
        self.assertEqual(випадок.запропоновано, ("weather",))


class ЛініяСкладу(unittest.TestCase):
    """K-IO-04, т6 §4.1: пояснення каже, чим речі гарні разом за кроєм; призначення виду — не причина."""

    def _межа(self, *записи, **факти):
        записи = {str(н): річ.читати(рядок_запису(str(н), р)) for н, р in enumerate(записи, 1)}
        образ = Образ("o1", 1, "каталог", 1, tuple({"н": н, "ід": р.ід} for н, р in записи.items()))
        склад = картка.зібрати(образ, Вирок("o1", 1, tuple(записи)), None, Пул(1, 3, 1, записи=записи), ())
        межа = запит.межа_картки(склад, _день(подія="work", **факти), записи=записи,
                                   профіль_силуету={})
        return межа, [(н, ф) for н, ф in межа.факти.items() if ф.get("field") == запит.ЛІНІЯ_СКЛАДУ]

    def test_речення_про_лінію_називає_чим_крій_цього_складу_особливий(self):
        межа, [(н, факт)] = self._межа(СУКНЯ, ПАЛЬТО, ЧОБОТИ)
        self.assertIn(н, межа.мусить_у_тексті)
        сукня = межа.адреси_речей["1"]
        self.assertEqual((факт["items"], list(факт["value"])), ([сукня], [сукня]), "пряме пальто лінії не міняє")
        правило, = [п for п in запит.договір_картки(межа, "uk")["rules"] if н in п and "Лінію складу" in п]
        self.assertIn("Візьми з його value одну ознаку", правило)

    def test_де_крій_лише_прямий_речення_про_лінію_не_просять(self):
        """«Рівно донизу» підходило б кожному складу: порожнього речення картка не вимагає (друга звірка 24.12)."""
        self.assertEqual(self._межа(ПАЛЬТО, ЧОБОТИ)[1], [])

    def test_де_річ_додає_ширини_факт_це_каже(self):
        """Штани з баскою «вели силует прямо донизу»: факт ніс лише крій і довжину."""
        баска = ("place bottom | kind trousers | adds width hips | toward hem even\n"
                 "d peplum at hips, at once: short overlay skirt")
        _, [(_, факт)] = self._межа(баска)
        self.assertEqual(list(факт["value"].values()), ["додає ширини: стегна; баска"])

    def test_речення_про_лінію_показано_а_без_нього_картка_лишається(self):
        """Крій сам — переказ вигляду, і речення знято; з фактом лінії те саме речення каже, чим речі гарні разом."""
        межа, [(н, факт)] = self._межа(СУКНЯ, ПАЛЬТО)
        лінія = {"about": [н, *факт["because"][:1]], "says": "Довге пальто поверх сукні веде лінію постаті вниз."}
        без = {"about": факт["because"][:1], "says": "Сукня облягає."}
        self.assertEqual([р["says"] for р in межа.судити({"text": [лінія, без], "advice": []})["text"]], [лінія["says"]])
        склад = SimpleNamespace(образ="o1", речі=({"н": "1"}, {"н": "2"}))
        день = {"about": [н for н, ф in межа.факти.items() if ф.get("field") == "подія"][:1] + ["f1"], "says": "Сукня для роботи."}
        опис = розбір.текст_картки({"текст": json.dumps({"text": [день], "advice": []}, ensure_ascii=False)}, межа, склад, 2)
        self.assertEqual([р["says"] for р in опис.речення["text"]], [день["says"]])

    def test_без_крою_й_за_її_власною_метою_лінії_окремо_не_просять(self):
        self.assertEqual(self._межа(ЧОБОТИ)[1], [])
        зони = {"мета": Факт("conceal", "її_слова", "сховати живіт"), "мета_зони": Факт(("belly",), "її_слова", ("живіт",))}
        self.assertEqual(self._межа(СУКНЯ, ПАЛЬТО, **зони)[1], [])


class ЗонаМети(unittest.TestCase):
    def test_опис_каже_куди_веде_погляд(self):
        """K-COL-08: «хочу підкреслити ноги» лягало тим самим переліком, що й «відвести від живота», без слова, котре з
        двох; поле пояснює це моделі, і пояснення доходить і до декодера, і до тексту запиту."""
        from ядро import договір_розмови

        повна = договір_розмови.схема()
        текст = договір_розмови.текстом(повна)["properties"]["facts"]["properties"]["goal_zones"]["description"]
        self.assertEqual(повна["properties"]["facts"]["properties"]["goal_zones"]["properties"]["value"]["description"], текст)
        for частина in ("goal conceal or flatter, the zones she wants the eye drawn away from", "goal express, the zones she wants to show"):
            self.assertIn(частина, текст)


if __name__ == "__main__":
    unittest.main()
