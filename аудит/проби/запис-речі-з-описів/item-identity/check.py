import unittest
from replay import read_views, rank


class Identity(unittest.TestCase):
    def test_without_target(self):
        gallery, queries = read_views()
        self.assertEqual((len(gallery), len(queries)), (707, 118))
        for item, matches in rank(gallery, queries, exclude=True):
            self.assertNotIn(item, [k for k, score in matches])

    def test_no_image_reuse(self):
        gallery, queries = read_views()
        self.assertTrue(queries.keys() <= gallery.keys())
        self.assertFalse({f for f, _ in gallery.values()} & {f for f, _ in queries.values()})


if __name__ == "__main__":
    unittest.main()
