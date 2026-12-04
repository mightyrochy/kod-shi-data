#!/usr/bin/env python3
"""Аркуш для огляду на екрані: кадр речі, назва й одна чи кілька плашок hex (код з підписом) — png.

Модуль: `аркуш(рядки, ім_файлу, колонок=5)`, де рядок — {"ід", "назва", "плашки": [(підпис, код чи None)]}; кадр — перший
власний кадр картки речі (`кадр(ід)`), hex — з `ядро.відтінки.ВІДТІНКИ`."""
import os
import sys

ТУТ = os.path.dirname(os.path.abspath(__file__))
КОРІНЬ = os.path.abspath(os.path.join(ТУТ, "../../../.."))
sys.path.insert(0, os.path.join(КОРІНЬ, "аудит/проби/запис-речі-каталог/скрипти"))
import прохід_каталог as ПК  # noqa: E402
import пул as П  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from ядро import відтінки  # noqa: E402

_ШРИФТ = None


def шрифт(розмір=13):
    for ш in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if os.path.exists(ш):
            return ImageFont.truetype(ш, розмір)
    return ImageFont.load_default()


_КАРТКИ = {}


def картки():
    if not _КАРТКИ:
        v1 = П.v1()
        черга, _ = П.пул(П.рядки_каталогу(), v1)
        for п in черга:
            _КАРТКИ[п["ід"]] = П.картка(v1[п["ід_v1"]], п["слот"], п["фото_рядка"])[0]
    return _КАРТКИ


def кадр(ід, кеш="/tmp/кадри-словник"):
    os.makedirs(кеш, exist_ok=True)
    ф = os.path.join(кеш, ід.replace("/", "_") + ".jpg")
    if not os.path.exists(ф):
        for url in картки()[ід]["кадри"][:3]:
            б, _ = ПК.взяти_кадр(url)
            if б:
                open(ф, "wb").write(б)
                break
        else:
            return None
    return Image.open(ф).convert("RGB")


def аркуш(рядки, вихід, колонок=5):
    W, H, ПЛ = 230, 250, 26
    ш = шрифт()
    n_пл = max(len(р["плашки"]) for р in рядки)
    висота = H + 34 + n_пл * ПЛ
    рядів = (len(рядки) + колонок - 1) // колонок
    полотно = Image.new("RGB", (колонок * W, рядів * висота), "white")
    д = ImageDraw.Draw(полотно)
    for н, р in enumerate(рядки):
        x, y = (н % колонок) * W, (н // колонок) * висота
        ім = кадр(р["ід"])
        if ім:
            ім.thumbnail((W - 8, H))
            полотно.paste(ім, (x + 4, y + 2))
        д.text((x + 4, y + H + 2), f"№{н + 1} {р['назва'][:34]}", fill="black", font=ш)
        д.text((x + 4, y + H + 18), р["ід"][:34], fill="gray", font=шрифт(10))
        for к, (підпис, код) in enumerate(р["плашки"]):
            hex_ = відтінки.ВІДТІНКИ[код]["hex"] if код in відтінки.ВІДТІНКИ else None
            yy = y + H + 34 + к * ПЛ
            if hex_:
                д.rectangle((x + 4, yy, x + 36, yy + ПЛ - 4), fill=hex_, outline="black")
            д.text((x + 42, yy + 3), f"{підпис}: {код or '—'}"[:34], fill="black", font=ш)
    полотно.save(вихід)
    return вихід
