"""Висоти рівнів тіла в частках зросту з відкритих даних ANSUR I і II (#7493, крок 4) → числа `похибка_вимірів_тіла`.

    python3 рівні.py <тека з csv>

Файли — з https://tools.openlab.psu.edu/publicData/: ANSUR_II_FEMALE_Public.csv, ANSUR_II_MALE_Public.csv, ansurWomen.csv,
ansurMen.csv. Жіночі рядки мають збігтися з `РЕЄСТР["рівень"]` — це звірка самого способу; чоловічі — `РІВНІ_ЧОЛОВІКА`.
"""
import csv
import hashlib
import sys
from pathlib import Path
from statistics import mean, stdev

СТОВПЦІ_2 = {"лінія_плеча": "acromialheight", "плечі (межа)": "axillaheight", "груди": "chestheight", "стегна": "buttockheight",
             "пах": "crotchheight", "коліно": "kneeheightmidpatella", "щиколотка (межа)": "lateralmalleolusheight"}
СТОВПЦІ_1 = {"талія": "WAIST_HT_NATURAL", "литка": "CALF_HT"}

for файл, зріст, стовпці in (("ANSUR_II_FEMALE_Public.csv", "stature", СТОВПЦІ_2), ("ansurWomen.csv", "STATURE", СТОВПЦІ_1),
                             ("ANSUR_II_MALE_Public.csv", "stature", СТОВПЦІ_2), ("ansurMen.csv", "STATURE", СТОВПЦІ_1)):
    сире = (Path(sys.argv[1]) / файл).read_bytes()
    текст = сире.removeprefix(b"\xef\xbb\xbf").decode("latin-1")
    рядки = list(csv.DictReader(текст.splitlines()))
    print(f"{файл}: n = {len(рядки)}, sha256 {hashlib.sha256(сире).hexdigest()}")
    for рівень, стовпець in стовпці.items():
        частки = [float(р[стовпець]) / float(р[зріст]) for р in рядки]
        print(f"  {рівень}: {mean(частки):.4f} ± {stdev(частки):.4f}")
