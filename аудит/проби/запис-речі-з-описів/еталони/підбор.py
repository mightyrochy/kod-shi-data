"""Проба «еталони» (#6473): чи точніше модель запису ставить річ між еталонами, ніж називає величину сама.

Величина — висота підбора: правду про неї знає крамниця (параметр `каблук_см` збирача), а не модель і не суддя.
Еталони — шість пар взуття з висотою від крамниці 0, 2, 4, 6, 8 і 10 см. Модель бачить ряд еталонів без чисел і річ
під ними та каже, між якими двома еталонами вона стоїть; сантиметри з відповіді рахує код. Поруч — та сама модель на
тому самому фото називає сантиметри сама. Обидві відповіді звіряємо з числом крамниці.

    python3 підбор.py вибірка            # жереб: кандидати в еталони й речі проби -> вибірка.json, аркуш у /tmp
    python3 підбор.py міряти [модель]    # виклики `claude -p` за підпискою -> відповіді/
    python3 підбор.py лічба [модель]     # -> підбор.json

Фото лежать у /tmp/mira/foto й у репозиторій не йдуть.
"""
import base64
import json
import os
import random
import re
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parent / "міра"))
import міра  # noqa: E402

АРКУШІ = Path("/tmp/mira/etalony")
РІВНІ = (0, 2, 4, 6, 8, 10)
ЛІТЕРИ = "ABCDEF"
СИСТЕМА = "You look at shop photos of shoes."
ЗАПИТ_ЕТАЛОНИ = (
    "The top row shows six reference shoes labelled A to F, ordered by heel height from the lowest (A) to the highest "
    "(F). The shoe at the bottom is labelled X. Compare the heel height of X with the references. Answer with exactly "
    "one of: below A, same as A, between A and B, same as B, between B and C, same as C, between C and D, same as D, "
    "between D and E, same as E, between E and F, same as F, above F.")
ЗАПИТ_ЧИСЛО = "Estimate the heel height of this shoe in centimetres. Answer with one number only."


def взуття():
    """Взуття, де збирач узяв висоту підбора з картки крамниці: {ід: (см, адреси перших чотирьох фото)}."""
    крамниця, запис = міра.грамотно.сестри.каталог()
    вихід = {}
    for ід, річ in запис.items():
        if річ.get("місце") != "взуття" or ід not in крамниця:
            continue
        параметри = {п[0]: п[1] for п in крамниця[ід].get("параметри") or []
                     if isinstance(п, list) and len(п) >= 2 and isinstance(п[0], str)}
        кадри = крамниця[ід].get("кадри") or []
        try:
            см = float(str(параметри["каблук_см"]).replace(",", "."))
        except (KeyError, ValueError):
            continue
        if кадри and 0 <= см <= 11:
            вихід[ід] = (см, кадри[:4])
    return вихід


def перший_кадр(адреси):
    """Адреса першого фото, яке крамниця віддає в розмірі, придатному для читання, або None."""
    return next((адреса for адреса in адреси if міра.кадр(адреса) is not None), None)


def плитка(адреса, бік, підпис):
    import cv2
    import numpy as np
    образ = міра.кадр(адреса)
    частка = бік / max(образ.shape[:2])
    образ = cv2.resize(образ, (round(образ.shape[1] * частка), round(образ.shape[0] * частка)))
    поле = np.full((бік + 34, бік, 3), 255, np.uint8)
    зсув = (бік - образ.shape[1]) // 2
    поле[34:34 + образ.shape[0], зсув:зсув + образ.shape[1]] = образ
    cv2.putText(поле, підпис, (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    return поле


def вибірка(зерно=6481, кандидатів=6, на_рівень=4):
    import cv2
    import numpy as np
    усі = взуття()
    жереб = random.Random(зерно)
    кадри = {}

    def узяти(свої, скільки):
        обрані = []
        for ід in жереб.sample(свої, len(свої)):
            if len(обрані) == скільки:
                break
            if адреса := перший_кадр(усі[ід][1]):
                кадри[ід] = адреса
                обрані.append(ід)
        return обрані

    кандидати = {рівень: узяти(sorted(ід for ід, (см, _) in усі.items() if см == рівень), кандидатів)
                 for рівень in РІВНІ}
    зайняті = {ід for список in кандидати.values() for ід in список}
    проба = []
    for рівень in range(12):
        проба += узяти(sorted(ід for ід, (см, _) in усі.items() if round(см) == рівень and ід not in зайняті),
                       на_рівень)
    АРКУШІ.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(АРКУШІ / "kandydaty.jpg"), np.vstack([
        np.hstack([плитка(кадри[ід], 200, f"{рівень}cm #{н}") for н, ід in enumerate(кандидати[рівень])]
                  + [np.full((234, 200, 3), 200, np.uint8)] * (кандидатів - len(кандидати[рівень])))
        for рівень in РІВНІ]))
    вихід = {"зерно": зерно, "взуття з висотою підбора від крамниці": len(усі),
             "кандидати в еталони": {str(р): список for р, список in кандидати.items()},
             "еталони": {}, "проба": {ід: усі[ід][0] for ід in проба}, "кадри": кадри}
    (ТУТ / "вибірка.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(усі), len(проба), АРКУШІ / "kandydaty.jpg")


def спитати(образи, запит, модель, вихід):
    """Один виклик моделі запису за підпискою; відповідь — у файл, готову не перепитує."""
    import cv2
    if вихід.exists():
        return
    вміст = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
              "data": base64.b64encode(cv2.imencode(".jpg", образ, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes()).decode()}}
             for образ in образи]
    вміст.append({"type": "text", "text": запит})
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": вміст}}) + "\n"
    хід = subprocess.run(["claude", "-p", "--model", модель, "--effort", "high", "--tools", "", "--strict-mcp-config",
                          "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json",
                          "--verbose", "--system-prompt", СИСТЕМА],
                         input=вхід, capture_output=True, text=True, timeout=600, cwd="/tmp", check=False,
                         env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_PROMPT_CACHING="1"))
    підсумок = None
    for рядок in хід.stdout.splitlines():
        try:
            подія = json.loads(рядок)
        except ValueError:
            continue
        if подія.get("type") == "result":
            підсумок = подія
    if not підсумок or підсумок.get("is_error"):
        print("ЗБІЙ", вихід.name, хід.stdout[-300:], хід.stderr[-200:])
        return
    вихід.write_text(json.dumps({"відповідь": підсумок.get("result")}, ensure_ascii=False) + "\n", encoding="utf-8")


def міряти(модель):
    import numpy as np
    дані = json.loads((ТУТ / "вибірка.json").read_text(encoding="utf-8"))
    кадри = дані["кадри"]
    ряд = np.hstack([плитка(кадри[дані["еталони"][str(рівень)]], 256, літера)
                     for рівень, літера in zip(РІВНІ, ЛІТЕРИ)])
    тека = ТУТ / "відповіді"
    тека.mkdir(exist_ok=True)
    завдання = []
    for ід in дані["проба"]:
        річ = плитка(кадри[ід], 512, "X")
        низ = np.full((річ.shape[0], ряд.shape[1], 3), 255, np.uint8)
        зсув = (ряд.shape[1] - річ.shape[1]) // 2
        низ[:, зсув:зсув + річ.shape[1]] = річ
        завдання.append(([np.vstack([ряд, низ])], ЗАПИТ_ЕТАЛОНИ, модель, тека / f"{ід}_{модель}_еталони.json"))
        завдання.append(([плитка(кадри[ід], 512, "")], ЗАПИТ_ЧИСЛО, модель, тека / f"{ід}_{модель}_число.json"))
    with ThreadPoolExecutor(4) as гурт:
        list(гурт.map(lambda з: спитати(*з), завдання))


def з_еталонів(відповідь):
    """Сантиметри з відповіді «між якими еталонами»: еталон — його число, між двома — середина."""
    текст = відповідь.strip().lower().rstrip(".")
    if збіг := re.search(r"between ([a-f]) and ([a-f])", текст):
        return (РІВНІ[ЛІТЕРИ.lower().index(збіг[1])] + РІВНІ[ЛІТЕРИ.lower().index(збіг[2])]) / 2
    if збіг := re.search(r"same as ([a-f])", текст):
        return float(РІВНІ[ЛІТЕРИ.lower().index(збіг[1])])
    if "below a" in текст:
        return 0.0
    return 11.0 if "above f" in текст else None


def з_числа(відповідь):
    збіг = re.search(r"\d+(?:[.,]\d+)?", відповідь)
    return float(збіг[0].replace(",", ".")) if збіг else None


def зведення(пари):
    різниці = sorted(abs(а - б) for а, б in пари)
    return {"речей": len(пари), "медіана різниці, см": round(statistics.median(різниці), 2),
            "середня різниця, см": round(statistics.mean(різниці), 2),
            "різниця до 1 см": sum(р <= 1 for р in різниці), "до 2 см": sum(р <= 2 for р in різниці),
            "більше 3 см": sum(р > 3 for р in різниці)}


def лічба(модель):
    дані = json.loads((ТУТ / "вибірка.json").read_text(encoding="utf-8"))
    рядки = []
    for ід, см in дані["проба"].items():
        рядок = {"річ": ід, "крамниця, см": см}
        for спосіб, читач in (("еталони", з_еталонів), ("число", з_числа)):
            файл = ТУТ / "відповіді" / f"{ід}_{модель}_{спосіб}.json"
            if файл.exists():
                відповідь = json.loads(файл.read_text(encoding="utf-8"))["відповідь"] or ""
                рядок[спосіб] = {"відповідь": відповідь.strip()[:80], "см": читач(відповідь)}
        рядки.append(рядок)
    обидва = [р for р in рядки if all(р.get(с, {}).get("см") is not None for с in ("еталони", "число"))]
    вихід = {"модель": модель, "речей у пробі": len(рядки), "із відповіддю обох способів": len(обидва),
             "між еталонами": зведення([(р["еталони"]["см"], р["крамниця, см"]) for р in обидва]),
             "число саме": зведення([(р["число"]["см"], р["крамниця, см"]) for р in обидва]),
             "ближче до числа крамниці": {
                 "між еталонами": sum(abs(р["еталони"]["см"] - р["крамниця, см"]) < abs(р["число"]["см"] - р["крамниця, см"])
                                      for р in обидва),
                 "число саме": sum(abs(р["еталони"]["см"] - р["крамниця, см"]) > abs(р["число"]["см"] - р["крамниця, см"])
                                   for р in обидва)},
             "речі": рядки}
    (ТУТ / f"підбор-{модель}.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({к: з for к, з in вихід.items() if к != "речі"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    дія = sys.argv[1]
    if дія == "вибірка":
        вибірка()
    else:
        {"міряти": міряти, "лічба": лічба}[дія](sys.argv[2] if len(sys.argv) > 2 else "haiku")
