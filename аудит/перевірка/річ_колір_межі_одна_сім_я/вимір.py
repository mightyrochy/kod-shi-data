"""Запуск із кореня коду ДО або ПІСЛЯ: python <цей файл> > знімок.json.

Вхід: каталог_записи_речей_v1.json.gz, 300 комбінацій рис кроку 29 (seed 26).
Каталожний колір — центроїд основного записаного коду відтінку; запис без коду лишається невідомим.
"""
import gzip
import json
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "джерела"))

import колір_простір_перетворення as cs
import колір_простір_риси  # noqa: E402
import міст_основи as основи  # noqa: E402
import palettes  # noqa: E402
import річ_з_фото  # noqa: E402
import вибір_палітри as вибір  # noqa: E402
from ядро import відтінки  # noqa: E402

ШКІРА = ("#f3d9c6", "#e8c1a0", "#d9a77f", "#c08a63", "#9a6646", "#6e4630", "#f1d3c2", "#e2b597", "#b9805b", "#5a3825")
ВОЛОССЯ = ("#2a1f1a", "#4b3428", "#6d4c35", "#a07850", "#d2b48c", "#e6cf9a", "#8a3b1f", "#b5562b", "#9a9a9a", "#0f0f10")
ОЧІ = ("#4a2f1f", "#6b4a2b", "#7fa6c8", "#3d6e9e", "#5f8a5a", "#7b8b6a", "#8a9aa8", "#2e2a28", "#6a7f9a", "#9b8a5a")


def основний_код(запис):
    код = запис.get("код") or {}
    барви = код.get("colour") if isinstance(код, dict) else None
    return відтінки.блок(барви[0].get("shade")) if isinstance(барви, list) and барви else None


def знімок():
    with gzip.open("каталог_записи_речей_v1.json.gz", "rt", encoding="utf-8") as файл:
        каталог = json.load(файл)
    відомі = Counter(основний_код(запис) or "" for запис in каталог.values())
    родини_речей = {к: відтінки._родина_коду(к) for к in відтінки.ВІДТІНКИ}
    родини_рис = {}
    для_після = hasattr(palettes, "боки_палітри")
    for к, дані in відтінки.ВІДТІНКИ.items():
        L, C, h = cs.lch(дані["lab"])
        родини_рис[к] = вибір._сім_я(L, C, h) if для_після else вибір._сім_я(h, C)
    розподіл = Counter()
    for к, n in відомі.items():
        розподіл[родини_речей.get(к, "невідомо")] += n
    точки = {к: в["lab"] for к, в in відтінки.ВІДТІНКИ.items() if к in відомі}
    rnd = random.Random(26)
    профілі = []
    кеш = {}
    for _ in range(300):
        риси = tuple(rnd.choice(вісь) for вісь in (ШКІРА, ВОЛОССЯ, ОЧІ))
        if риси not in кеш:
            F = колір_простір_риси.features(*(cs.hx(hex_) for hex_ in риси))
            палітра = palettes.палітра_практична(F)
            ранг = основи.основи(F)
            членство = {к: річ_з_фото.членство_в_палітрі(lab, палітра)["стан"] for к, lab in точки.items()}
            кеш[риси] = dict(риси=риси, членство=членство,
                             плашки=[(c["hex"], c["сім_я"], c.get("температура"), c["роль"]) for c in палітра["кольори"]],
                             основи=[(c["hex"], c["сім_я"], c.get("нейтраль"), c.get("відтінок")) for c in ранг["рекомендовані"]])
        профілі.append(кеш[риси])
    ґратка, порядок = основи.ґратка_основ()
    return dict(записів=len(каталог), відомі=відомі, родини_речей=родини_речей,
                родини_рис=родини_рис, розподіл=розподіл, профілі=профілі,
                ґратка=[(к, ґратка[к][0], palettes.відтінок(ґратка[к][0])) for к in порядок])


if __name__ == "__main__":
    json.dump(знімок(), sys.stdout, ensure_ascii=False, sort_keys=True)
