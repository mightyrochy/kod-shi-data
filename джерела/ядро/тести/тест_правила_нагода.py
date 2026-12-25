"""K-OCC-01 (`правила_речі/нагода.py`): похорон і жалоба — тихий одяг без великої світлої чи яскравої площини,
решта — ярусом. Без моделі: речі — записи проб, день — записана відповідь розмови про похорон (прогін 22.12)."""
import json
import unittest
from dataclasses import replace
from functools import cache
from pathlib import Path

from ядро import під_день, слова_правил
from ядро.поняття import Етап, НазванаРіч, Ситуація, Факт
from ядро.правила_речі import М_ЯКІ, нагода
from ядро.правила_речі.основа import МОВЧИТЬ, НЕ, ТАК
from ядро.тести import ситуації
from ядро.тести.записи_проб import речі_проб, річ_запису

ФІКСТУРИ = Path(__file__).with_name("фікстури")
ПЛОЩИНА = "large_bright_or_light_area_in_mourning"
НЕ_ТИХЕ, БЛИСК, ДОБРЕ = (НЕ, "not_quiet_in_mourning"), (НЕ, "shine_near_face_in_mourning"), (ТАК, None)
_ЧОРНИЙ = "c base, main, black, black, very dark, ?, ?: чорна\n"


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


def _судити(код, річ, день=None):
    вирок = dict(нагода.ПРАВИЛА)[код](річ, день or _день("mourning", "funeral"))
    return вирок and вирок[:2]


class ВеликаПлощина(unittest.TestCase):
    def test_яскраве_й_світле_не_для_похорону(self):
        for ід, що in (("ж-00629@alot.com.ua", "біла сукня"),
                       ("ж-00060@diadia.ua", "червона сукня середньої світлоти, кричуща"),
                       ("ж-00703@twice.com.ua", "світло-синя сукня"),
                       ("ж-00744@twice.com.ua", "рожева сукня між світлим і дуже світлим"),
                       ("ж53-0dedca7fe0653d4196f9@pitaya.ua", "комбінезон навпіл чистого синього й темного"),
                       ("ж53-1225afb15f8d9fd667de@dolcedonna.com.ua", "світла сукня в основну синю смужку"),
                       ("ж53-d270bd57c5668c0a344e@theoriginals.com.ua", "біла сукня, де темний рисунок теж основний")):
            with self.subTest(що):
                річ = речі_проб()[ід]
                self.assertEqual(_судити("K-OCC-01", річ), (НЕ, ПЛОЩИНА))
                вирок = під_день.судити(річ, _похорон())
                self.assertEqual((вирок.вирок, вирок.свідчення["K-OCC-01"][0]), (НЕ, НЕ))

    def test_темне_й_середнє_лишається(self):
        for ід, що in (("ж-11117@skripka.com.ua", "чорна сукня"),
                       ("ж53-c9a0e8bdb2de3b2847f5@theoriginals.com.ua", "темно-синя: чиста чи приглушена, темна й так"),
                       ("ж-12230@musthave.ua", "винний сарафан"),
                       ("ж-00725@vmma.com.ua", "темно-синя джинсова сукня з білою оздобою"),
                       ("ж53-3e4d18cc97d4cafb90d3@maryline.ua", "коричневе худі середньої світлоти"),
                       ("ж53-e8957b18895572e18210@maryline.ua", "сіре пальто середньої світлоти")):
            with self.subTest(що):
                self.assertEqual(_судити("K-OCC-01", речі_проб()[ід]), ДОБРЕ)

    def test_між_двома_словами_різного_вироку_не_знає(self):
        for ід, що in (("ж53-9be020135bd979a541f4@dolcedonna.com.ua", "чистий синій: темний чи середній"),
                       ("ж-16309@wearme.ua", "приглушений синій: світлий чи середній"),
                       ("ж-05866@emmeliedelage.com", "середній синій: чистий чи приглушений")):
            with self.subTest(що):
                self.assertEqual(_судити("K-OCC-01", речі_проб()[ід]), (МОВЧИТЬ, "rule_input_missing"))

    def test_без_кольору_не_знає(self):
        """На фото кольору не видно — про площину мовчимо."""
        self.assertEqual(_судити("K-OCC-01", річ_запису("place dress | kind dress")), (МОВЧИТЬ, "rule_input_missing"))

    def test_комплект_за_речами(self):
        """Рожевий жакет чорних штанів — теж велика світла площина."""
        костюм = речі_проб()["ж53-f8536b36352ce53014a1@theoriginals.com.ua"]
        self.assertEqual([нагода._гучна(р) for р in нагода._речі(костюм)].count(True), 1)
        self.assertEqual(_судити("K-OCC-01", костюм), (НЕ, ПЛОЩИНА))

    def test_без_жалоби_правило_мовчить(self):
        червона = речі_проб()["ж-00060@diadia.ua"]
        for код, _ in нагода.ПРАВИЛА:
            self.assertIsNone(_судити(код, червона, _день("work")))
            self.assertIsNotNone(_судити(код, червона, _день("mourning", "church_service")))
            self.assertIsNotNone(_судити(код, червона, _день("everyday", "funeral")))

    def test_названа_саме_ця_лишається_а_прохання_без_кольору_ні(self):
        біла, вид = речі_проб()["ж-00629@alot.com.ua"], {"kind": ("dress",)}
        for названа, чекаємо in ((вид | {"colours.family": ("white",)}, ТАК), (вид, НЕ)):
            with self.subTest(названа=названа):
                день = _день("mourning", "funeral", названі_речі=(НазванаРіч("сукня", запис=названа),))
                self.assertTrue(день.звірка.названа(біла))
                self.assertEqual(_судити("K-OCC-01", біла, день)[0], чекаємо)
        точна = ({"source": "named_items", "name": "Сукня з бантом", "item_id": біла.ід, "her_wish": {}},)
        self.assertEqual(_судити("K-OCC-01", біла, replace(_день("mourning", "funeral"), бажання=точна))[0], ТАК)


class НижчийЯрус(unittest.TestCase):
    def test_м_яка_вісь(self):
        self.assertIn("K-OCC-01-M", М_ЯКІ)
        self.assertNotIn("K-OCC-01", М_ЯКІ)

    def test_світле_взуття_не_вето(self):
        for ід, чекаємо in (("ж53-f43abfb3a464c789da35@vittorossi.ua", НЕ_ТИХЕ),   # білі туфлі
                            ("ж-09114@cultboutique.com.ua", НЕ_ТИХЕ),              # червоні туфлі
                            ("ж-10335@giardini-shoes.com", НЕ_ТИХЕ),               # бежеві: світлі чи середні, та не темні
                            ("ж53-102c82360e8ccb69cf4f@emmeliedelage.com", ДОБРЕ),  # зелені: темні чи середні — не певно
                            ("ж-10333@giardini-shoes.com", ДОБРЕ)):                # бордові
            with self.subTest(ід):
                self.assertIsNone(_судити("K-OCC-01", речі_проб()[ід]))
                self.assertEqual(_судити("K-OCC-01-M", речі_проб()[ід]), чекаємо)

    def test_середнє_нижче_за_темне(self):
        """«Black is traditional; other dark shades are accepted»: темне — без зауваження, середнє — не вето, а нижче."""
        for ід, чекаємо in (("ж53-3e4d18cc97d4cafb90d3@maryline.ua", НЕ_ТИХЕ), ("ж-11282@theoriginals.com.ua", НЕ_ТИХЕ),
                            ("ж53-e8957b18895572e18210@maryline.ua", НЕ_ТИХЕ), ("ж-00429@morandi.ua", ДОБРЕ),
                            ("ж-12230@musthave.ua", ДОБРЕ)):
            with self.subTest(ід):
                self.assertEqual(_судити("K-OCC-01", речі_проб()[ід]), ДОБРЕ)
                self.assertEqual(_судити("K-OCC-01-M", речі_проб()[ід]), чекаємо)

    def test_світле_в_темному_одязі_більше_за_деталь(self):
        for біле, чекаємо in (("second base, noticeable", НЕ_ТИХЕ), ("trim, noticeable", НЕ_ТИХЕ),
                              ("trim, small", ДОБРЕ), ("sole, noticeable", ДОБРЕ), ("reverse, noticeable", ДОБРЕ)):
            with self.subTest(біле):
                річ = річ_запису(f"place dress | kind dress\n{_ЧОРНИЙ}c {біле}, white, white, very light, ?, ?: біле")
                self.assertEqual((_судити("K-OCC-01", річ), _судити("K-OCC-01-M", річ)), (ДОБРЕ, чекаємо))

    def test_різкий_рисунок_по_всій_темній_сукні(self):
        """Дрібний білий горох по всій сукні — не тихий; тихий рисунок чи мотив лише внизу — тихий."""
        for контраст, де, чекаємо in (("sharp", "all over", НЕ_ТИХЕ), ("quiet", "all over", ДОБРЕ),
                                      ("sharp", "внизу", ДОБРЕ)):
            with self.subTest(контраст=контраст, де=де):
                річ = річ_запису(f"pattern dots; contrast {контраст}; where {де}\nplace dress | kind dress\n{_ЧОРНИЙ}"
                                 "c pattern, small, white, white, very light, ?, ?: білий горох")
                self.assertEqual(_судити("K-OCC-01-M", річ), чекаємо)

    def test_блиск_біля_обличчя(self):
        for ід, чекаємо in (("ж-17368@wearme.ua", БЛИСК),              # темно-червона шовкова сукня
                            ("ж-11660@theoriginals.com.ua", БЛИСК),   # чорні сережки
                            ("ж-12230@musthave.ua", ДОБРЕ),           # «ледь» — ще не блиск
                            ("ж53-f4b78882d7dff6749138@emmeliedelage.com", ДОБРЕ),   # «ледь» чи «блищить» — не певно
                            ("ж-11673@theoriginals.com.ua", None)):   # браслет — не біля обличчя
            with self.subTest(ід):
                self.assertEqual(_судити("K-OCC-01-M", речі_проб()[ід]), чекаємо)
        for де, чекаємо in (("bottom part", ДОБРЕ), ("small areas", ДОБРЕ), ("top part", БЛИСК)):
            with self.subTest(де=де):
                сукня = річ_запису(f"place dress | kind dress | shine amount shiny; where {де}\n{_ЧОРНИЙ}")
                self.assertEqual(_судити("K-OCC-01-M", сукня), чекаємо)

    def test_блиск_який_вона_просила_лишається(self):
        срібна = речі_проб()["ж-11703@theoriginals.com.ua"]
        self.assertEqual(_судити("K-OCC-01-M", срібна), БЛИСК)
        for прохання, чекаємо in (({"metal": ("silver",)}, ДОБРЕ), ({"place": ("necklace",)}, БЛИСК),
                                  ({"shine.amount": ("shiny",)}, ДОБРЕ)):
            with self.subTest(прохання):
                день = _день("mourning", "funeral", бажання=Факт((прохання,), "її_слова", "хочу"))
                self.assertEqual(_судити("K-OCC-01-M", срібна, день), чекаємо)
        # металу вона просила словом у записаній розмові
        self.assertEqual(_судити("K-OCC-01-M", срібна, _похорон()), ДОБРЕ)


class Слово(unittest.TestCase):
    def test_складання_каже_те_чого_добір_не_тримає(self):
        """Вето добору — про одяг: шарф, сумку й блиск біля обличчя веде слово, а площ одягу воно не переповідає."""
        слово, = [с["rule"] for с in слова_правил.для("складання", _похорон(), ()) if с["id"] == "K-OCC-01"]
        self.assertIn("dark, quiet colours, scarf and bag too", слово)
        self.assertNotIn("areas", слово)
        self.assertIn("no shine near the face", слово)


if __name__ == "__main__":
    unittest.main()
