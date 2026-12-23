"""K-OCC-01 (`правила_речі/нагода.py`): похорон і жалоба — тихий одяг без великої світлої чи яскравої площини, решта — ярусом.
Без моделі: речі — справжні записи каталогу, день — записана відповідь розмови про похорон (прогін 22.12)."""
import json
import unittest
from dataclasses import replace
from functools import cache
from pathlib import Path

from ядро import записи_речей, під_день, слова_правил
from ядро.відтінки import ВІДТІНКИ
from ядро.поняття import Етап, НазванаРіч, Ситуація, Факт
from ядро.правила_речі import М_ЯКІ, нагода
from ядро.правила_речі.основа import МОВЧИТЬ, НЕ, ТАК
from ядро.річ import читати
from ядро.тести import ситуації
from ядро.тести.записи_проб import річ_запису

ФІКСТУРИ = Path(__file__).with_name("фікстури")
ПЛОЩИНА = "large_bright_or_light_area_in_mourning"


# Записи новою таблицею там, де річ звіряють із її проханням.
_НОВІ = {
    "ж-01357@stolyarchuk.com.ua":
        "місце сукня | вид сукня\nк основа, основний, білий, білий, дуже світлий, чистий, теплий: молочний",
    "ж-11670@theoriginals.com.ua": "місце кольє | вид ланцюжок | метал срібний",
    "ж-13264@nyni.shop": "місце кольє | вид намисто | метал золотий",
}


def _річ(ід):
    запис = записи_речей.записи()[ід]
    річ = читати({"id": ід, "слот": запис["місце"], "назва": ід, "мітки_речі": запис})
    return replace(річ, запис=річ_запису(_НОВІ[ід]).запис) if ід in _НОВІ else річ


@cache
def _похорон():
    запис = json.loads((ФІКСТУРИ / "розмова_похорон_срібло_1222.json").read_text(encoding="utf-8"))
    ситуація, збій, _ = ситуації.прогнати(запис["репліки"], [{"текст": json.dumps(запис["відповідь"], ensure_ascii=False)}],
                                          None, "2026-10-10")
    assert збій is None, збій
    return під_день.день(ситуація)


def _день(подія, місце="office", **сказала):
    етап = Етап(уривок="день", частина_дня="day", місце=місце)
    return під_день.день(Ситуація(1, {"подія": Факт(подія, "форма"), "етапи": (етап,), **сказала}))


def _вирок(код, ід, день=None):
    вирок = dict(нагода.ПРАВИЛА)[код](_річ(ід), день or _похорон())
    return вирок and вирок[:2]


class ВеликаПлощина(unittest.TestCase):
    def test_яскраве_й_світле_не_для_похорону(self):
        for ід, що in (("ж53-68e8fc531aadaf93b04f@sunwin-store.com", "кремовий джемпер"),
                       ("ж-04804@bella-bicchi.com", "пудровий плащ із темно-синім"),
                       ("ж53-f12d93d8f5e9869eb35c@theoriginals.com.ua", "червоно-помаранчева сукня"),
                       ("ж53-7185f63ce13ae9c3ca32@theoriginals.com.ua", "яскраво-синій костюм"),
                       ("ж53-4e529d2127bdf6b3e9d1@dolcedonna.com.ua", "світло-блакитні джинси"),
                       ("ж-02291@stolyarchuk.com.ua", "світло-бежевий костюм"),
                       ("ж-16292@wearme.ua", "гірчична сукня в білі квіти"),
                       ("ж53-3a92900e3728567a4f8c@vilni.store", "бомбер, де помаранчевого найбільше")):
            with self.subTest(що):
                self.assertEqual(_вирок("K-OCC-01", ід), (НЕ, ПЛОЩИНА))
                вирок = під_день.судити(_річ(ід), _похорон())
                self.assertEqual((вирок.вирок, вирок.свідчення["K-OCC-01"][0]), (НЕ, НЕ))

    def test_темне_й_середнє_лишається(self):
        for ід, що in (("ж53-7199f4c7287f7969cbaa@feelyou.com.ua", "темно-вишневий гольф"),
                       ("ж53-ae040d6b1d74c5e325fd@theoriginals.com.ua", "темно-синій джемпер із білим коміром"),
                       ("ж-16861@wearme.ua", "темно-коричневий лонгслів із білим краєм"),
                       ("ж-06317@sunwin-store.com", "темно-коричневі штани"),
                       ("ж-18071@sunwin-store.com", "середньо-сіре пальто"),
                       ("ж53-31d3767a1b1616eae163@dolcedonna.com.ua", "темно-синя сукня")):
            with self.subTest(що):
                self.assertEqual(_вирок("K-OCC-01", ід), (ТАК, None))

    def test_частки_вирішують_половина_яскравого_вже_велика(self):
        self.assertEqual(_вирок("K-OCC-01", "ж-11817@theoriginals.com.ua"), (НЕ, ПЛОЩИНА), "чорне 0,5, синє 0,4, біле 0,1")

    def test_комплект_за_частинами(self):
        """Ціле — «тихе», а штани світлі; частини без кольору — невідомо, котра з них рожева."""
        self.assertEqual(_вирок("K-OCC-01", "ж-02289@stolyarchuk.com.ua"), (НЕ, ПЛОЩИНА))
        self.assertEqual(_вирок("K-OCC-01", "ж53-f8536b36352ce53014a1@theoriginals.com.ua"), (МОВЧИТЬ, "rule_input_missing"))

    def test_без_жалоби_правило_мовчить(self):
        ід = "ж53-f12d93d8f5e9869eb35c@theoriginals.com.ua"
        for код, _ in нагода.ПРАВИЛА:
            self.assertIsNone(_вирок(код, ід, _день("work")))
            self.assertIsNotNone(_вирок(код, ід, _день("mourning", "church_service")))
            self.assertIsNotNone(_вирок(код, ід, _день("everyday", "funeral")))

    def test_назване_саме_це_лишається_а_прохання_без_кольору_ні(self):
        ід = "ж-01357@stolyarchuk.com.ua"  # молочна сукня
        for колір, чекаємо in (({"кольори.родина": ("білий",), "кольори.тепло": ("теплий",)}, ТАК), ({}, НЕ)):
            названа = НазванаРіч("сукня", запис={"вид": ("сукня",), **колір})
            день = _день("mourning", "funeral", названі_речі=(названа,))
            річ = _річ(ід)
            self.assertTrue(день.звірка.названа(річ), колір)
            with self.subTest(колір):
                self.assertEqual(_вирок("K-OCC-01", ід, день)[0], чекаємо)

    def test_слово_крамниці_коли_кольору_на_фото_нема(self):
        чорна = replace(_річ("ж-01357@stolyarchuk.com.ua"), код={})
        for вікно, чекаємо in (((1.0, 20.0), ТАК), ((73.0, 100.0), НЕ), ((30.0, 80.0), МОВЧИТЬ)):
            річ = replace(чорна, поля={"колір": Факт("не_певний", "крамниця", межі={"вікно": (*вікно, 0.0, 5.0, None)})})
            self.assertEqual(нагода._велика_площина(річ, _похорон())[0], чекаємо, вікно)


class Гучність(unittest.TestCase):
    def test_за_словом_і_ділянкою_блоку(self):
        for чекаємо, коди in ((нагода.СВІТЛЕ, "white light_gray pale_blue light_grayish_yellowish_brown grayish_pink"),
                              (нагода.ЯСКРАВЕ, "vivid_red strong_blue deep_orange vivid_yellow"),
                              (нагода.ТЕМНЕ, "black dark_gray dark_reddish_gray deep_red deep_green dark_blue moderate_brown"),
                              (нагода.СЕРЕДНЄ, "medium_gray moderate_blue light_brown light_brownish_gray dark_greenish_yellow")):
            for код in коди.split():
                with self.subTest(код):
                    self.assertEqual(нагода.гучність(код), чекаємо)
        self.assertEqual({нагода.гучність(к) for к in ВІДТІНКИ}, {нагода.СВІТЛЕ, нагода.ЯСКРАВЕ, нагода.СЕРЕДНЄ, нагода.ТЕМНЕ})


class НижчийЯрус(unittest.TestCase):
    def test_м_яка_вісь(self):
        self.assertIn("K-OCC-01-M", М_ЯКІ)
        self.assertNotIn("K-OCC-01", М_ЯКІ)

    def test_світле_взуття_й_сумка_не_вето(self):
        for ід in ("ж-09273@cultboutique.com.ua", "ж-07963@cultboutique.com.ua"):
            with self.subTest(ід):
                self.assertIsNone(_вирок("K-OCC-01", ід))
                self.assertEqual(_вирок("K-OCC-01-M", ід), (НЕ, "not_quiet_in_mourning"))
        self.assertEqual(_вирок("K-OCC-01-M", "ж-11043@skripka.com.ua"), (ТАК, None), "темно-коричнева сумка")

    def test_середнє_нижче_за_темне(self):
        """«Black is traditional; other dark shades are accepted»: темне — без зауваження, середнє — не вето, а нижче."""
        for ід, що in (("ж-08473@bella-bicchi.com", "сіро-бежеве"), ("ж-01794@wearme.ua", "кемелове"),
                       ("ж-03510@vilni.store", "зеленаво-жовте"), ("ж-18071@sunwin-store.com", "середньо-сіре пальто")):
            with self.subTest(що):
                self.assertEqual(_вирок("K-OCC-01", ід), (ТАК, None))
                self.assertEqual(_вирок("K-OCC-01-M", ід), (НЕ, "not_quiet_in_mourning"))
        for ід, що in (("ж53-7199f4c7287f7969cbaa@feelyou.com.ua", "темно-вишневий гольф"),
                       ("ж-06317@sunwin-store.com", "темно-коричневі штани"),
                       ("ж53-ae040d6b1d74c5e325fd@theoriginals.com.ua", "темно-синій джемпер із білим коміром")):
            with self.subTest(що):
                self.assertEqual(_вирок("K-OCC-01-M", ід), (ТАК, None))

    def test_світле_в_темному_одязі_більше_за_деталь(self):
        """Чорно-біла сукня без рисунка не тиха; світла деталь до кроку частки — тиха; часток нема — не судимо."""
        сукня = _річ("ж53-31d3767a1b1616eae163@dolcedonna.com.ua")
        for біле, чекаємо in ((0.4, НЕ), (0.2, НЕ), (0.1, ТАК), (None, ТАК)):
            чорне = None if біле is None else round(1 - біле, 2)
            кольори = [{"shade": "black", "share": чорне}, {"shade": "white", "share": біле}]
            запис = {**записи_речей.записи()[сукня.ід]}
            запис["код"] = {**запис["код"], "colour": кольори, "pattern": []}
            річ = читати({"id": "р", "слот": "сукня", "назва": "р", "мітки_речі": запис})
            with self.subTest(біле):
                self.assertEqual(dict(нагода.ПРАВИЛА)["K-OCC-01-M"](річ, _похорон())[0], чекаємо)

    def test_контрастний_рисунок_по_темній_сукні(self):
        ід = "ж-15954@wearme.ua"
        self.assertEqual(_вирок("K-OCC-01", ід), (ТАК, None))
        self.assertEqual(_вирок("K-OCC-01-M", ід), (НЕ, "not_quiet_in_mourning"))

    def test_блиск_біля_обличчя_крім_срібла_яке_вона_просила(self):
        срібне, жовте = "ж-11670@theoriginals.com.ua", "ж-13264@nyni.shop"
        блиск = (НЕ, "shine_near_face_in_mourning")
        self.assertEqual(_вирок("K-OCC-01-M", жовте), блиск)
        self.assertEqual(_вирок("K-OCC-01-M", срібне), (ТАК, None))
        self.assertEqual(_вирок("K-OCC-01-M", срібне, _день("mourning", "funeral")), блиск)


class Слово(unittest.TestCase):
    def test_складання_каже_те_чого_добір_не_тримає(self):
        """Вето добору — про одяг: шарф, сумку й блиск біля обличчя веде слово, а площ одягу воно не переповідає."""
        слово, = [с["rule"] for с in слова_правил.для("складання", _похорон(), ()) if с["id"] == "K-OCC-01"]
        self.assertIn("dark, quiet colours, scarf and bag too", слово)
        self.assertNotIn("areas", слово)
        self.assertIn("no shine near the face", слово)


if __name__ == "__main__":
    unittest.main()
