"""Incompatible observations about the same feature must reach the rule reader."""
import json
import unittest

from ядро import записи_речей, річ
from ядро.поняття import НЕ_ПЕВНИЙ


def read(primary, alternative, slot="верхній_шар", parts=None):
    code = {"kind": "coat", "front_closure": primary}
    if parts:
        code.update(kind="set", parts=parts)
    record = {"місце": slot, "код": code, "повний_запис": True, "опис": "One button row visible.",
              "крамниця_каже": {"front_closure": alternative}}
    rows = записи_речей.вкласти([{"id": "1", "слот": slot}], {"1": record})
    row = json.loads(json.dumps(rows[0]))
    return row["мітки_речі"], річ.читати(row)


class ItemConflicts(unittest.TestCase):
    def test_conflicting_fastening_preserves_both_sources(self):
        for first, second in (("single_breasted", "double_breasted"), ("double_breasted", "single_breasted")):
            saved, item = read(first, second)
            self.assertEqual(saved["код"]["front_closure"], first)
            self.assertEqual(saved["крамниця_каже"]["front_closure"], second)
            fact = item.код["front_closure"]
            self.assertEqual(fact.значення, НЕ_ПЕВНИЙ)
            self.assertEqual(fact.межі, (first, second))
            self.assertEqual(fact.з_чого, ("code.front_closure", "shop_says.front_closure"))

    def test_agreement_or_no_shop_answer(self):
        for other in ("single_breasted", "невідомо", None, [], "unlisted"):
            _, item = read("single_breasted", other)
            self.assertEqual(item.код["front_closure"].значення, "single_breasted")

    def test_set_does_not_inherit_a_parent_disagreement(self):
        _, item = read("single_breasted", "double_breasted", "комплект",
                       [{"kind": "jacket", "front_closure": "single_breasted"}, {"kind": "trousers"}])
        self.assertNotIn("front_closure", item.код)
        jacket, trousers = річ.частини(item)
        self.assertEqual(jacket.код["front_closure"].значення, "single_breasted")
        self.assertNotIn("front_closure", trousers.код)
