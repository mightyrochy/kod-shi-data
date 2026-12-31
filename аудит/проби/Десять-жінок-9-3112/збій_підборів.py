#!/usr/bin/env python3
"""Збій Еліни без моделі: рядок профілю «Не ношу підборів» валить `про_неї.сказане`. Вжиток: python3 збій_підборів.py (Python 3.12)"""
import sys
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "джерела"))
from ядро import про_неї
from ядро.поняття import НЕВІДОМО

порожнє = SimpleNamespace(значення=())
день = SimpleNamespace(сказала=defaultdict(lambda: порожнє, {"бажання": НЕВІДОМО, "названі_речі": НЕВІДОМО}), виведено={})
for слова, умова in (("Не ношу спідниць", {"kind": "item", "record": {"kind": ["skirt", "skort"]}}),
                     ("Не ношу підборів", {"kind": "no_heels"})):
    try:
        print(слова, "→", про_неї.сказане([], {"уподобання": [{"вид": "never", "слова": слова, "умова": умова}]}, день))
    except KeyError as збій:
        print(слова, "→ KeyError", збій)
