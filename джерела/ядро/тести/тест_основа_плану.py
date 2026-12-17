"""Межі вибору основи за K-COL-03 і K-PAL-06 однакові до відповіді й після неї."""
from unittest import TestCase

import вибір_дня as вибір
from ядро import кольори_схеми as кс, палітра_дня
from ядро.відтінки import ВІДТІНКИ
from ядро.тести.тест_вибір_дня import _вхід, _крок2


class ОсноваПлану(TestCase):
    def test_відома_схема_залишає_всі_нейтралі_включно_з_тоновими(self):
        вхід = _вхід(схема=кс.СХЕМА_АКЦЕНТ)
        дані = вибір.дані_промпта(вибір.перелік(вхід))
        self.assertEqual({б["id"] for б in дані["bases"]},
                         {код for код in ВІДТІНКИ if кс.нейтраль_коду(код).роль == "так"})
        self.assertTrue(any(б["families"] for б in дані["bases"]))

    def test_відкинута_основа_не_доходить_до_екрана_й_складання(self):
        for схема, код, гама in (("neutrals_plus_accent", "light_pink", "medium"),
                                  ("neutrals_plus_accent", "strong_blue", "vivid"),
                                  ("tonal", "moderate_red", "vivid")):
            with self.subTest(схема=схема, код=код):
                р = _крок2(_вхід(), scheme=схема, base=код, accent="blue", saturation=гама,
                           base_reasons=["why_her_eyes"])
                план = р["вибір"]
                self.assertNotIn("база", план["вибір_кольору"])
                self.assertNotIn("base", план["причини"])
                self.assertFalse(any(з.get("code") == "stylist_chose_base" for з in р["повідомлення"]["statements"]))
                self.assertEqual(план["обрала"]["saturation"], "stylist")
                if схема == "neutrals_plus_accent":
                    self.assertEqual(план["сім_я_акценту"], "blue")
                    self.assertEqual(план["схема"], кс.СХЕМА_АКЦЕНТ)

    def test_її_чип_виконує_роль_акценту_й_залишається_її(self):
        її = {"база": "light_pink", "база_hex": ВІДТІНКИ["light_pink"]["hex"], "обрала": {"base": "her"}}
        крок = _крок2(_вхід(вибір_кольору=її), scheme="neutrals_plus_accent", base="black",
                       accent="blue", saturation="medium")["вибір"]
        вибране = крок["вибір_кольору"]
        self.assertEqual(вибране["база"], її["база"])
        кольори = палітра_дня.кольори_вибору(крок["схема"], вибране, крок["сім_я_акценту"])
        self.assertTrue(кольори["обраний_акцент"])
        self.assertEqual(кс.клас_коду(кольори, її["база"]), кс.АКЦЕНТ)
