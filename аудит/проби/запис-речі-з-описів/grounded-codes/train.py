"""Train one shared multiple-instance classifier. Each item supplies weak labels only."""
from collections import Counter, defaultdict
from pathlib import Path
import random
import sys
import time

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from data import dataset, folds, load, split


class Detector(nn.Module):
    def __init__(self, outputs, slots):
        super().__init__()
        self.projection = nn.Sequential(nn.Linear(384, 128), nn.GELU(), nn.Dropout(.1))
        self.local = nn.Linear(128, outputs, bias=False)
        self.global_view = nn.Linear(128, outputs)
        self.place = nn.Embedding(slots, outputs)
        nn.init.zeros_(self.place.weight)
        nn.init.constant_(self.global_view.bias, -2)

    def forward(self, x, mask, slot):
        hidden = self.projection(x)
        scores = self.local(hidden)
        peak, at = scores.masked_fill(~mask[:, :, None], -1e4).max(dim=1)
        pooled = (hidden * mask[:, :, None]).sum(1) / mask.sum(1, keepdim=True)
        return peak + self.global_view(pooled) + self.place(slot), at


def vocabulary(rows, train, minimum=20):
    counts = Counter((field, label) for key in train
                     for field, values in rows[key]["values"].items() for label in values)
    return sorted(c for c in counts if counts[c] >= minimum)


def targets(rows, train, codes):
    lookup = defaultdict(dict)
    for i, (name, value) in enumerate(codes):
        lookup[name][value] = i
    answer = np.zeros((len(train), len(codes)), dtype=np.float32)
    weight = np.zeros_like(answer)
    for i, key in enumerate(train):
        for name, values in rows[key]["values"].items():
            options = lookup.get(name)
            if not options:
                continue
            # Silence is weaker evidence than a different explicit value.
            weight[i, list(options.values())] = 1 if values else .15
            for value in values:
                if value in options:
                    answer[i, options[value]] = 1
    return torch.from_numpy(answer), torch.from_numpy(weight)


def batches(keys, offsets, rng=None):
    order = sorted(range(len(keys)), key=lambda i: offsets[keys[i]][1] - offsets[keys[i]][0])
    if rng is not None:
        # Shuffle locally before bucketing to avoid excess padding.
        for i in range(0, len(order), 1024):
            group = order[i:i+1024]
            rng.shuffle(group)
            order[i:i+1024] = group
    groups = [order[i:i+128] for i in range(0, len(order), 128)]
    if rng is not None:
        rng.shuffle(groups)
    return groups


def batch(keys, indices, offsets, slots, x):
    group = [keys[i] for i in indices]
    lo, hi = torch.tensor([offsets[k] for k in group]).T
    positions = torch.arange((hi - lo).max())[None, :] + lo[:, None]
    mask = positions < hi[:, None]
    positions[~mask] = 0
    return x[positions], mask, torch.tensor([slots[k] for k in group]), lo


def fit(rows, train, test, features, folder, epochs):
    raw, offsets, sentence = features
    vocab = vocabulary(rows, train)
    mapping = sorted(set(str(rows[k]["slot"]) for k in train))
    slots = {k: mapping.index(str(r["slot"])) if str(r["slot"]) in mapping else len(mapping) for k, r in rows.items()}
    x = F.layer_norm(torch.from_numpy(raw).float(), (384,))
    model = Detector(len(vocab), len(mapping)+1)
    opt = torch.optim.AdamW(model.parameters(), lr=.005)
    targets_all, weights = targets(rows, train, vocab)
    rng = random.Random(6058)
    print("training", len(train), len(test), len(vocab), flush=True)
    for epoch in range(epochs):
        start = time.time()
        model.train()
        total = 0.
        if epoch == epochs - 2:
            opt.param_groups[0]["lr"] *= .4
        for ids in batches(train, offsets, rng):
            inputs, mask, slot, _ = batch(train, ids, offsets, slots, x)
            logits, _ = model(inputs, mask, slot)
            loss = F.binary_cross_entropy_with_logits(logits, targets_all[ids], weight=weights[ids], reduction="sum")
            loss = loss / weights[ids].sum().clamp_min(1.)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            total += loss.item()
        print("epoch", epoch, round(total, 3), round(time.time()-start, 2), flush=True)
    model.eval()
    probs = np.empty((len(test), len(vocab)), np.float16)
    support = np.empty_like(probs, dtype=np.int16)
    with torch.inference_mode():
        for ids in batches(test, offsets):
            inputs, mask, slot, base = batch(test, ids, offsets, slots, x)
            scores, at = model(inputs, mask, slot)
            probs[ids] = scores.sigmoid().numpy()
            support[ids] = sentence[(base[:, None] + at).numpy()]
    folder.mkdir(exist_ok=True, parents=True)
    np.savez(folder / "predictions.npz", ids=test, codes=vocab, probs=probs, support=support)
    np.savez(folder / "model.npz", slots=mapping, codes=vocab, **{k: v.numpy() for k, v in model.state_dict().items()})


def run(cache, output, epochs, selection):
    torch.set_num_threads(3)
    rows = dataset()
    features = load(cache, rows)
    if set(features[1]) != rows.keys():
        raise ValueError("Incomplete embedding cache")
    groups = folds(rows)
    for fold in selection:
        torch.manual_seed(6058)
        train, test = split(rows, groups, int(fold)) if fold != "all" else (list(rows), [])
        fit(rows, train, test, features, output / fold, epochs)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4:])
