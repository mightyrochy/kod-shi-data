"""Colour locations survive both input paths and are distinct from whole-item proportions."""
import json
import unittest

from ядро import барви_складу as colours, запис as records, записи_речей as catalog, річ as items
from ядро.item_record import decode, encode
from ядро import величини as _quantities  # noqa: F401
from ядро.тести.тест_палітра_рисунка import _БАРВА as DOMINANT, _перевірити as check


def read(record):
    return items.читати({"id": "item", "слот": record["місце"], "мітки_речі": record})


class ColourPlacements(unittest.TestCase):
    def test_stripes_keep_their_own_colour(self):
        record = catalog.записи()["ж-02530@sunwin-store.com"]
        item = read(decode(encode(record)))
        palette = item.код.get("colour")
        self.assertIsNotNone(palette)
        self.assertEqual([row["shade"] for row in palette.значення], ["yellowish_white", "moderate_brown"])
        roles = {(row["shade"], row["role"]) for row in colours.placements(item)}
        self.assertIn(("yellowish_white", "ground"), roles)
        self.assertIn(("moderate_brown", "motif"), roles)

    def test_reversible_scarf(self):
        record = catalog.записи()["ж-16637@wearme.ua"]
        faces = {p["part"]: (p["shade"], p["item_share"]) for p in colours.placements(read(record))}
        self.assertEqual(faces["face_a"], ("light_brownish_gray", 0.5))
        self.assertEqual(faces["face_b"], ("moderate_brown", 0.5))

    def test_wardrobe_preserves_multiple_roles_and_unknown_name(self):
        code = {"kind": "dress", "colour": [{"shade": "black", "share": 0.6}, {"shade": "white", "share": 0.4}],
                "colour_placements": [{"role": "ground", "shade": "black", "part": "body"},
                                      {"role": "trim", "shade": "black", "part": "cuff"},
                                      {"role": "motif", "shade": "white", "part": "body"},
                                      {"role": "detail", "name": "pewter", "part": "belt"}]}
        description = "Black dress with white flowers, black cuff edging and a pewter belt."
        prompt = records.підказка_фактів(description, "сукня")
        self.assertIn("colour_placements", json.loads(prompt.split("Vocabulary: ")[1].splitlines()[0])["code"])
        record = records.з_опису(description, json.dumps({"code": code}), "сукня")
        item = read(decode(encode(record)))
        rows = colours.placements(item)
        self.assertEqual([row.get("item_share") for row in rows], [0.6, 0.6, 0.4, None])
        self.assertTrue(all("share" not in row for row in rows))
        self.assertEqual(rows[-1]["name"], "pewter")
        self.assertNotIn("shade", rows[-1])
        self.assertEqual(len(item.код["colour"].значення), 2)

    def test_print_dominant_excludes_separate_trim(self):
        record = {"місце": "верх", "код": {
            "colour": [{"shade": "white", "share": .5}, {"shade": "vivid_red", "share": .3},
                       {"shade": "black", "share": .2}],
            "print": [{"motif": "floral", "contrast": "high", "placement": "all_over"}],
            "colour_placements": [{"shade": "white", "role": "trim", "part": "hem"},
                                  {"shade": "vivid_red", "role": "ground", "part": "body"},
                                  {"shade": "black", "role": "motif", "part": "body"}]}}
        decision = check(read(record))[DOMINANT]
        self.assertEqual(decision.іди, ("item",))
        self.assertEqual(decision.стан()["стан"], "суджено")
        record["код"]["colour_placements"].append({"shade": "white", "role": "motif", "part": "body"})
        self.assertEqual(check(read(record))[DOMINANT].стан()["стан"], "немає_входу")
        locations = record["код"]["colour_placements"]
        locations[0]["share"], locations[-1]["share"] = .4, .1
        self.assertEqual(check(read(record))[DOMINANT].іди, ("item",))

    def test_shoe_upper_recovered_from_description(self):
        row = catalog.записи()["ж-09095@favoriteshoes.com.ua"]
        item = read(row)
        self.assertEqual(item.код["colour"].значення[0]["shade"], "black")
        self.assertIn(("upper", "black"), [(p["part"], p.get("shade")) for p in colours.placements(item)])

    def test_belt_is_not_another_print_shade(self):
        row = catalog.записи()["ж53-e9b42663beaeed223056@yulashop.com.ua"]
        item = read(row)
        belt = next(p for p in colours.placements(item) if p["part"] == "belt")
        self.assertEqual(belt["shade"], "black")
        self.assertNotIn("item_share", belt)
        palette = item.код["colour"].значення
        self.assertEqual(colours.print_shares(item, palette), [p["share"] for p in palette])

    def test_unassigned_area_may_change_the_dominant_shade(self):
        record = {"місце": "верх", "код": {
            "colour": [{"shade": "vivid_red", "share": .6}, {"shade": "white", "share": .4}],
            "print": [{"motif": "floral", "contrast": "high", "placement": "all_over"}],
            "colour_placements": [{"shade": "vivid_red", "role": "ground", "part": "body", "share": .1},
                                  {"shade": "white", "role": "motif", "part": "body", "share": .4}]}}
        for amount in (.1, .4, .7):
            with self.subTest(amount=amount):
                record["код"]["colour_placements"][0]["share"] = amount
                self.assertEqual(check(read(record))[DOMINANT].стан()["стан"], "немає_входу")
        record["код"]["colour_placements"][0]["share"] = .5
        self.assertEqual(check(read(record))[DOMINANT].іди, ("item",))
