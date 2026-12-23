"""Слово її кольору → блоки словника відтінків: одна відповідь у доборі, суді й названій речі (#6438, група C)."""
import json
from pathlib import Path
from unittest import TestCase

from словник_кольору import СЛОВО

from ядро import придатність, під_день, річ
from ядро.відтінки import ВІДТІНКИ
from ядро.поняття import Ситуація, Факт
from ядро.слово_кольору import (БЛОКИ_СЛОВА, НЕ_КОЛІР, блоки_коду, збіг_відмови, збіг_речі,
                                слово_судиться)
from ядро.тести.тест_величина_прохання import _для_прохання
from ядро.тести.тест_н2 import _запис

_КОДИ_ВІДМОВИ = json.loads(Path(__file__).parents[1].joinpath("дані", "ситуація_v1.json").read_text(
    encoding="utf-8"))["відмови"]["color_name"]["значення"]


def _рядок(блок):
    return _запис("top", "верх", мітки_речі={"місце": "верх", "код": {"kind": "top", "colour": [
        {"shade": блок, "share": 1}]}})


class СловоКольоруБлоки(TestCase):
    def test_кожен_код_відмови_судить_або_названий_не_кольором(self):
        """Код слова кольору, який бачить стилістка, не лишається відмовою без наслідку."""
        без_суду = [к for к in _КОДИ_ВІДМОВИ if not слово_судиться(СЛОВО[к]) and СЛОВО[к] not in НЕ_КОЛІР]
        self.assertEqual(без_суду, [])
        self.assertEqual({СЛОВО[к] for к in ("silvery", "golden", "pearly")}, set(НЕ_КОЛІР))

    def test_блоки_існують_і_слово_або_судить_або_не_колір(self):
        for слово, блоки in БЛОКИ_СЛОВА.items():
            with self.subTest(слово=слово):
                self.assertTrue(блоки)
                self.assertFalse(блоки - set(ВІДТІНКИ), блоки - set(ВІДТІНКИ))
                self.assertNotIn(слово, НЕ_КОЛІР)

    def test_добір_суд_і_названа_річ_читають_слово_однаково(self):
        """Річ у блоці слова — зняти, назвати й сказати про порушення; річ в іншому блоці — ні."""
        for код in _КОДИ_ВІДМОВИ:
            слово = СЛОВО[код]
            if слово not in БЛОКИ_СЛОВА:
                continue
            день = Ситуація(1, {"відмови": Факт({"колір": (код,)}, "її_слова", "без")})
            чужі = next(б for б in ("white", "black") if б not in БЛОКИ_СЛОВА[слово])
            for блок, очікувано in ((sorted(БЛОКИ_СЛОВА[слово])[0], True), (чужі, False)):
                with self.subTest(код=код, блок=блок):
                    рядок = _рядок(блок)
                    запис = річ.читати(рядок)
                    self.assertEqual(bool(під_день.відмова(запис, {"колір": (код,)})), очікувано)
                    self.assertEqual("outfit_contains_refused_item" in _для_прохання([запис], день), очікувано)
                    названа = придатність.зіставити_названу({"name": запис.назва, "her_wish": {}, "color": код},
                                                              [(рядок, запис)])
                    self.assertIs(названа, запис if очікувано else None)

    def test_відтінки_каталогу_знімає_відмова_а_її_річ_їх_не_дістає(self):
        """Описи фото звуть їх блакитним, темно-синім і кремовим (#7052, «слова_каталогу»): «без <слова>» їх знімає, а її
        темно-синя річ лишається тими самими відтінками."""
        for код, блок in (("light_blue", "light_bluish_gray"), ("light_blue", "pale_purplish_blue"),
                          ("navy", "deep_blue"), ("navy", "deep_purplish_blue"), ("cream", "pale_yellowish_pink"),
                          ("creamy", "light_yellowish_pink")):
            with self.subTest(код=код, блок=блок):
                self.assertTrue(під_день.відмова(річ.читати(_рядок(блок)), {"колір": (код,)}))
        self.assertEqual(блоки_коду("navy"), ("dark_blue", "blackish_blue", "dark_purplish_blue"))

    def test_хочу_блакитне_без_сірого_сіро_блакитне_лишає(self):
        запис = річ.читати(_рядок("light_bluish_gray"))
        self.assertTrue(збіг_відмови(запис, ("grey",)).можливий)
        self.assertFalse(збіг_відмови(запис, ("grey",), ("light_blue",)).можливий)

    def test_межове_знімає_відмова_а_прохання_не_бере(self):
        """Описи фото звуть light_bluish_gray сірим у 13 % речей, а блакитним у 86 %; ці два рожеві — рожевим в 11 %,
        кремовим у 80 %. Хоче сірий светр — блакитного не дістає."""
        for код, блок in (("grey", "light_bluish_gray"), ("pink", "light_yellowish_pink"),
                          ("pink", "pale_yellowish_pink")):
            with self.subTest(код=код, блок=блок):
                запис = річ.читати(_рядок(блок))
                self.assertFalse(збіг_речі(запис, (код,)).можливий)
                self.assertTrue(збіг_відмови(запис, (код,)).певний)
                self.assertNotIn(блок, блоки_коду(код))

    def test_слово_не_колір_колірного_збігу_не_дає(self):
        """«Срібний», «золотий», «перлинний» блоками ISCC не судяться: метал і блиск ведуть свої шляхи."""
        for код in ("silvery", "golden", "pearly"):
            for блок in ("light_gray", "medium_gray", "vivid_yellow", "white"):
                with self.subTest(код=код, блок=блок):
                    запис = річ.читати(_рядок(блок))
                    self.assertEqual(збіг_речі(запис, (код,)).можливий, False)

    def test_виміряна_точка_без_блоку_судиться_ділянкою_словника(self):
        """Колір речі лише з виміру фото (`lab`) — ділянка словника, найближча до точки; слово судить її блок."""
        from types import SimpleNamespace

        for код, слово_блок, чужий in (("black", "black", "white"), ("white", "white", "black"),
                                       ("navy", "dark_blue", "white")):
            запис = SimpleNamespace(код=None, поля={"колір": Факт({"lab": tuple(ВІДТІНКИ[слово_блок]["lab"])}, "фото")})
            with self.subTest(код=код):
                self.assertTrue(збіг_речі(запис, (код,)).можливий)
            чужа = SimpleNamespace(код=None, поля={"колір": Факт({"lab": tuple(ВІДТІНКИ[чужий]["lab"])}, "фото")})
            with self.subTest(код=код, чужий=чужий):
                self.assertFalse(збіг_речі(чужа, (код,)).можливий)
