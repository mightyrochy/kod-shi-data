"""Offline checks of the saved experiment."""
import unittest

from replay import load, predict, project, propose
from supplement import extra


class Test(unittest.TestCase):
    def test_sources(self):
        data, vectors = load()
        self.assertEqual(vectors.shape, (599, 5, 384))
        self.assertEqual(sum(row["split"] == "test" for row in data), 108)
        self.assertEqual(len({r["sha256"] for r in data}), len(data))
        shops = {}
        for row in data:
            key = row["id"].split("@")[1]
            self.assertEqual(shops.setdefault(key, row["split"]), row["split"])

    def test_ranges(self):
        self.assertEqual(project("sleeves", "wrist–hand"), "long")
        self.assertIsNone(project("sleeves", "elbow–below_elbow"))
        self.assertIsNone(project("sleeves", "none"))
        self.assertIsNone(project("motif", None))

    def test_extra(self):
        counts = extra()
        self.assertEqual(sum(c["total"] for c in counts.values()), 108)

    def test_single(self):
        data, vectors = load()
        results = predict(data, vectors)
        for slot in ("dress", "top", "outer", "shoes"):
            i = next(i for i, r in enumerate(data) if r["slot"] == slot and r["split"] == "test")
            single = propose(slot, vectors[i])
            self.assertEqual(single, {t: {"candidates": list(v[2])} for (k, t), v in results.items()
                                      if k == data[i]["key"]})

    def test_no_test_labels(self):
        data, vectors = load()
        before = predict(data, vectors)
        self.assertEqual(len(before), 351)
        for row in data:
            if row["split"] == "test":
                row.pop("labels")
        self.assertEqual(predict(data, vectors), before)


if __name__ == "__main__":
    unittest.main()
