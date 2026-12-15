"""A photo may identify the kind even if the description step cannot repeat it."""
import json
import unittest

import міст_річ as bridge
from ядро import річ as items
from ядро.назва_з_запису import назва as label


class PhotoKind(unittest.TestCase):
    def record(self, photo_kind, slot="top", **fields):
        request = {"опис_фото": "факти", "місце_речі": slot, "photo_kind": photo_kind,
                   "опис_речі": "Black suit vest, sleeveless and buttoned at the front.",
                   "відповідь_моделі": json.dumps({"code": {"colour": [{"shade": "black"}], **fields}})}
        return json.loads(bridge.річ_з_фото(request))["мітки_речі"]

    def test_worn_as_top(self):
        for kind in ("vest", "cardigan"):
            with self.subTest(kind=kind):
                record = self.record(kind)
                self.assertEqual(record["slot"], "top")
                self.assertEqual(record["code"].get("kind"), kind)

    def test_previously_saved_vest(self):
        photo = {"слот": "верх", "ід": "ф1·2", "вид": "vest", "мітки_речі": self.record(None)}
        item = items.з_фото(photo)
        self.assertEqual(item.слот, "верх")
        self.assertEqual(getattr(item.код.get("kind"), "значення", None), "vest")
        self.assertIn("чорний жилет", label(item).values())
        self.assertNotIn("kind", photo["мітки_речі"]["code"])

    def test_no_overwrite_or_guess(self):
        for kind in ("sandals", "unknown", "custom", ["vest"]):
            self.assertNotIn("kind", self.record(kind)["code"])
        self.assertEqual(self.record("vest", **{"kind": "shirt"})["code"]["kind"], "shirt")

    def test_user_correction_wins(self):
        photo = {"слот": "верх", "ід": "p", "вид": "shirt", "виправлено": ["вид"],
                 "мітки_речі": self.record("vest")}
        self.assertEqual(items.запис_фото(photo)["код"]["kind"], "shirt")
        photo["виправлено"] = ["колір"]
        photo["мітки_речі"]["code"].update(colour_name="black", colour_placements=[
            {"role": "ground", "part": "body", "shade": "black"}])
        code = items.запис_фото(photo)["код"]
        self.assertTrue({"colour", "colour_name", "colour_placements"}.isdisjoint(code))
        self.assertEqual(code["kind"], "vest")

    def test_invalid_reply_cannot_become_a_valid_record_from_type_alone(self):
        request = {"опис_фото": "факти", "місце_речі": "top", "photo_kind": "vest",
                   "опис_речі": "Black suit vest", "відповідь_моделі": "invalid"}
        self.assertNotIn("kind", json.loads(bridge.річ_з_фото(request))["мітки_речі"]["code"])
