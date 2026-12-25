"""K-PAL-01: теплу й холодну версію сім'ї каже один означник — `колір_тон.сім_я_і_бік`; бік очей — вісь речі (R-COL-16)."""
import json
import unittest
from pathlib import Path

import face_features
import колір_тон
from ядро.відтінки import ВІДТІНКИ
from ядро.вимір_кольору import lab_з_lch, lch

БЛОКИ = json.loads((Path(__file__).parents[1] / "дані" / "слова_кольору_блоки.json").read_text(encoding="utf-8"))["слова"]


def _тон(блок):
    return lch(ВІДТІНКИ[блок]["lab"])[2]


def _бік(блок):
    return колір_тон.сім_я_і_бік(ВІДТІНКИ[блок]["lab"])[1]


class ВерсіїКорпусу(unittest.TestCase):
    """«warm red = tomato/brick/coral vs cool red = raspberry/berry; warm blue = teal/turquoise/petrol vs cool blue =
    cobalt/periwinkle/navy» (`тема-2_колір.md`, K-PAL-01)."""

    def test_слова_корпусу_мають_бік_корпусу(self):
        for бік, слова in (("тепла", ("brick", "coral", "terracotta", "turquoise", "petrol", "mustard")),
                           ("холодна", ("raspberry", "navy", "fuchsia"))):
            for слово in слова:
                for блок in БЛОКИ[слово]:
                    with self.subTest(слово=слово, блок=блок):
                        self.assertNotEqual(_бік(блок), "холодна" if бік == "тепла" else "тепла")
                self.assertIn(бік, {_бік(б) for б in БЛОКИ[слово]}, слово)

    def test_барви_без_свого_слова_в_даних(self):
        """Помідорну, кобальт, барвінок, смарагд, лимон, сливу, лаванду й бордо кажуть їхні типові відтінки."""
        for блок, бік in (("vivid_reddish_orange", "тепла"), ("vivid_blue", "холодна"), ("strong_purplish_blue", "холодна"),
                          ("vivid_bluish_green", "тепла"), ("vivid_yellow_green", "тепла"),
                          ("vivid_greenish_yellow", "холодна"), ("deep_purplish_red", "холодна")):
            with self.subTest(блок=блок):
                self.assertEqual(_бік(блок), бік)

    def test_краї_версій_з_даних_слів(self):
        """Числа країв — крайні блоки самих слів: зміняться дані слів, зміняться й краї."""
        _, теплий, холодний = колір_тон._ВЕРСІЇ["red"]
        self.assertAlmostEqual(теплий, min(map(_тон, БЛОКИ["brick"])), delta=0.1)
        self.assertAlmostEqual(холодний, max(map(_тон, БЛОКИ["raspberry"])), delta=0.1)
        _, теплий, холодний = колір_тон._ВЕРСІЇ["blue"]
        self.assertAlmostEqual(теплий, max(map(_тон, БЛОКИ["turquoise"])), delta=0.1)
        self.assertAlmostEqual(холодний, min(map(_тон, БЛОКИ["navy"])), delta=0.1)
        фуксія, слива = ([_тон(б) for б in БЛОКИ[с] if колір_тон.сім_я_кольору(ВІДТІНКИ[б]["lab"])[0] == "violet"]
                         for с in ("fuchsia", "plum"))
        self.assertLess(max(слива), колір_тон._ФУКСІЯ)
        self.assertLessEqual(колір_тон._ФУКСІЯ, min(фуксія))

    def test_фіолетовій_версій_корпус_не_назвав(self):
        """Слива й бузкова не теплі й не холодні; волошкова поруч із фіолетовою — холодна синя, фуксія — холодна червона."""
        for блок in ("deep_reddish_purple", "dark_purple", "light_violet", "vivid_violet"):
            self.assertEqual(колір_тон.сім_я_і_бік(ВІДТІНКИ[блок]["lab"]), ("violet", None), блок)
        self.assertEqual((_бік("brilliant_purplish_blue"), _бік("dark_purplish_blue"), _бік("vivid_reddish_purple")),
                         ("холодна",) * 3)

    def test_між_версіями_бік_невідомий_і_річ_не_чужа(self):
        for блок in ("strong_red", "strong_blue"):
            сім_я, _ = колір_тон.сім_я_і_бік(ВІДТІНКИ[блок]["lab"])
            _, теплий, холодний = колір_тон._ВЕРСІЇ[сім_я]
            середина = (теплий + холодний) / 2 if сім_я == "blue" else (теплий + холодний + 360) / 2 % 360
            точка = lab_з_lch(*lch(ВІДТІНКИ[блок]["lab"])[:2], середина)
            for бік in ("тепла", "холодна"):
                self.assertEqual(колір_тон.у_боках_палітри(точка, (бік,)), "так", (блок, бік))


class БікОчей(unittest.TestCase):
    """R-COL-16: бік очей — вісь b*, якою міряють і річ; розходяться відтінки сім'ї — мовчимо."""

    @staticmethod
    def _бік(код):
        о = face_features.очі_оцінки({face_features.ПОЛЕ_ОЦІНКИ_ОЧЕЙ: {"код": код, "hex": None}})
        б = face_features._бік_оцінки_очей(о)
        return б["бік"] if б["вхід"] else None

    def test_бік_сімей(self):
        self.assertEqual({к: self._бік(к) for к in ("blue", "brown", "green", "grey")},
                         {"blue": -1, "brown": 1, "green": None, "grey": None})


if __name__ == "__main__":
    unittest.main()
