"""Count unsupported claims separately from wrong answers to answerable questions."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys


def summary(rows):
    groups = defaultdict(Counter)
    for key, field, candidate, sentence, logit, score, answer, sources, extra in rows:
        for minimum in (0., .9):
            for group in (field, "all"):
                c = groups[("additional" if extra else "agreed", minimum, group)]
                c["known" if answer else "unknown"] += 1
                if logit <= 0 or score < minimum:
                    continue
                c["proposed"] += 1
                c["unsupported"] += not answer
                c["match"] += candidate == answer
                c["same_sentence"] += candidate == answer and sentence in sources
    return groups


if __name__ == "__main__":
    with Path(sys.argv[1]).open() as f:
        for group, counts in sorted(summary(map(json.loads, f)).items()):
            print(*group, dict(counts))
