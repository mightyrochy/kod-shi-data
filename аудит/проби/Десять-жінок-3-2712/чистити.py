#!/usr/bin/env python3
"""Версійний ідентифікатор моделі в записах прогону → назва родини. Вжиток: python3 -I чистити.py <тека>"""
import re, sys
from pathlib import Path
ЩО = re.compile(rb"claude-(sonnet|opus|haiku|fable)-\d[0-9a-z-]*(\[1m\])?")
for ф in Path(sys.argv[1]).rglob("*"):
    if ф.is_file() and ф.suffix in (".txt", ".json", ".jsonl"):
        б = ф.read_bytes()
        н = ЩО.sub(lambda м: м.group(1), б)
        if н != б: ф.write_bytes(н)
