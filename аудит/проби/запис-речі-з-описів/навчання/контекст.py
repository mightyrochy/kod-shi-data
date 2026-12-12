"""Перевірка на вже обчислених векторах #6010. Нових звернень до мовної моделі немає."""
from pathlib import Path
import sys

import numpy as np
from sklearn.preprocessing import normalize

from вчити import приклади, оцінити, показати


def відкрити(тека, дані, описи):
    вихід = {}
    for шлях in sorted(тека.glob("batch-*.npz")):
        with np.load(шлях) as архів:
            межі = np.cumsum(архів["counts"])[:-1]
            частини = np.split(архів["sentences"].astype(np.float32), межі)
            for і, х, в in zip(архів["ids"], архів["hashes"], частини, strict=True):
                if і in дані:
                    assert і not in вихід and х == дані[і][0] and len(в) == len(описи[і])
                    вихід[str(і)] = normalize(в)
    assert дані.keys() == вихід.keys()
    return вихід


if __name__ == "__main__":
    дані, описи = приклади(sys.argv[1])
    вектори = відкрити(Path(sys.argv[2]), дані, описи)
    for разом in (False, True):
        print("Разом зі словами", разом)
        показати(оцінити(дані, описи, False, False, вектори, разом))
