"""Run locally with python check.py."""
from copy import deepcopy
import json
import unittest

from offers import HERE, feed, gallery, shop_image
from replay import compare, resolve


class SourceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = json.loads((HERE / "offers.json").read_text())
        cls.cards = {key: (url, sku, images) for key, url, sku, images in feed(cls.saved)}

    def test_only_specific_offer(self):
        url, sku, images = self.cards["dress02"]
        products = self.saved["dress02"]["products"]
        selected, = gallery(url, sku, products)
        self.assertNotEqual(selected, products[0]["image"])
        self.assertEqual(shop_image(selected), shop_image(images[1]))
        self.assertNotEqual(shop_image(selected), shop_image(images[-1]))
        self.assertFalse(gallery(url, "other", products))
        self.assertFalse(gallery(url + "&colour=red", sku, products))
        self.assertFalse(gallery(url.replace("twice.com.ua", "other.example"), sku, products))
        self.assertFalse(gallery(url, sku, products * 2))

    def test_variant_conflict_or_no_images(self):
        url, sku, _ = self.cards["dress02"]
        products = deepcopy(self.saved["dress02"]["products"])
        offer = products[0]["offers"]
        products[0]["offers"] = [offer, dict(offer, url=offer["url"].split("#")[0] + "#other")]
        self.assertFalse(gallery(url, sku, products))
        for image in ([], None, ["https://other.example/photo.jpg"]):
            products[0]["offers"] = dict(offer, image=image)
            self.assertFalse(gallery(url, sku, products))

    def test_replay(self):
        for key, (url, sku, images) in self.cards.items():
            selected = gallery(url, sku, self.saved[key]["products"])
            self.assertTrue(selected)
            self.assertTrue(any(shop_image(u) in set(map(shop_image, selected)) for u in images))
        self.assertEqual(resolve("A", "B"), "?")
        self.assertEqual(resolve("?", "A"), "A")
        self.assertEqual(resolve("A", "?"), "A")
        self.assertEqual(resolve("?", "?"), "?")
        for groups, count in (("SDX?", 144), ("S", 123)):
            views, methods = compare(groups)
            self.assertEqual(views["comparable"] + views["unresolved"], count)
            self.assertTrue(all(row.total() == count for row in methods.values()))


if __name__ == "__main__":
    unittest.main()
