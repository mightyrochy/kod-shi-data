"""Rank questions for reading. No classifier result becomes an item fact."""
from pathlib import Path
import json
import sys

import numpy as np
from scipy.special import expit, ndtr

from data import questions, records
from encode import Encoder, embed, sentences


class Reviewer:
    def __init__(self, model):
        with np.load(model, allow_pickle=False) as archive:
            self.weights = dict(archive)
        self.slots = self.weights["slots"].tolist()
        self.labels = self.weights["codes"].tolist()
        self.columns = {}
        for i, (field, value) in enumerate(self.labels):
            self.columns.setdefault(field, []).append(i)

    def predict(self, features, indices, slot, fields):
        w = self.weights
        x = features.astype(np.float32)
        x = (x - x.mean(1, keepdims=True)) / np.sqrt(x.var(1, keepdims=True) + 1e-5)
        z = x @ w["projection.0.weight"].T + w["projection.0.bias"]
        hidden = z * ndtr(z)
        local = hidden @ w["local.weight"].T
        context = hidden @ w["global_view.weight"].T
        offset = w["global_view.bias"] + w["place.weight"][self.slots.index(slot) if slot in self.slots else -1]
        scores = local.max(0) + context.mean(0) + offset
        result = {}
        for name in fields:
            if name not in self.columns:
                continue
            best = max(self.columns[name], key=scores.__getitem__)
            at = int(indices[local[:, best].argmax()])
            keep = np.asarray(indices) != at
            # Mask pooled spans, not input words. Nearby vectors still see the sentence.
            drop = None
            if keep.any():
                other = local[keep, best].max() + context[keep, best].mean() + offset[best]
                drop = float(scores[best] - other)
            result[name] = dict(candidate=self.labels[best][1], score=float(expit(scores[best])),
                                sentence=at, drop=drop)
        return result


def review(text, slot, encoder, reviewer):
    internal = records.internal_slot(slot)
    if internal not in records.МІСЦЯ or not text.strip():
        raise ValueError("Expected a known slot and a non-empty English description")
    fields = [name for name, _ in questions() if internal in records.ПОЛЯ[name.split(".")[0]]["де"]]
    x, numbers = next(embed([text], encoder))
    return {"sentences": sentences(text), "review": reviewer.predict(x, numbers, internal, fields)}


if __name__ == "__main__":
    item = json.load(sys.stdin)
    print(json.dumps(review(item["description"], item["slot"], Encoder(Path(sys.argv[1])),
                            Reviewer(Path(sys.argv[2]))), ensure_ascii=False))
