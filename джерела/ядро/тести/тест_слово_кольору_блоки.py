"""Слово її кольору → блоки словника відтінків: одна відповідь у доборі, суді й названій речі (#6438, група C)."""
from unittest import TestCase

from словник_кольору import СЛОВО

from ядро.відтінки import ВІДТІНКИ
from ядро.слово_кольору import БЛОКИ_СЛОВА, НЕ_КОЛІР, блоки_відмови, блоки_коду, слово_судиться


class СловоКольоруБлоки(TestCase):
    def test_кожне_слово_словника_судить_або_назване_не_кольором(self):
        """Слово кольору, яке знає словник, має свої блоки або назване не кольором."""
        без_суду = [к for к in СЛОВО if not слово_судиться(СЛОВО[к]) and СЛОВО[к] not in НЕ_КОЛІР]
        self.assertEqual(без_суду, [])
        self.assertEqual({СЛОВО[к] for к in ("silvery", "golden", "pearly")}, set(НЕ_КОЛІР))

    def test_блоки_існують_і_слово_або_судить_або_не_колір(self):
        for слово, блоки in БЛОКИ_СЛОВА.items():
            with self.subTest(слово=слово):
                self.assertTrue(блоки)
                self.assertFalse(блоки - set(ВІДТІНКИ), блоки - set(ВІДТІНКИ))
                self.assertNotIn(слово, НЕ_КОЛІР)

    def test_темно_синій_має_свої_блоки(self):
        self.assertEqual(блоки_коду("navy"), ("dark_blue", "blackish_blue", "dark_purplish_blue"))

    def test_хочу_блакитне_без_сірого_сіро_блакитне_лишає(self):
        self.assertIn("light_bluish_gray", блоки_відмови("grey"))
        self.assertNotIn("light_bluish_gray", блоки_відмови("grey", ("light_blue",)))

    def test_межове_знімає_відмова_а_прохання_не_бере(self):
        """Описи фото звуть light_bluish_gray сірим у 13 % речей, а блакитним у 86 %; ці два рожеві — рожевим в 11 %,
        кремовим у 80 %. Хоче сірий светр — блакитного не дістає."""
        for код, блок in (("grey", "light_bluish_gray"), ("pink", "light_yellowish_pink"),
                          ("pink", "pale_yellowish_pink")):
            with self.subTest(код=код, блок=блок):
                self.assertIn(блок, блоки_відмови(код))
                self.assertNotIn(блок, блоки_коду(код))
