"""Читання давнього запису кольору (`запис.поле_факту`): невідомий чи повторений відтінок пари не робить другий певним."""
import unittest

from ядро import запис
from ядро.поняття import НЕВІДОМО


class МежіОснови(unittest.TestCase):
    def test_невідомий_кандидат_не_робить_іншого_певним(self):
        for коди in (["black", "not_a_shade"], ["black", "black"], ["white"]):
            колір = [{"shade": {"uncertain": коди}}, {"shade": "white"}]
            в, _ = запис.поле_факту("colour", колір, "верх")
            self.assertIn(в, (None, НЕВІДОМО))


if __name__ == "__main__":
    unittest.main()
