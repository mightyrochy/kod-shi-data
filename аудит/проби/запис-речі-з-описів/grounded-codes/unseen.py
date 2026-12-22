"""After fitting all auxiliary readings, check separate items read by two readers."""
from collections import Counter
from pathlib import Path
import sys

from evidence import Encoder, Pointer, embed
from evaluate import additional, read_records, reader_labels


def run(path, models):
    labels = reader_labels()
    train = additional()
    assert not set(labels).intersection(train)
    encoder = Encoder(path)
    totals = [Counter() for _ in models]
    for key, row in read_records():
        if key not in labels or not any(q in models[0].columns for q, *_ in labels[key]):
            continue
        features, numbers = next(embed([row["опис"]], encoder))
        for model, c in zip(models, totals):
            predicted = model.predict(features, numbers)
            for q, answer, indices in labels[key]:
                if q not in predicted:
                    continue
                c["known"] += 1
                if predicted[q]:
                    c["proposed"] += 1
                    correct = predicted[q]["candidate"] == answer
                    c["match"] += correct
                    c["same_sentence"] += correct and predicted[q]["sentence"] in indices
    for stats in totals:
        print(dict(stats))


if __name__ == "__main__":
    run(Path(sys.argv[1]), [Pointer(Path(p)) for p in sys.argv[2:]])
