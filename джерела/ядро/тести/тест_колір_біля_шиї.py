"""R-COL-10: про колір біля обличчя кожне правило судить за тим кольором, який у речі біля шиї (#6944).

Місце біля шиї каже запис (`colour_placements`, `part` — `collar`); не каже — багатобарвна річ лишається багатобарвною."""
import unittest

from ядро import її_барви
from ядро.барви_складу import біля_обличчя, відтінки
from ядро.величини import портрет, річ_проти_колориту
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.річ import читати
from ядро.слова_правил import барви
from ядро.тести.картки import відповідь
from ядро.тести.тест_величина_портрет import _рядок_барви
from ядро.тести.тест_величина_річ_проти_колориту import _коди, _профіль, _річ, _сукня
from ядро.тести.тест_картка_речі import річ as картка_речі
from ядро.тести.тест_слова_барви import М_ЯКЕ, _день

БІЛЯ = ("K-PAL-09", "item_colour_outside_her_palette_near_face")


def _двобарвна(тулуб, шия, слот="сукня", роль="ground", **місце):
    """Запис, як у прикладі #6473: чорна сукня з кремовим верхом. `місце` — чим іще позначено барву біля шиї."""
    місце = місце or {"part": "collar"}
    return _сукня(слот=слот, colour=[{"shade": тулуб, "share": 0.6}, {"shade": шия, "share": 0.4}],
                  colour_placements=[{"role": "ground", "shade": тулуб, "share": 0.6},
                                     {"role": роль, "shade": шия, "share": 0.4, **місце}])


def _з_коміром(тулуб, шия):
    """Та сама двобарвна сукня із записом за таблицею: основа й комір."""
    рядки = "\n".join((_рядок_барви(тулуб, 0.6), _рядок_барви(шия, 0.4).replace("c base", "c collar", 1),
                        "place dress | kind dress"))
    return {**_двобарвна(тулуб, шия), "запис": {"редакція": РЕДАКЦІЯ, "рядки": рядки}}


def _біля_шиї(запис):
    return відтінки(біля_обличчя(читати(запис)))


class Читач(unittest.TestCase):
    def test_колір_коміра_замість_решти(self):
        self.assertEqual(_біля_шиї(_двобарвна("black", "yellowish_white")), ("yellowish_white",))

    def test_місця_не_названо_річ_та_сама(self):
        for назва, запис in (("без місця", _двобарвна("black", "vivid_green", part=None)),
                             ("інше місце", _двобарвна("black", "vivid_green", part="skirt")),
                             ("кант коміра", _двобарвна("black", "vivid_green", роль="trim")),
                             ("вишивка вирізу", _двобарвна("strong_red", "black", роль="motif")),
                             ("комір черевика", _двобарвна("black", "vivid_green", слот="взуття")),
                             ("один колір", _сукня("black", colour_placements=[
                                 {"role": "ground", "part": "collar", "shade": "vivid_green"}]))):
            with self.subTest(назва):
                річ = читати(запис)
                self.assertIs(біля_обличчя(річ), річ)

    def test_відповідь_картки(self):
        """Те, що пише `картка_речі` з `at_neck`: чорна сукня в горох із білим коміром."""
        кольори = [{"name": "black", "share": 0.8, "on": "body", "at_neck": False},
                   {"name": "white", "share": 0.12, "on": "pattern", "at_neck": False},
                   {"name": "cream", "share": 0.08, "on": "body", "at_neck": True}]
        р = картка_речі({**відповідь("dress", "dress"), "colours": кольори})
        self.assertEqual(відтінки(біля_обличчя(р)), ("yellowish_white",))
        for к in кольори:
            к["at_neck"] = None
        р = картка_речі({**відповідь("dress", "dress"), "colours": кольори})
        self.assertIs(біля_обличчя(р), р)

    def test_назва_поза_словником_невідома_а_не_колір_решти(self):
        запис = _двобарвна("vivid_green", "black")
        запис["мітки_речі"]["код"]["colour_placements"][1] = {"role": "ground", "part": "collar", "name": "pewter"}
        self.assertEqual(_біля_шиї(запис), ())

    def test_кілька_барв_біля_шиї(self):
        запис = _двобарвна("black", "vivid_green")
        запис["мітки_речі"]["код"]["colour_placements"].append(
            {"role": "motif", "part": "collar", "shade": "vivid_pink", "share": 0.1})
        self.assertEqual(_біля_шиї(запис), ("vivid_green", "vivid_pink"))


class ПравилаПроОбличчя(unittest.TestCase):
    def test_K_PAL_09_окрема_річ(self):
        чужа, своя = (_річ(_профіль(), _двобарвна(*б)) for б in (("black", "vivid_green"), ("vivid_green", "black")))
        self.assertEqual(_коди(чужа)[БІЛЯ], {"slot": "dress", "outside": ["chroma"]})
        self.assertNotIn(БІЛЯ, _коди(своя), "яскраве далеко від обличчя")
        self.assertNotIn("колір біля обличчя", {м["input"] for м in своя["missing"]})
        self.assertIn("колір біля обличчя", {м["input"] for м in _річ(
            _профіль(), _двобарвна("vivid_green", "black", part=None))["missing"]}, "місця не названо — не знаємо")

    def test_K_PAL_09_образ(self):
        """Верх під розстебнутою курткою: її слово «біля обличчя» про річ, колір — той, що біля шиї."""
        вікна = її_барви.вікна(М_ЯКЕ)
        for барви_речі, поза in ((("black", "vivid_green"), True), (("vivid_green", "black"), False)):
            with self.subTest(барви_речі):
                річ = читати(_двобарвна(*барви_речі))
                вимір = річ_проти_колориту.виміряти_образ((річ,), {річ.ід: {"near_face": "yes"}}, 0, вікна)
                self.assertEqual(bool(list(річ_проти_колориту.заяви(вимір))), поза)

    def test_K_PAL_17_річ_із_палітри_лише_коли_вся(self):
        """Колір біля шиї з її палітри не робить із палітри решту речі."""
        річ = читати(_двобарвна("vivid_green", "yellowish_white"))
        вимір = річ_проти_колориту.виміряти_образ((річ,), None, 0, її_барви.вікна(М_ЯКЕ), окрема_річ=True)
        self.assertEqual([н.уся for ч in вимір.прочитання for н in ч], [False])

    def test_R_COL_16_бік_очей(self):
        тепла_шия, холодна_шия = (читати(_з_коміром(*б)) for б in (("vivid_blue", "vivid_orange"),
                                                                    ("vivid_orange", "vivid_blue")))
        self.assertIs(портрет._проти_очей(холодна_шия, 1), True)
        self.assertIs(портрет._проти_очей(тепла_шия, 1), False)

    def test_позначки_речі(self):
        """R-COL-17, R-CHEV-04, K-PAL-09: позначка рядка речі та сама, що в однобарвної кольору її коміра."""
        день = _день(риси=М_ЯКЕ)

        def позначки(запис):
            річ = читати(запис)
            return {(п.код, п.текст) for п in барви.ПОЗНАЧКИ if п.коли(день, річ)}

        for тулуб, шия in (("black", "vivid_green"), ("vivid_green", "black"), ("vivid_green", "white")):
            with self.subTest(шия):
                одна = позначки(_сукня(шия))
                self.assertTrue(одна)
                self.assertNotEqual(одна, позначки(_сукня(тулуб)))
                self.assertEqual(позначки(_двобарвна(тулуб, шия)), одна)


if __name__ == "__main__":
    unittest.main()
