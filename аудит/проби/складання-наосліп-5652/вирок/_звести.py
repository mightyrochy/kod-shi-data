"""Звести вирок за ключем: `python3 _звести.py ключ.json`, ключ — {збір: {"А": "main" | "нові" | "перший", ...}}."""
import collections
import glob
import json
import os
import sys

ключ = json.load(open(sys.argv[1], encoding="utf-8"))
СЛОВА = ("HOS", "HEM", "SIL", "FOC", "ACC", "REG", "CLO")   # суд їх не рахує; MET і DAY — окремо
разом = collections.defaultdict(collections.Counter)
for шлях in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "[!_]*.json")):
    збір = json.load(open(шлях, encoding="utf-8"))
    for літера in "АБВ":
        вада, р = збір[літера]["вади"], разом[ключ[збір["збір"]][літера]]
        р.update(в[1] for в in вада)
        р["слова разом"] += sum(в[1] in СЛОВА for в in вада)
        р["VAR"] += збір[літера]["VAR"]
        р["WHOLE"] += збір[літера]["WHOLE"]
for варіант, р in разом.items():
    print(варіант, dict(р))
