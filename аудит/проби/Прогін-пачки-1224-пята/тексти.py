#!/usr/bin/env python3
"""Речення карток рук 1–2 (розділ «Чому цей образ») і «Чого тут нема» з `знімки/картки.txt` (ж3 — з `вихід_збору`)."""
import json, re
from pathlib import Path
Т = Path(__file__).resolve().parent
ЗАГОЛОВКИ = ("Чому цей образ", "Чого тут нема й чому", "Як це носити")


def картки(н):
    ф = Т / (н + "__ПІСЛЯ") / "знімки/картки.txt"
    if ф.exists():
        return [(int(re.search(r"рука (\d)", б).group(1)), б) for б in re.split(r"═══ картка ", ф.read_text(encoding="utf-8"))[1:]]
    зб = json.loads((Т / (н + "__ПІСЛЯ") / "знімки/вихід_збору_seed3.json").read_text(encoding="utf-8"))
    return [(к["рука"], к["текст"] or "") for к in зб["картки"]]


def розділ(б, назва):
    if назва not in б: return ""
    х = б.split(назва, 1)[1]
    for з in ЗАГОЛОВКИ + ("Приміряти на себе",):
        х = х.split(з, 1)[0]
    return х.strip()


def речення(текст):
    return [s.strip() for р in текст.splitlines() for s in re.split(r"(?<=[.!?])\s*(?=[А-ЯІЇЄҐ«])", р) if s.strip()]
