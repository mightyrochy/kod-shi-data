"""Відповідь кодувальниці читає той самий розбір, що й будь-яку іншу: одна відповідь на річ, без другого читання."""
import json
import unittest

from міст_річ import річ_з_фото as bridge
from ядро import запис as records, річ as items
from ядро.item_record import encode


def wardrobe(code, slot="shoes", basis=None):
    request = {"опис_фото": "факти", "опис_речі": "An item.", "місце_речі": slot,
               "відповідь_моделі": json.dumps({"code": code, "basis": basis or {}})}
    return json.loads(bridge(request))


def read(record):
    return items.читати({"id": "test", "слот": record["місце"], "фото": ["test.jpg"], "мітки_речі": encode(record)})


class RecordEvidence(unittest.TestCase):
    def test_unreadable_value_is_kept_in_the_words_and_does_not_stop_the_answer(self):
        code = {"kind": "dress", "thickness": "thin–medium", "print": "none", "warmth": "blazing"}
        record = records.з_опису("A dress.", json.dumps({"code": code, "basis": {}}), "сукня")
        self.assertEqual(record["код"]["thickness"], "thin–medium")
        self.assertEqual(record["код"]["print"], "none")
        self.assertEqual(record["код"]["warmth"], "невідомо")
        self.assertEqual(record["слова"]["code"]["warmth"], "blazing")
        self.assertEqual(len(record["збої"]), 1)

    def test_material_is_visual_in_every_form(self):
        for value in ("leather", ["leather", "leather"], {"uncertain": ["leather", "leather"]},
                      {"value": "leather", "exact": "cowhide"}, {"type": "leather"}):
            with self.subTest(value=value):
                record = wardrobe({"kind": "boots", "material": value})
                self.assertEqual(record["мітки_речі"]["code"]["material"], {"uncertain": ["leather", "faux_leather"]})

    def test_exact_word(self):
        value = {"value": "smooth", "exact": "slick rubber"}
        first = records.з_опису("Boots.", json.dumps({"code": {"kind": "boots", "tread": value}}), "взуття")
        self.assertEqual(read(first).код["tread"].значення, "smooth")
        self.assertEqual(encode(first)["raw"]["code"]["tread"], value)

    def test_no_photo_measurements(self):
        field = {"motif": "stripes", "stripe_width_cm": 1, "scale": "large"}
        photo = wardrobe({"kind": "shirt", "print": [field]}, slot="top")["мітки_речі"]
        self.assertNotIn("stripe_width_cm", photo["code"]["print"][0])

    def test_shop_only_fields_are_not_written_by_the_coder(self):
        code = {"kind": "boots", "heel_cm": 6, "material": "leather", "insulation": {"filling": "fur"}}
        record = records.з_опису("Leather-like boots.", json.dumps({"code": code, "basis": {}}), "взуття")
        self.assertNotIn("heel_cm", record["код"])
        self.assertNotIn("insulation", record["код"])
        self.assertEqual(record["код"]["material"], {records.НЕ_ПЕВНИЙ: ["leather", "faux_leather"]})

    def test_hem_belongs_to_the_piece(self):
        # ж-04758@vmma.com.ua. A length of the whole set is no length of any piece: each piece is coded by its own request.
        first = {"kind": "set", "length": "waist–above_hip", "parts": [{"kind": "jacket"}, {"kind": "trousers"}]}
        response = wardrobe(first, slot="set")
        record = response["мітки_речі"]
        self.assertNotIn("length", record["code"])
        self.assertEqual(record["raw"]["code"]["length"], "waist–above_hip")
        self.assertEqual([part["номер"] for part in response["частини"]], [1, 2])
        self.assertIn("jacket", response["частини"][0]["промпт"])
        self.assertIn("trousers", response["частини"][1]["промпт"])

    def test_dependencies_follow_the_answer(self):
        record = wardrobe({"kind": "boots", "water_protection": "waterproof", "heel_opening": "open"})["мітки_речі"]
        self.assertEqual(record["code"]["water_protection"], "not_protected")

    def test_every_field_unknown_is_an_answer_not_a_gap(self):
        code = dict.fromkeys(records.поля_правил("верх"), "unknown")
        code.update(kind="shirt", colour_name="white", colour=[{"shade": "white"}])
        response = wardrobe(code, slot="top")
        self.assertNotIn("частини", response)
        self.assertEqual(response["мітки_речі"]["errors"], [])
