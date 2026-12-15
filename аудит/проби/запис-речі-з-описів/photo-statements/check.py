import unittest

from observations import CHOICES, CLOTHES, ROOT, SHOES, groups, inline, numbered, project
from replay import SLOTS, verify


class Check(unittest.TestCase):
    def test_mapping(self):
        keys = set()
        prompt = (ROOT / "inline.txt").read_text()
        for name, options in (CLOTHES | SHOES).items():
            self.assertIn(f"[{name}: hidden | unclear | {' | '.join(options)}]", prompt)
            for ids in options.values():
                keys.update(ids.split())
        self.assertEqual(keys, CHOICES.keys())
        for target in SLOTS:
            for key, (_, _, sentence) in CHOICES.items():
                if key[0] in groups(target):
                    verify(key, target, sentence, project([key]), "fixture@shop")

    def test_hidden(self):
        text = ("Tucked. [Hem: hidden] [Sleeves: wrist] [Front neckline: unclear] "
                "[Pattern: flowers+foliage] The belt is white.")
        prose, choices, errors = inline(text, "top")
        self.assertFalse(errors)
        self.assertEqual(set(choices), {"S7", "P5", "P6"})
        self.assertIn("The belt is white.", prose)
        self.assertEqual(project(choices), {
            "sleeve_length": "wrist", "print": [{"motif": "floral"}, {"motif": "botanical"}]})

    def test_ambiguous(self):
        text = "[Hem: waist] [Hem: full hip] [Sleeves: long] [Pattern: plain+flowers]"
        _, choices, errors = inline(text, "dress")
        self.assertFalse(choices)
        self.assertEqual(len(errors), 4)

    def test_numbered(self):
        _, choices, errors = numbered("S7 H3 H4 P1 P2 T2\nBlack.", "top")
        self.assertTrue(errors)
        self.assertEqual(choices, ["S7"])

    def test_back(self):
        text = ("[Toes: exposed] [Toe outline: unclear] [Back of heel: strap only] "
                "[Upper edge: below ankle]")
        _, choices, errors = inline(text, "shoes")
        self.assertFalse(errors)
        self.assertEqual(project(choices), {"toe_opening": "open", "heel_opening": "open",
                                            "heel_back": "strap", "shoe_height": "foot"})


if __name__ == "__main__":
    unittest.main()
