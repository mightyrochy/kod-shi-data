"""Чи можна переносити ознаки з найближчої речі? Код звертається лише до векторів і кодів."""
from collections import Counter
from pathlib import Path
import sys

import numpy as np

from вектори import рядки
from пошук import прочитати


def мітки(р):
    к = р["код"]
    вихід = {}
    for п in ("kind", "material", "sleeve_length", "length", "dressiness", "warmth", "tread", "toe_shape"):
        в = к.get(п)
        if isinstance(в, str) and в not in ("невідомо", "none", "unknown"):
            вихід[п] = в
    колір = к.get("colour")
    if isinstance(колір, list) and колір and isinstance(колір[0], dict):
        в = колір[0].get("shade")
        if isinstance(в, str) and в not in ("невідомо", "none", "unknown"):
            вихід["shade"] = в
    return вихід


def порівняти(записи, вектори):
    assert записи.keys() == вектори.keys()
    ключі = sorted(записи)
    матриця = np.stack([вектори[i][0] for i in ключі])
    крамниці = np.unique([i.split("@")[-1] for i in ключі], return_inverse=True)[1]
    описи = np.unique([записи[i]["опис"] for i in ключі], return_inverse=True)[1]
    знач = [мітки(записи[i]) for i in ключі]
    місця = np.unique([str(записи[i]["місце"]) for i in ключі], return_inverse=True)[1]
    лічба = Counter()
    for поч in range(0, len(ключі), 128):
        блок = slice(поч, поч + 128)
        бали = матриця[блок] @ матриця.T
        бали[крамниці[блок, None] == крамниці] = -np.inf
        бали[описи[блок, None] == описи] = -np.inf
        сусіди = бали.argmax(axis=1)
        for i, j in enumerate(сусіди, поч):
            лічба["місце", "є"] += 1
            лічба["місце", "збіг"] += int(місця[i] == місця[j])
            for п, в in знач[i].items():
                лічба[п, "є"] += 1
                if п in знач[j]:
                    лічба[п, "пара"] += 1
                    лічба[п, "збіг"] += int(в == знач[j][п])
    for п in ("місце", "kind", "shade", "material", "sleeve_length", "length",
              "dressiness", "warmth", "tread", "toe_shape"):
        print(п, лічба[п, "є"], лічба[п, "пара" if п != "місце" else "є"], лічба[п, "збіг"])


if __name__ == "__main__":
    архів, тека = map(Path, sys.argv[1:])
    записи = dict(рядки(архів))
    порівняти(записи, прочитати(тека, записи))
