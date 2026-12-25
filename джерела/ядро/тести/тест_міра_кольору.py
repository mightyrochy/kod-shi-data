"""Міра кольору на справжніх записах каталогу (#6919): тон блоку ISCC–NBS — його центр (K-COL-11, K-PAL-04), гучне
лічать за речами (K-COL-02), спільний тон — L*×C* (R-COL-14), родину білих і сірих каже підтон у назві блоку (K-COL-06),
«той самий колір» — ближче за крок Манселла (R-COL-02)."""
import json
import unittest
from pathlib import Path

from ядро import рисунок, річ, тон_пари
from ядро.барви_складу import відтінок
from ядро.величини import барви_образу, кольори
from ядро.величини.схема import Схема
from ядро.опори import опори
from ядро.тести.записи_проб import вимір, рядок_запису, рядок_комплекту
from ядро.тести.тест_величина_барви_образу import _день

_ЗАПИСИ = json.loads((Path(__file__).with_name("фікстури") / "міра_кольору_6919.json").read_text(
    encoding="utf-8"))["записи"]
_БЕЗ_КРОКУ = "outfit_neutrals_cross_family_no_step"
_СУСІДНІ_БЕЗ_КРОКУ = "outfit_analogous_no_value_step"


def _рядок(ід):
    """Рядок каталогу запису фікстури; `блок` — точний блок єдиної основної барви, його дає вимір фото."""
    з = _ЗАПИСИ[ід]
    return рядок_запису(ід, з["рядки"], **(вимір(з["блок"]) if з["блок"] else {}))


def _речі(*іди):
    return [річ.читати(_рядок(ід)) for ід in іди]


def _заява(код, *іди, день=None):
    """Адреси речей заяви `код` про цей склад; заяви нема — None. Верхній шар розстебнуто: верх під ним видно."""
    носіння = {"верх": {"visible_under_coat": "yes"}, "верхній_шар": {"unbuttoned": "yes"}}
    видно = {ід: носіння[_ЗАПИСИ[ід]["місце"]] for ід in іди if _ЗАПИСИ[ід]["місце"] in носіння}
    вимір = барви_образу.виміряти(_речі(*іди), день or _день(), 0, видно)
    return next((set(адреси) for назва, _, адреси, _ in вимір.заяви if назва == код), None)


def _вердикт(код, *іди, схема=None):
    к = кольори.кольори(_речі(*іди), схема)
    return next(вердикт for назва, вердикт, _, _ in к.вердикти if назва == код)


class ТонБлоку(unittest.TestCase):
    def тон(self, а, б):
        return тон_пари.зіставити(відтінок(а), відтінок(б))

    def test_блок_сам_із_собою_один_тон(self):
        for код in ("vivid_red", "moderate_blue", "pale_purplish_blue", "light_yellowish_brown"):
            with self.subTest(код):
                self.assertEqual(self.тон(код, код).один, "так")

    def test_беж_із_бурим_один_тон_а_червоне_з_жовтим_ні(self):
        self.assertEqual(self.тон("light_yellowish_brown", "moderate_yellowish_brown").один, "так")
        self.assertEqual(self.тон("vivid_red", "strong_yellow"), тон_пари.Відношення("ні", "ні"))

    def test_сусідні_без_кроку_світлоти(self):
        пара = ("ж-03033@solmar.com.ua", "ж-12304@musthave.ua")  # pale_purplish_blue, light_blue
        self.assertEqual(_вердикт(_СУСІДНІ_БЕЗ_КРОКУ, *пара, схема=Схема("analogous", frozenset())), "так")


class ГучніРечі(unittest.TestCase):
    def test_три_гучні_речі_понад_міру(self):
        for іди in (
                # deep_green, deep_purplish_red, deep_olive_green
                ("ж-16358@wearme.ua", "ж-12408@welfare.ua", "ж-02830@sunwin-store.com"),
                # strong_yellowish_green, vivid_red, deep_orange
                ("ж53-85f03f8887bb7073561f@theoriginals.com.ua", "ж53-b3549671b7d032fe34c6@welfare.ua",
                 "ж53-5fb3983e00a4ee461253@theoriginals.com.ua"),
                # три окремі червоні речі — теж три
                ("ж-08561@brenda.ua", "ж-12397@musthave.ua", "ж-07584@honchstudio.com")):
            with self.subTest(іди):
                self.assertEqual(_заява(барви_образу.ГУЧНІ, *іди), set(іди))

    def test_комплект_одного_кольору_одна_річ(self):
        рожеве = "c base, main, fuchsia, pink, medium, vivid, cool: hot pink"
        костюм = річ.читати(рядок_комплекту("костюм", f"place top | kind blazer\n{рожеве}",
                                            f"place bottom | kind trousers\n{рожеве}"))

        def гучні(*іди):
            вимір = барви_образу.виміряти([костюм, *_речі(*іди)], _день())
            return next((set(адреси) for код, _, адреси, _ in вимір.заяви if код == барви_образу.ГУЧНІ), None)
        self.assertIsNone(гучні("ж53-b3549671b7d032fe34c6@welfare.ua"))
        іди = ("ж53-b3549671b7d032fe34c6@welfare.ua", "ж53-85f03f8887bb7073561f@theoriginals.com.ua")
        self.assertEqual(гучні(*іди), {"костюм", *іди})

    def test_її_тональна_схема_не_вада(self):
        # deep_purplish_blue двічі й vivid_blue: три гучні речі, та «тон у тон» обрала вона
        іди = ("ж-00540@brenda.ua", "ж-10110@favoriteshoes.com.ua", "ж-08657@likeangel.com.ua")
        for автор, очікувано in (("her", None), ("stylist", set(іди))):
            with self.subTest(автор):
                день = _день(схема=Схема("tonal", автор=автор))
                self.assertEqual(_заява(барви_образу.ГУЧНІ, *іди, день=день), очікувано)

    def test_темно_бура_не_гучна(self):
        self.assertFalse(барви_образу.гучний("deep_reddish_brown"))
        self.assertTrue(барви_образу.гучний("deep_red"))


class СпільнийТон(unittest.TestCase):
    def test_одна_світлота_й_насиченість(self):
        # Дві рожеві: один колір, а не «різні кольори одного тону» (R-COL-14)
        self.assertIsNone(_заява(барви_образу.ТОН, "ж-13733@wearme.ua", "ж53-1431b9b64dfc34d914af@25union.com.ua"))
        пара = ("ж-16746@wearme.ua", "ж-07147@feelyou.com.ua")  # deep_bluish_green, deep_purplish_blue
        self.assertEqual(_заява(барви_образу.ТОН, *пара), set(пара))

    def test_різна_світлота_не_спільний_тон(self):
        for пара in (
                # vivid_red, strong_yellow
                ("ж53-68f43092f6a7042ec6b6@cooshwear.com", "ж53-34266b36602bd7fb5eed@maxa.ua"),
                ("ж-17205@wearme.ua", "ж-08447@cooshwear.com"),  # light_pink, light_yellow
                ("ж-03036@solmar.com.ua", "ж-05660@vilni.store")):  # pale_blue, dark_grayish_blue
            with self.subTest(пара):
                self.assertIsNone(_заява(барви_образу.ТОН, *пара))


class РодинаБілого(unittest.TestCase):
    def test_айворі_з_молочно_жовтим_обидва_теплі(self):
        for пара in (("ж-04378@fromus.ua", "ж53-900a5b73b518ff59ab3f@fromus.ua"),
                     ("ж-14298@wearme.ua", "ж-06533@twice.com.ua"),
                     ("ж-16999@wearme.ua", "ж-07238@morandi.ua")):
            with self.subTest(пара):
                self.assertEqual(_вердикт(_БЕЗ_КРОКУ, *пара), "ні")

    def test_біле_з_кремовим_різні_родини_без_кроку(self):
        for пара in (("ж-13644@wearme.ua", "ж-06746@rito.ua"),
                     ("ж-02837@25union.com.ua", "ж53-0dfab0e214b0c056e2b8@theoriginals.com.ua")):
            with self.subTest(пара):
                self.assertEqual(_вердикт(_БЕЗ_КРОКУ, *пара), "так")

    def test_чорно_кремова_зебра_лишається_гучною(self):
        for ід in ("ж-14028@wearme.ua", "ж-08863@cooshwear.com"):  # black, yellowish_white
            with self.subTest(ід):
                ч, = _речі(ід)
                запис, = рисунок.спостереження(ч)
                self.assertFalse(рисунок.приглушений_звіриний(ч, запис))


class ТойСамийКолір(unittest.TestCase):
    def повтор(self, *іди):
        речі = _речі(*іди)
        return [(номери, дані["факти"]) for правило, _, номери, дані in опори(
            речі, {р.ід: н for н, р in enumerate(речі, 1)}, None) if правило == "РП-32"]

    def test_червона_сумка_й_темно_червоні_туфлі_повтор(self):
        # vivid_red і deep_red: 5,5 ΔE00
        self.assertEqual(self.повтор("ж-11021@skripka.com.ua", "ж-10710@jecomestudio.com"),
                         [((1, 2), {"shade": "vivid_red", "match": "close"})])

    def test_далекі_барви_не_повтор(self):
        # vivid_red і deep_purplish_red: 15,2 ΔE00
        self.assertEqual(self.повтор("ж-11021@skripka.com.ua", "ж-08926@miraton.ua"), [])


if __name__ == "__main__":
    unittest.main()
