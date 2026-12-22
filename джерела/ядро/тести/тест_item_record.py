"""Stored record format for the catalogue and the wardrobe."""
import json
import unittest

from ядро import запис, картка_речі
from ядро.item_record import SLOT_CODES, decode, encode
from ядро.тести.картки import відповідь


class ItemRecord(unittest.TestCase):
    def test_codes_are_english_and_quotes_are_literal(self):
        self.assertFalse(set(запис.МІСЦЯ) - set(SLOT_CODES))
        source = {"місце": "комплект", "опис": 'Shop tag: "верхній_шар".', "джерело_місця": "фото",
                  "код": {"parts": [{"kind": "coat", "slot": "верхній_шар", "insulation": "none",
                                     "colour": {"не_певний": ["white", "yellowish_white"]},
                                     "shop_measurements": [{"size": "М", "method": "невідомо"}]},
                                    {"kind": "chain", "slot": {"не_певний": ["кольє", "браслет"]}}]},
                  "джерела_частин": [{"kind": "coat", "крамниця": ["shop_measurements"]}]}
        saved = json.loads(json.dumps(encode(source)))
        coat, chain = saved["code"]["parts"]
        self.assertEqual(saved["slot"], "set")
        self.assertEqual(saved["description"], source["опис"])
        self.assertEqual(coat["slot"], "outerwear")
        self.assertEqual(coat["insulation"], "none")
        self.assertEqual(coat["colour"], {"uncertain": ["white", "yellowish_white"]})
        self.assertEqual(coat["shop_measurements"], [{"size": "М", "method": "unknown"}])
        self.assertEqual(chain["slot"], {"uncertain": ["collar_necklace", "bracelet"]})
        self.assertEqual(saved["part_sources"][0]["from_shop"], ["shop_measurements"])
        self.assertEqual(decode(saved), source)
        self.assertEqual(decode(source), source)

    def test_distinguish_bracelet_from_necklace_when_model_supplies_slot(self):
        cards = [відповідь(place, "chain", "gold") for place in ("bracelet", "collar_necklace")]
        record = картка_речі.запис("A matching necklace and bracelet.", картка_речі.прочитати({"items": cards}))
        self.assertEqual([p["slot"] for p in encode(record)["code"]["parts"]], ["bracelet", "collar_necklace"])
