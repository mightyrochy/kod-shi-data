"""No network or live models."""
from unittest import TestCase, main

import numpy as np
import torch

from data import folds, split, records
from gaps import draw, missing
from point import losses
from propose import Reviewer
from replay import parse
from train import Detector


class Method(TestCase):
    def test_hold_out_shop_and_duplicates(self):
        rows = {k: {"hash": d} for k, d in [("a@one", "1"), ("b@one", "2"), ("c@two", "2"), ("d@three", "4")]}
        groups = folds(rows)
        train, test = split(rows, groups, groups["b@one"])
        self.assertEqual(test, ["a@one", "b@one"])
        self.assertEqual(train, ["d@three"])

    def test_preserve_negative_uncertain_and_component(self):
        row = {"код": {"sleeve_length": records.НЕВІДОМО, "hood": "none",
                       "length": {records.НЕ_ПЕВНИЙ: ["waist", "hip"]}}}
        self.assertEqual(list(missing(row, ["hood", "length", "sleeve_length", "neckline.shape"])), ["sleeve_length"])

    def test_blind_draw_is_order_independent(self):
        candidates = [dict(field="length", key=str(i), drop=4) for i in range(9)]
        self.assertEqual(list(draw(candidates)), list(draw(reversed(candidates))))
        self.assertEqual(len(list(draw(candidates))), 4)

    def test_numpy_and_torch_agree(self):
        torch.manual_seed(6058)
        model = Detector(2, 2).eval()
        x = torch.randn(1, 9, 384)
        normalized = torch.nn.functional.layer_norm(x, (384,))
        scores, at = model(normalized, torch.ones((1, 9), dtype=torch.bool), torch.tensor([1]))
        reader = Reviewer.__new__(Reviewer)
        reader.weights = {k: v.numpy() for k, v in model.state_dict().items()}
        reader.slots = ["a", "b"]
        reader.labels = [("field", "one"), ("field", "two")]
        reader.columns = {"field": [0, 1]}
        result = reader.predict(x[0].numpy(), np.arange(9), "b", ["field"])["field"]
        self.assertAlmostEqual(result["score"], scores.sigmoid().max().item(), places=5)
        self.assertEqual(result["sentence"], at[0, scores.argmax()].item())

    def test_answer_requires_right_source_and_null_competes(self):
        sentences = torch.tensor([[0, 1, -1]])
        right = torch.tensor([[[8.], [-3.], [30.]]])
        wrong = torch.tensor([[[-3.], [8.], [30.]]])
        absent = torch.full_like(right, -5.)
        answer, null = torch.tensor([[0, 0]]), torch.tensor([[-1, -1]])
        self.assertLess(losses(right, sentences, answer), losses(wrong, sentences, answer))
        self.assertLess(losses(absent, sentences, null), losses(right, sentences, null))
        self.assertLess(losses(right, sentences, answer), .01)

    def test_citation_must_be_present_and_visible(self):
        source = ["A dress.", "The cuffs end at the wrists.", "Blue background."]
        row = {"field": "sleeve_length", "sentence": 2}
        reply = ("wrist", "1", "at the wrists")
        self.assertFalse(parse(reply, row, source, quoted=True, short=True))
        self.assertEqual(parse(reply, row, source, quoted=True), ("wrist", 1))
        self.assertFalse(parse(("wrist", "0", "at the wrists"), row, source, quoted=True))
        self.assertFalse(parse(("long", "1", "wrists"), row, source, quoted=True))


if __name__ == "__main__":
    main()
