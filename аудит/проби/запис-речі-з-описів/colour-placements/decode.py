"""Expand compact annotations. Never infer a local share from a whole-item share."""
import gzip
import json
import re
from pathlib import Path

ROLES = dict(B="ground", P="motif", C="panel", T="trim", H="hardware", A="accessory", L="lining", D="detail")
DEFAULT = dict(B="body", P="print", C="panel", T="trim", H="hardware", A="accessory", L="lining", D="detail")
TOKEN = re.compile(r"([BPCTHALD])(?:\.([a-z]+(?:_[a-z]+)*))?(?:([1-5]+)|=([a-z][a-z_-]*))")


def expand(row):
    palette = row["colour"]
    placements, unresolved = [], []
    for token in row["reading"].split():
        match = TOKEN.fullmatch(token)
        if not match:
            unresolved.append(token)
            continue
        role, part, indices, name = match.groups()
        base = dict(role=ROLES[role], part=part or DEFAULT[role])
        if name:
            placements.append(dict(base, name=name))
        elif any(int(index) > len(palette) for index in indices):
            unresolved.append(token)
        else:
            for index in indices:
                shade = palette[int(index) - 1]
                link = dict(base, shade=shade["shade"])
                if "share" in shade:
                    link["item_share"] = shade["share"]
                if link not in placements:
                    placements.append(link)
    return dict(id=row["id"], colour_placements=placements, unresolved=unresolved)


if __name__ == "__main__":
    with gzip.open(Path(__file__).with_name("readings.jsonl.gz")) as stream:
        for line in stream:
            print(json.dumps(expand(json.loads(line)), ensure_ascii=False))
