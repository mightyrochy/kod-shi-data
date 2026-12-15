"""Acceptance examples on previously saved observations. No image models needed."""
import unittest
from replay import load, profile, summarize


class ViewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frames, cls.sources = load()

    def test_crop(self):
        self.assertIsNone(profile(self.frames["bdress6-1"]))
        self.assertIsNone(summarize("bdress6", self.frames, self.sources))

    def test_second_view(self):
        result = summarize("adress2", self.frames, self.sources)
        self.assertEqual(result["frames"], [3, 4, 5, 6])
        self.assertGreater(result["middle"][0], 0)
        self.assertLess(result["middle"][1], 1)

    def test_flat_lay(self):
        self.assertIsNone(profile(self.frames["bdress1-1"]))
        self.assertIsNone(profile(self.frames["bdress1-7"]))
        self.assertEqual(summarize("bdress1", self.frames, self.sources)["frames"], [2, 4, 5, 6])

    def test_side_panel(self):
        result = summarize("bdress5", self.frames, self.sources)
        self.assertLess(result["middle"][1], 0.5)
        self.assertGreater(result["lower"][0], 1)

    def test_no_shirt_as_dress(self):
        with self.assertRaises(ValueError):
            summarize("btop1", self.frames, self.sources)


if __name__ == "__main__":
    unittest.main()
