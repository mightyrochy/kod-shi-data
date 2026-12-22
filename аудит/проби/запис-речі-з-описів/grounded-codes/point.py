"""Joint prediction of an answer AND a supporting sentence, or one shared null option."""
import json
from pathlib import Path
import sys

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from data import dataset, folds, load, split
from evaluate import additional, reader_labels


def pack(examples, features):
    raw, offsets, numbers = features
    keys = list(examples)
    counts = [offsets[k][1]-offsets[k][0] for k in keys]
    starts = torch.tensor([offsets[k][0] for k in keys])
    steps = torch.arange(max(counts))[None, :]
    valid = steps < torch.tensor(counts)[:, None]
    at = torch.where(valid, starts[:, None] + steps, 0).numpy()
    x = F.layer_norm(torch.from_numpy(raw[at]).float(), (384,))
    return x, torch.from_numpy(numbers[at]).long().masked_fill(~valid, -1)


def losses(scores, sentences, targets):
    # All codes compete with the SAME abstention. Only the cited sentence
    # may supply the positive score. A known answer elsewhere is a distractor.
    scores = scores.masked_fill((sentences < 0).unsqueeze(2), -1e4)
    gold, source = targets.T
    local = scores.gather(2, gold[:, None, None].clamp_min(0).expand(-1, scores.size(1), 1)).squeeze(2)
    selected = local.masked_fill(sentences != source[:, None], -1e4).amax(dim=1)
    logits = F.pad(scores.flatten(1), (1, 0), value=0.)
    return torch.logsumexp(logits, dim=1) - torch.where(gold < 0, 0., selected)


def fit(examples, train, test, x, sentences, save=None):
    fields = sorted({q for k in train for q, _, _ in examples[k]})
    options = {q: sorted({a for k in train for name, a, _ in examples[k] if name == q and a}) for q in fields}
    heads = [len(options[q]) for q in fields]
    positions = {k: i for i, k in enumerate(examples)}
    y = []
    for k in train:
        by_name = {q: (a, ix) for q, a, ix in examples[k]}
        item = []
        for name in fields:
            answer, indices = by_name[name]
            if answer and (not indices or indices[0] not in sentences[positions[k]]):
                raise ValueError((k, name, indices))
            item.append([options[name].index(answer), indices[0]] if answer else [-1, -1])
        y.append(item)
    targets = torch.tensor(y)
    ids = torch.tensor([positions[k] for k in train])
    model = nn.Sequential(nn.Linear(384, 96), nn.GELU(), nn.Dropout(.25), nn.Linear(96, sum(heads)))
    opt = torch.optim.AdamW(model.parameters(), lr=.005)
    for _ in range(14):
        for b in torch.randperm(len(train)).split(64):
            ix = ids[b]
            scores = model(x[ix]).split(heads, dim=2)
            loss = sum(losses(s, sentences[ix], targets[b, j]).mean() for j, s in enumerate(scores))
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
    model.eval()
    if save:
        np.savez(save, codes=[(q, a) for q in fields for a in options[q]],
                 **{name: tensor.numpy() for name, tensor in model.state_dict().items()})
    if not test:
        return
    with torch.no_grad():
        ids = torch.tensor([positions[k] for k in test])
        valid = sentences[ids]
        scores = model(x[ids]).masked_fill((valid < 0).unsqueeze(2), -1e4)
        for q, output in zip(fields, scores.split(heads, dim=2)):
            best, at = output.flatten(1).max(1)
            strength = best - torch.logsumexp(F.pad(output.flatten(1), (1, 0)), dim=1)
            for i, k in enumerate(test):
                j, c = divmod(at[i].item(), len(options[q]))
                yield k, q, options[q][c], int(valid[i, j]), float(best[i]), float(strength[i].exp())


def run(cache, out):
    torch.set_num_threads(2)
    refs = additional()
    readers = reader_labels()
    rows = dataset()
    groups = folds(rows)
    labels = {f for values in refs.values() for f, _, _ in values}
    extra = {k: [(q, v, ix) for q, v, ix in a if q in labels]
             for k, a in readers.items()}
    examples = {**refs, **{k: a for k, a in extra.items() if a}}
    inputs = pack(examples, load(cache, rows))
    if out.suffix == ".npz":
        torch.manual_seed(6058)
        list(fit(examples, list(refs), [], *inputs, save=out))
        return
    with out.open("w") as f:
        for fold in range(3):
            train, test = split(rows, groups, fold)
            test = [k for k in test if k in examples]
            train = [k for k in train if k in refs]
            torch.manual_seed(6058)
            print(fold, len(train), len(test), flush=True)
            for k, q, code, at, logit, score in fit(examples, train, test, *inputs):
                for name, answer, indices in examples[k]:
                    if name == q:
                        print(json.dumps([k, q, code, at, logit, score, answer, indices, k in refs],
                                         ensure_ascii=False), file=f)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
