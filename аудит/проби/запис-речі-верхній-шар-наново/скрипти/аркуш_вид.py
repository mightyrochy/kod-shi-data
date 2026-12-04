#!/usr/bin/env python3
"""Аркуш 20 речей верхнього шару, чий вид змінився після нового читання: кадр, назва, код до й після.

  аркуш_вид.py --мірило <мірило.json> --з <каталог до> --після <каталог після> --вихід <файл.png> [--вибір <вибір.json>]
Вибір — 20 випадкових (зерно 3) зі змінених; переказ у `вибір.json`, щоб огляд можна було повторити."""
import argparse
import json
import os
import random
import sys

ТУТ = os.path.dirname(os.path.abspath(__file__))
КОРІНЬ = os.path.abspath(os.path.join(ТУТ, "../../../.."))
sys.path.insert(0, os.path.join(КОРІНЬ, "аудит/проби/запис-речі-словник-з-проходу/скрипти"))
import аркуш as А  # noqa: E402
import верхній_шар as Л  # noqa: E402
from верхній_шар import вид  # noqa: E402

а = argparse.ArgumentParser()
а.add_argument("--мірило", required=True)
а.add_argument("--з", dest="до", required=True)
а.add_argument("--після", required=True)
а.add_argument("--вихід", required=True)
а.add_argument("--вибір", default="")
арг = а.parse_args()
змінені = json.load(open(арг.мірило, encoding="utf-8"))["ід, де вид змінився"]
вибір = sorted(random.Random(3).sample(змінені, 20))
до, після = Л.СЛ.завантажити(арг.до), Л.СЛ.завантажити(арг.після)
К = А.картки()
рядки = []
for ід in вибір:
    назва = next((р.partition(": ")[2] for р in К[ід]["слова"].split("\n") if р.startswith("назва: ")), ід)
    рядки.append({"ід": ід, "назва": назва, "плашки": [("було", вид(до[ід])), ("стало", вид(після[ід]))]})
А.аркуш(рядки, арг.вихід)
if арг.вибір:
    json.dump({"ід": вибір, "пари": [[вид(до[ід]), вид(після[ід])] for ід in вибір]}, open(арг.вибір, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(вибір))
