#!/usr/bin/env python3
"""`stride_room` кодом із клітинок кожної речі архіву (#6627): «клітинки → відповідь → скільки речей», приклади описів і всі
розходження зі збереженим «restricted». Моделей не кличе, архіву не пише.

    python3 аудит/проби/запис-речі-з-описів/наслідок-кодом/крок.py            # таблиця (markdown)
    python3 аудит/проби/запис-речі-з-описів/наслідок-кодом/крок.py --restricted  # кожна річ, де було «restricted»
"""
import collections
import gzip
import json
import re
import sys
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parents[4] / "джерела"
sys.path.insert(0, str(КОРІНЬ))
from ядро import запис  # noqa: E402

МІСЦЯ = ("низ", "сукня", "верхній_шар", "верх", "взуття", "комплект")
ПРО_ПОДІЛ = re.compile(r"slit|vent|split|pleat|flare|godet|wrap|narrow|pencil|fitted|straight", re.I)


def рядок_правила(код):
    """Яке правило `запис.вільний_крок` відповіло — тими самими клітинками, тим самим порядком."""
    def лише(*поля):
        return запис.вільний_крок({п: код[п] for п in поля if п in код}) == "free"
    вид = запис._коди_клітинки(код.get("kind")) or set()
    if вид == {"set"}:
        return "комплект: крок кажуть частини"
    if запис.вільний_крок(код) == "free":
        if лише("kind"):
            return "`kind` — штани, шорти, комбінезон"
        if лише("length"):
            return "`length` — поділ вище коліна"
        if лише("silhouette"):
            return "`silhouette` — a_line, flared, full, wide"
        що = sorted({щ for д in код["details"] if isinstance(д, dict) and запис.вільний_крок({"details": [д]}) == "free"
                     for щ in запис._коди_клітинки(д["what"])})
        return "`details` — розріз (slit, vent)" if set(що) & {"slit", "vent"} else "`details` — складка, кльош, клин біля подолу"
    довжина = запис.межі_шкали("тіло", list(запис._коди_клітинки(код.get("length")) or ()))
    силует = запис._коди_клітинки(код.get("silhouette")) or set()
    if довжина is None:
        return "довжини нема чи вона невідома"
    if довжина[0] >= запис.межі_шкали("тіло", "below_knee")[0]:
        довж = "нижче коліна"
    else:
        довж = "до коліна"
    for коди, назва in ((("straight", "tapered", "cocoon"), "вузький (straight, tapered, cocoon)"),
                        (("fitted",), "fitted (про поділ не каже)"), (("mermaid",), "mermaid (вузький до коліна)")):
        if силует and силует <= set(коди):
            return f"{довж}, силует {назва}; розрізу чи складки в `details` нема"
    return f"{довж}, силует невідомий чи різні кандидати"


def речі():
    with gzip.open(КОРІНЬ / "каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as ф:
        for рядок in ф:
            ід, р = json.loads(рядок)
            if isinstance(р.get("код"), dict) and р.get("місце") in МІСЦЯ:
                yield ід, р


def було(код):
    в = код.get("stride_room")
    return в if isinstance(в, str) else "невідомо" if в is None else "не певний"


def уривок(опис, скільки=2):
    речення = [с.strip() for с in re.split(r"(?<=[.;])\s+", опис or "") if ПРО_ПОДІЛ.search(с)]
    return " ".join(речення[:скільки] or [(опис or "").strip()])[:200].replace("|", "/").replace("\n", " ")


def клітинки(код):
    деталі = [f"{д.get('what')}@{д.get('where')}" for д in код.get("details") or [] if isinstance(д, dict)
              and д.get("what") in ("slit", "vent", "pleats", "flare", "godet")] if isinstance(код.get("details"), list) else []
    return " · ".join(json.dumps(код.get(п), ensure_ascii=False).strip('"') for п in ("kind", "length", "silhouette")) + (
        f" · {', '.join(деталі)}" if деталі else "")


def інші():
    """`heel_opening` проти `heel_back` і `metal_tone` проти тонів названих частин (`hardware_tones`) — збережені клітинки."""
    п, м = collections.Counter(), collections.Counter()
    with gzip.open(КОРІНЬ / "каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as ф:
        for рядок in ф:
            р = json.loads(рядок)[1]
            код = р.get("код") or {}
            if р.get("місце") == "взуття":
                стало = запис._відкритість(код).get("heel_opening")
                п[(json.dumps(код.get("heel_back"), ensure_ascii=False), str(код.get("heel_opening")), str(стало))] += 1
            частини = код.get("hardware_tones")
            тони = {ч.get("tone") for ч in частини if isinstance(ч, dict) and isinstance(ч.get("tone"), str)
                    } - {"none", "невідомо", "unknown"} if isinstance(частини, list) else set()
            if тони:
                з_частин = "mixed" if len(тони) > 1 or "mixed" in тони else next(iter(тони))
                є = код.get("metal_tone")
                є = є if isinstance(є, str) else "нема клітинки" if є is None else "не певний"
                м["збіг" if є == з_частин else є if є in ("none", "невідомо", "нема клітинки", "не певний") else "інший тон"] += 1
    print("| heel_back | heel_opening записане | читається | речей |\n|---|---|---|---|")
    for (задник, було_, стало), n in п.most_common():
        print(f"| {задник} | {було_} | {стало} | {n} |")
    print(f"\nmetal_tone проти hardware_tones ({sum(м.values())} речей із названими тонами): {dict(м.most_common())}")


def main():
    if "--inshi" in sys.argv:
        return інші()
    рядки = collections.defaultdict(list)
    for ід, р in речі():
        рядки[(запис.вільний_крок(р["код"]), рядок_правила(р["код"]))].append((ід, р))
    if "--restricted" in sys.argv:
        for (відповідь, правило), список in sorted(рядки.items()):
            відмінні = [(і, р) for і, р in список if було(р["код"]) == "restricted"]
            if відмінні:
                print(f"\n**{відповідь}** — {правило}: {len(відмінні)}\n")
                for і, р in відмінні:
                    print(f"- {р['місце']}: {клітинки(р['код'])} — «{уривок(р.get('опис'), 1)[:130]}»")
        return
    print("| відповідь | клітинки | " + " | ".join(МІСЦЯ) + " | разом | було free / restricted / невідомо й інше |")
    print("|" + "---|" * (len(МІСЦЯ) + 4))
    порядок = sorted(рядки, key=lambda к: (к[0] != "free", -len(рядки[к])))
    for ключ in порядок:
        список = рядки[ключ]
        місця = collections.Counter(р["місце"] for _, р in список)
        давні = collections.Counter(було(р["код"]) for _, р in список)
        інше = len(список) - давні["free"] - давні["restricted"]
        print(f"| {ключ[0]} | {ключ[1]} | " + " | ".join(str(місця[м]) for м in МІСЦЯ) +
              f" | {len(список)} | {давні['free']} / {давні['restricted']} / {інше} |")
    разом = collections.Counter(к[0] for к, с in рядки.items() for _ in с)
    print(f"\nРазом: {dict(разом)}")
    print("\n#### Приклади (низ і сукня; клітинки: kind · length · silhouette · деталі подолу)")
    for ключ in порядок:
        список = [(і, р) for і, р in рядки[ключ] if р["місце"] in ("низ", "сукня")] or рядки[ключ]
        print(f"\n**{ключ[0]}** — {ключ[1]}")
        for і, р in (список[len(список) * k // 3] for k in range(min(3, len(список)))):
            print(f"- {клітинки(р['код'])} — «{уривок(р.get('опис'))}»")


if __name__ == "__main__":
    main()
