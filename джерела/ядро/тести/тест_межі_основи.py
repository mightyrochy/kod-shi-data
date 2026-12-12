"""Початкові відповіді про основу з журналу каталогу, включно з парою можливих відтінків."""
import json
import unittest
from copy import deepcopy

from ядро import запис, записи_речей, річ
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ

ВАРІАНТИ = ["light_grayish_brown", "light_brown"]
ПАЛІТРА = [{"shade": {"uncertain": ВАРІАНТИ}, "share": 0.75}, {"shade": "white", "share": 0.25}]


class МежіОснови(unittest.TestCase):
    def перевірити(self, товар):
        self.assertEqual(товар.поля["колір"].значення, НЕ_ПЕВНИЙ)
        self.assertEqual(товар.поля["колір"].межі["відтінки"], tuple(ВАРІАНТИ))

    def test_каталог_і_повторне_вкладення(self):
        сире = {"місце": "верх", "код": {"colour": НЕВІДОМО, "kind": "pullover"},
                "повний_запис": True, "названі_кольори": ПАЛІТРА}
        копія = deepcopy(сире)
        рядки = [{"id": "ж-03379@sunwin-store.com", "слот": "верх", "мітки_речі": сире}]
        for _ in range(2):
            рядки = записи_речей.вкласти(рядки, {})
            self.перевірити(річ.читати(рядки[0]))
        self.assertEqual(сире, копія)

    def test_гардероб_і_картка(self):
        дані = json.dumps({"code": {"kind": "pullover", "colour": ПАЛІТРА}})
        for картка in (False, True):
            з = запис.з_опису("A brown pullover with white trim.", дані, "верх", картка=картка)
            self.перевірити(річ.читати({"id": "1", "слот": "верх", "мітки_речі": з}))
            self.assertEqual(з["слова"]["code"]["colour"], ПАЛІТРА)

    def test_невідомий_кандидат_не_робить_іншого_певним(self):
        for коди in (["black", "not_a_shade"], ["black", "black"], ["white"]):
            колір = [{"shade": {"uncertain": коди}}, {"shade": "white"}]
            в, _ = запис.поле_факту("colour", колір, "верх")
            self.assertIn(в, (None, НЕВІДОМО))

    def test_не_замінювати_уточнений_код(self):
        колір = [{"shade": "black", "share": 1}]
        сире = {"місце": "верх", "код": {"kind": "pullover", "colour": колір}, "названі_кольори": ПАЛІТРА}
        товар, = записи_речей.вкласти([{"id": "1", "слот": "верх"}], {"1": сире})
        self.assertEqual(річ.читати(товар).поля["колір"].значення["color"], "black")
