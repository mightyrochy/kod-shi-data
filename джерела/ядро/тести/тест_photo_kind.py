"""A photo may identify the kind even if the stored record does not have it."""
import unittest

from ядро import річ as items
from ядро.назва_з_запису import назва as label


class PhotoKind(unittest.TestCase):
    def record(self, **fields):
        """Saved record without the kind of the piece."""
        return {"slot": "top", "description": "Black suit vest, sleeveless and buttoned at the front.",
                "code": {"colour": [{"shade": "black"}], **fields}}

    def read(self, photo_kind, **fields):
        photo = {"слот": "верх", "вид": photo_kind, "мітки_речі": self.record(**fields)}
        return items.запис_фото(photo)["код"]

    def test_worn_as_top(self):
        for kind in ("vest", "cardigan"):
            with self.subTest(kind=kind):
                self.assertEqual(self.read(kind).get("kind"), kind)

    def test_previously_saved_vest(self):
        photo = {"слот": "верх", "ід": "ф1·2", "вид": "vest", "мітки_речі": self.record()}
        item = items.з_фото(photo)
        self.assertEqual(item.слот, "верх")
        self.assertEqual(getattr(item.код.get("kind"), "значення", None), "vest")
        self.assertIn("чорний жилет", label(item).values())
        self.assertNotIn("kind", photo["мітки_речі"]["code"])

    def test_no_overwrite_or_guess(self):
        for kind in ("sandals", "unknown", "custom", ["vest"]):
            self.assertNotIn("kind", self.read(kind))
        self.assertEqual(self.read("vest", kind="shirt")["kind"], "shirt")

    def test_user_correction_wins(self):
        photo = {"слот": "верх", "ід": "p", "вид": "shirt", "виправлено": ["вид"],
                 "мітки_речі": self.record(kind="vest")}
        self.assertEqual(items.запис_фото(photo)["код"]["kind"], "shirt")
        photo["виправлено"] = ["колір"]
        photo["мітки_речі"]["code"].update(colour_name="black", colour_placements=[
            {"role": "ground", "part": "body", "shade": "black"}])
        code = items.запис_фото(photo)["код"]
        self.assertTrue({"colour", "colour_name", "colour_placements"}.isdisjoint(code))
        self.assertEqual(code["kind"], "vest")
