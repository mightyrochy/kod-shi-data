"""Колір за частинами речі (`colour_placements`) доходить до читача обома шляхами запису й не плутається з частками
цілої палітри. Як суд читає розміщення (K-PAL-10), вирішує область «складання й суд»."""
import json
import unittest

from ядро import запис as records, записи_речей as catalog, річ as items
from ядро.item_record import decode, encode


def read(record):
    return items.читати({"id": "item", "слот": record["місце"], "мітки_речі": record})


def placements(item):
    факт = item.код.get("colour_placements")
    return tuple(факт.значення) if факт is not None else ()


class ColourPlacements(unittest.TestCase):
    def test_stripes_keep_their_own_colour(self):
        item = read(decode(encode(catalog.записи()["ж-02530@sunwin-store.com"])))
        self.assertEqual([row["shade"] for row in item.код["colour"].значення], ["yellowish_white", "moderate_brown"])
        roles = {(row["shade"], row["role"]) for row in placements(item)}
        self.assertIn(("yellowish_white", "ground"), roles)
        self.assertIn(("moderate_brown", "motif"), roles)

    def test_reversible_scarf(self):
        faces = {p["part"]: p["shade"] for p in placements(read(catalog.записи()["ж-16637@wearme.ua"]))}
        self.assertEqual((faces["face_a"], faces["face_b"]), ("light_brownish_gray", "moderate_brown"))

    def test_wardrobe_preserves_multiple_roles_and_unknown_name(self):
        code = {"kind": "dress", "colour": [{"shade": "black", "share": 0.6}, {"shade": "white", "share": 0.4}],
                "colour_placements": [{"role": "ground", "shade": "black", "part": "body"},
                                      {"role": "trim", "shade": "black", "part": "cuff"},
                                      {"role": "motif", "shade": "white", "part": "body"},
                                      {"role": "detail", "name": "pewter", "part": "belt"}]}
        description = "Black dress with white flowers, black cuff edging and a pewter belt."
        prompt = records.підказка_кодування(description, "сукня")
        self.assertIn(records._картка_поля("colour_placements"), prompt)
        self.assertNotIn("share", records._картка_поля("colour_placements"))
        item = read(decode(encode(records.з_опису(description, json.dumps({"code": code, "basis": {}}), "сукня"))))
        rows = placements(item)
        self.assertEqual([(row["part"], row["role"]) for row in rows],
                         [("body", "ground"), ("cuff", "trim"), ("body", "motif"), ("belt", "detail")])
        self.assertTrue(all("share" not in row for row in rows))
        self.assertEqual(rows[-1].get("name"), "pewter")
        self.assertEqual(len(item.код["colour"].значення), 2)

    def test_shoe_upper_recovered_from_description(self):
        item = read(catalog.записи()["ж-09095@favoriteshoes.com.ua"])
        self.assertEqual(item.код["colour"].значення[0]["shade"], "black")
        self.assertIn(("upper", "black"), [(p["part"], p.get("shade")) for p in placements(item)])

    def test_belt_is_its_own_placement(self):
        item = read(catalog.записи()["ж53-e9b42663beaeed223056@yulashop.com.ua"])
        belt = next(p for p in placements(item) if p["part"] == "belt")
        self.assertEqual(belt.get("shade") or belt.get("name"), "black")  # пояса нема в палітрі цілої речі


if __name__ == "__main__":
    unittest.main()
