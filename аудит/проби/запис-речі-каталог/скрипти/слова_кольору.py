#!/usr/bin/env python3
"""Слова кольору, яких запис не взяв (ведуча #5654, коментар 7620850426: «зафіксуйте у звіті окремо слова крамниць і
неоднозначні слова моделі з прикладами, щоб не втратити свідчення»).

Розбір кольору (`ядро.запис._колір`) бере лише відтінок словника (`ядро.відтінки.блок`); інше слово — збій поля, а
сирий перелік лишається в записі стану (`слова`: `shop_says.colour` — слова крамниці, `code.colour` — слова моделі; у
файл продукту він не йде). Тут — ці слова з лічбою речей і прикладами, і скільки речей через слово поза словником
лишились без кольору зовсім, хоча решта відтінків переліку в словнику.

  слова_кольору.py --стан <тека стану проходу> [--приклади 3] [--верх 40]"""
import argparse
import collections
import os
import sys

ТУТ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ТУТ)
sys.path.insert(0, os.path.join(ТУТ, "..", "..", "..", "..", "джерела"))

from ядро import відтінки  # noqa: E402
from ядро.поняття import НЕ_ПЕВНИЙ  # noqa: E402


def слова(в):
    """Слова відтінку в сирому значенні кольору: перелік {shade, share}, рядок, «не певний»."""
    if isinstance(в, dict) and set(в) == {"list"}:
        в = в["list"]
    for x in (в if isinstance(в, list) else [в]):
        if isinstance(x, dict) and isinstance(x.get(НЕ_ПЕВНИЙ), list):
            yield from слова(x[НЕ_ПЕВНИЙ])
        elif isinstance(x, dict):
            yield x.get("shade"), x.get("share")
        else:
            yield x, None


def сирі(запис):
    """(де, чиє, сире значення кольору) — річ і кожна частина комплекту."""
    с = запис.get("слова") or {}
    for чиє, ключ in (("крамниці", "shop_says"), ("моделі", "code")):
        if "colour" in (с.get(ключ) or {}):
            yield "річ", чиє, с[ключ]["colour"]
    for н, сч in sorted((с.get("parts") or {}).items()):
        for чиє, ключ in (("крамниці", "shop_says"), ("моделі", "code")):
            if "colour" in ((сч or {}).get(ключ) or {}):
                yield f"частина {н}", чиє, сч[ключ]["colour"]


def main():
    а = argparse.ArgumentParser()
    а.add_argument("--стан", required=True)
    а.add_argument("--приклади", type=int, default=3)
    а.add_argument("--верх", type=int, default=40)
    з = а.parse_args()
    import зібрати
    лічба = collections.Counter()
    за_словом = {"крамниці": collections.Counter(), "моделі": collections.Counter()}
    приклади = collections.defaultdict(list)
    без_кольору = collections.Counter()
    приклади_без = collections.defaultdict(list)
    for ід, р in зібрати.рядки_стану(з.стан).items():
        if р.get("статус") != "ok":
            continue
        запис = р.get("запис") or {}
        лічба["речей"] += 1
        бачені = set()
        for де, чиє, в in сирі(запис):
            пари = list(слова(в))
            поза = [(с, ч) for с, ч in пари if not (isinstance(с, str) and відтінки.блок(с))]
            for с, _ in поза:
                ключ = (чиє, с if isinstance(с, str) else repr(с))
                if ключ in бачені:
                    continue
                бачені.add(ключ)
                за_словом[чиє][ключ[1]] += 1
                if len(приклади[ключ]) < з.приклади:
                    приклади[ключ].append(f"{ід} ({де}: {', '.join(str(x) for x, _ in пари)})")
            if чиє == "моделі" and поза and де == "річ":
                лічба["колір моделі зі словом поза словником"] += 1
                свої = [(с, ч) for с, ч in пари if isinstance(с, str) and відтінки.блок(с)]
                if свої and (запис.get("код") or {}).get("colour") in (None, "невідомо"):
                    частка = sum(ч for _, ч in свої if isinstance(ч, (int, float)))
                    смуга = "≥ 0,5" if частка >= 0.5 else "< 0,5"
                    без_кольору[смуга] += 1
                    if len(приклади_без[смуга]) < з.приклади:
                        приклади_без[смуга].append(f"{ід}: {', '.join(f'{с} {ч}' for с, ч in пари)}")
        if any(ч == "крамниці" for ч, _ in бачені):
            лічба["речей зі словом крамниці поза словником"] += 1
        if any(ч == "моделі" for ч, _ in бачені):
            лічба["речей зі словом моделі поза словником"] += 1
    for к, в in лічба.items():
        print(f"{к}: {в}")
    for чиє in ("крамниці", "моделі"):
        print(f"\nСлова {чиє} поза словником відтінків: {len(за_словом[чиє])} різних; найчастіші (речей):")
        for с, н in за_словом[чиє].most_common(з.верх):
            print(f"  {н:5}  {с}")
            for п in приклади[чиє, с]:
                print(f"           {п}")
    print("\nКолір моделі лишився «невідомо» через слово поза словником, хоча решта відтінків у словнику "
          "(частка відтінків словника):")
    for смуга, н in без_кольору.most_common():
        print(f"  {н:5}  {смуга}")
        for п in приклади_без[смуга]:
            print(f"           {п}")


if __name__ == "__main__":
    main()
