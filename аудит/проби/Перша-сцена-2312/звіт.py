#!/usr/bin/env python3
"""Таблиці звіту з запису сцени: python3 звіт.py <архів|гілка> → markdown у stdout (без моделі)."""
import collections, json, re, sys
from pathlib import Path

бік = sys.argv[1]
С = Path(__file__).resolve().parent / бік / f"ж1_робота_дощ_замша__{бік}"
вихід = json.loads((С / "знімки/вихід_збору_seed3.json").read_text(encoding="utf-8"))
відповіді = sorted((С / "VIDPOVIDI").glob("seed3_*.txt"))


def запит(ф):
    текст = ф.read_text(encoding="utf-8")
    тіло = текст.split("\n", 1)[1].split("\n── ВІДПОВІДЬ (")[0]
    try:
        return json.JSONDecoder().raw_decode(тіло.lstrip())[0]
    except ValueError:
        return тіло


def відповідь(ф):
    return ф.read_text(encoding="utf-8").split("── ВІДПОВІДЬ (", 1)[1].split("\n", 1)[1]


def знайти(о, ключ):
    """Усі (найближчий словник із `id`, значення ключа) у дереві."""
    стек = [(о, None)]
    while стек:
        х, власник = стек.pop(0)
        if isinstance(х, dict):
            власник = х.get("id", власник)
            if ключ in х:
                yield власник, х[ключ]
            стек += [(в, власник) for в in х.values()]
        elif isinstance(х, list):
            стек += [(в, власник) for в in х]


print(f"## Бік «{бік}»\n")
р = json.loads((С / "результат.json").read_text(encoding="utf-8"))
print(f"Код `{р['sha']}`; rc {р['rc']}; сцена {р['секунд']} с; карток {len(вихід['картки'])}.")
лог = (С / "лог.txt").read_text(encoding="utf-8")
for м in re.finditer(r"^.*(?:усі картки:|2б\. чотири картки|СТЕНД:|ВПАЛО|ЖИВА МОДЕЛЬ).*$", лог, re.M):
    print("> " + м.group(0).strip()[:250] + "  ")

# ── картки ──
тексти = (С / "знімки/картки.txt").read_text(encoding="utf-8")
блоки = [б for б in re.split(r"(?m)^(?=═══ картка )", тексти) if б.startswith("═══")]
ЧРОМ = re.compile(r"Приміряти на себе")
print("\n### Картки\n")
for н, (к, б) in enumerate(zip(вихід["картки"], блоки), 1):
    print(f"#### Картка {н} · рука {к['рука']}" + (" (продукт)" if str(к["рука"]) == "1" else "") + f" · вирок `{к['вирок']}` · збій {к['збій']}\n")
    for річ in к["речі"]:
        print(f"- {річ['назва']} · {річ['слот']} · `{річ['id']}`")
    тіло = б.split("\n", 1)[1]
    тіло = ЧРОМ.split(тіло)[0]
    print("\n```\n" + "\n".join(с for с in тіло.split("\n") if с.strip() and с.strip() != "замінити").strip() + "\n```\n")

# ── пул ──
пули = {z["рука"]: z for z in вихід["вироки_ядра"] if z.get("заява") == "pool_coverage"}
for рука, z in sorted(пули.items(), key=lambda п: str(п[0])):
    if str(рука) not in "12":
        continue
    print(f"\n### Пул, рука {рука}: взято {z['взято']}, знято {z['знято']}\n")
    print("Причини (усі місця): " + ", ".join(f"`{к}` {в}" for к, в in z["причини"].items()) + "\n")
    print("| місце | речей у крамницях | під день | у пулі | відсіяно правилами | щаблі / м'які (було→допущено) |\n|---|---|---|---|---|---|")
    for м, с in z["слід"].items():
        щ = [f"щабель {k}: {v['було']}→{v['допущено']}" for k, v in с["щаблі"].items()]
        if с["м'які"]["було"]:
            щ.append(f"м'які: {с[chr(1084)+chr(39)+'які']['було']}→{с[chr(1084)+chr(39)+'які']['допущено']}")
        print(f"| {м} | {с['було']} | {с['під_день']} | {sum(с['у_пулі'].values())} | "
              + (", ".join(f"{k} {v}" for k, v in с["знято"].items()) or "—") + f" | {'; '.join(щ) or '—'} |")

# ── суд і ремонт ──
print("\n### Суд і ремонт (руки 1–2: запити «вибір і ремонт»)\n")
for ф in відповіді:
    if "ВЕРДИКТ_V1" not in ф.name:
        continue
    з, в = запит(ф), json.loads(відповідь(ф).strip())
    усі = collections.defaultdict(list)
    for образ, знахідки in знайти(з, "findings"):
        for x in знахідки:
            if isinstance(x, dict):
                усі[(x.get("code"), x.get("rule"), tuple(x.get("items") or []), x.get("register"), json.dumps(x.get("repair"), ensure_ascii=False))].append(образ)
    print(f"`{ф.name}`: знахідки суду по запропонованих образах (код, правило, речі → у скількох образах):\n")
    for (код, правило, речі, регістр, ремонт), обр in усі.items():
        print(f"- `{код}` · {правило} · {', '.join(речі) or '—'} · register {регістр} · repair {ремонт} → {len(обр)}")
    for о in в["outfits"]:
        print(f"\nОбраний і відремонтований образ «{о['id']}», склад {', '.join(о['items'])}")
        for d in о.get("deliberate") or []:
            print(f"- свідомо {d.get('item') or d.get('finding')}: «{d.get('why')}»")
        for d in о.get("left_out") or []:
            print(f"- не взяла: {d.get('what')} — «{d.get('why')}»")
        вхідний = [x for _, x in знайти(з, "items") if isinstance(x, list)]
        print(f"- addition_choices: {json.dumps(о.get('addition_choices'), ensure_ascii=False)}")
    print()
for z in вихід["вироки_ядра"]:
    if z.get("заява") in ("outfit_judged", "catalogue_additions_chosen") and str(z.get("образ")).endswith(":ремонт"):
        print("- вирок ядра: " + json.dumps(z, ensure_ascii=False))
    if str(z.get("заява")).startswith("hand_2_") or z.get("заява") in ("composition_reused", "palette_choice"):
        print("- вирок ядра: " + json.dumps({k: v for k, v in z.items() if k != "пул"}, ensure_ascii=False))

# ── ціна ──
рядки = [json.loads(л) for л in (С / "ціна.jsonl").read_text(encoding="utf-8").splitlines()]
assert len(рядки) == len(відповіді), (len(рядки), len(відповіді))


def крок(ф):
    if "коментар" in ф.name:
        return "після карток (дотики стенда)"
    if "ПАКЕТ_V1" in ф.name:
        return "складання"
    if "ВЕРДИКТ_V1" in ф.name:
        return "вибір і ремонт (один виклик)"
    if "проза" in ф.name or "перелік" in ф.name:
        return "руки 3–4"
    if "палітр" in ф.name:
        return "палітра"
    if "мовний" in ф.name:
        return "розмова й мова"
    тіло = ф.read_text(encoding="utf-8")
    return "опис, руки 1–2" if "Catalogue photo for item" in тіло else "опис, руки 3–4"


по_кроках = collections.OrderedDict()
вільні = list(рядки)
for ф in відповіді:
    слова = "".join(відповідь(ф).split())
    збіги = [x for x in вільні if "".join(x["result"]["result"].split()) in слова]
    if not збіги:
        raise SystemExit(f"нема ціни для {ф.name}")
    x = max(збіги, key=lambda x: len(x["result"]["result"]))
    вільні.remove(x)
    u = x["result"]["usage"]
    с = по_кроках.setdefault(крок(ф), [0] * 8)
    for i, v in enumerate((1, u["input_tokens"], u["cache_creation_input_tokens"], u["cache_read_input_tokens"], u["output_tokens"],
                           x["result"]["total_cost_usd"], x["result"]["duration_ms"] / 1000, x["rc"] != 0 or x["result"]["is_error"])):
        с[i] += v
print("\n### Токени, ціна за списком CLI (не списані гроші), секунди викликів (`duration_ms`)\n")
print("| крок | викликів | вхід без кешу | запис кешу | читання кешу | вихід | ціна, $ | секунди (сума) | збоїв |\n|---|---|---|---|---|---|---|---|---|")
разом = [0] * 8
for к, с in по_кроках.items():
    разом = [a + b for a, b in zip(разом, с)]
    print(f"| {к} | {с[0]} | {с[1]} | {с[2]} | {с[3]} | {с[4]} | {с[5]:.3f} | {с[6]:.1f} | {с[7]} |")
print(f"| **разом** | {разом[0]} | {разом[1]} | {разом[2]} | {разом[3]} | {разом[4]} | {разом[5]:.3f} | {разом[6]:.1f} | {разом[7]} |")
print("\nМоделі в `modelUsage`: " + ", ".join(sorted({m for x in рядки for m in x["result"]["modelUsage"]})))
