# -*- coding: utf-8 -*-
"""Замір #6591: скільки записаних текстів картки, оцінки й шару перекладу пішло б у повтор за правилом «латинська літера
в прозі поза знаком — помилка відповіді» (`межа_текстів.письмо_поза_знаком`). Слів код не тлумачить: беремо речення
`says` з відповідей моделі в записаних прогонах (`аудит/проби/Прогін-пачки-*/…/VIDPOVIDI`) і рахуємо літери за
скриптом Юнікоду. Знаки назв «{f3:з}» і посилання «(f3)» з прози знято — їх ставить код.

Запуск: python3 джерела/проби/латинка_картка_оцінка_6591.py [тека-з-прогонами]"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import межа_текстів as МТ  # noqa: E402

КОРІНЬ = Path(__file__).resolve().parents[2] / "аудит" / "проби"


def відповідь(текст):
    """Тіло відповіді моделі з файла запису (після «── ВІДПОВІДЬ …»), JSON чи None."""
    м = re.search(r"── ВІДПОВІДЬ[^\n]*──\n(.*)", текст, re.S)
    if not м:
        return None
    тіло = м.group(1).strip()
    тіло = re.sub(r"^```(?:json)?\s*|\s*```$", "", тіло)
    try:
        return json.loads(тіло)
    except ValueError:
        return None


def речення(в, вид=None):
    if вид == "шар" and isinstance(в, dict):
        yield from (з for з in в.values() if isinstance(з, str))
    elif isinstance(в, dict):
        for к, з in в.items():
            if к == "says" and isinstance(з, str):
                yield з
            else:
                yield from речення(з)
    elif isinstance(в, list):
        for з in в:
            yield from речення(з)


def проза(речення_):
    return МТ.ПОСИЛАННЯ.sub("", МТ.ЗНАК_ТЕКСТУ.sub(" ", речення_))


def рахувати(теки):
    підсумок = {"оцінка": Counter(), "картка": Counter()}
    слова = {"оцінка": Counter(), "картка": Counter()}
    приклади = {"оцінка": [], "картка": []}
    for тека in теки:
        for файл in sorted(тека.rglob("VIDPOVIDI/seed*_*.txt")):
            ім = файл.name
            вид = ("оцінка" if "ОЦІНКА_відповідь" in ім or "ОЦІНКА_допит" in ім
                   else "картка" if "інший_промпт" in ім
                   else "шар" if ім.endswith("_мовний_шар.txt") else None)
            if not вид:
                continue
            зміст = файл.read_text(encoding="utf-8", errors="replace")
            в = відповідь(зміст)
            if в is None:
                continue
            до = зміст.split("── ВІДПОВІДЬ")[0]
            англійською = "Write the sentences in English" in до or '"language": "English"' in до
            if вид == "картка" and "about" not in json.dumps(в, ensure_ascii=False):
                continue
            вид_ = вид
            вид = вид + ("" if вид == "шар" else " (en)" if англійською else " (uk)")
            підсумок.setdefault(вид, Counter()); слова.setdefault(вид, Counter()); приклади.setdefault(вид, [])
            for р in речення(в, вид):
                підсумок[вид]["речень"] += 1
                погані = МТ.письмо_поза_знаком(проза(р))
                if погані:
                    підсумок[вид]["з латинкою"] += 1
                    слова[вид].update(погані)
                    if len(приклади[вид]) < 6:
                        приклади[вид].append((файл.parent.parent.name, р[:160], погані))
            вид = вид_
    return підсумок, слова, приклади


if __name__ == "__main__":
    теки = [Path(a) for a in sys.argv[1:]] or sorted(КОРІНЬ.glob("Прогін-пачки-*"))
    підсумок, слова, приклади = рахувати(теки)
    for вид in sorted(підсумок):
        п = підсумок[вид]
        print("%s: речень %d, з латинкою поза знаком %d (%.1f %%)"
              % (вид, п["речень"], п["з латинкою"], 100 * п["з латинкою"] / max(1, п["речень"])))
        print("  слова:", ", ".join("%s×%d" % (с, н) for с, н in слова[вид].most_common(25)))
        for тека, р, погані in приклади[вид]:
            print("  · %s: %s … %s" % (тека, р, погані))
