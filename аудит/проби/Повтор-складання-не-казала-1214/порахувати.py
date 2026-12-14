#!/usr/bin/env python3
"""Лічильник повтору: python3 -I порахувати.py <тека запису 14.12-3> → таблиці для ЗВІТ.md.

Причина `left_out` «з невідомо» — `why`, що називає брак відомостей про неї замість причини з її дня: «unknown», «not
known», «невідом…», «побажань нема», «no … given/stated», «choice is hers», «її вибір» (список — `НЕВІДОМО` нижче).
Образ у відповіді — елемент `outfits`; його речі — `items`; вид речі — за `n` з `pool` запиту."""
import glob, json, os, re, sys

К = os.path.dirname(os.path.abspath(__file__))
НЕВІДОМО = re.compile(
    r"unknown|not known|isn.t known|aren.t known|no [\w ]{0,24}(known|given|stated)|not (given|stated|named)"
    r"|невідом|не відом|не знаю|не названо|не сказано|нема(є)? (вподобань|побажань|даних)|немає (вподобань|побажань|даних)"
    r"|вподобань (нема|немає)|побажань (нема|немає)|choice is hers|her choice|її вибір", re.I)
ПРИКРАСИ = {"earrings", "necklace", "bracelet", "ring", "brooch"}
ЩО = {"сумка": r"bag|сумк|торб|рюкзак", "прикраси": r"jewel|прикрас|намист|сережк|каблучк|браслет|necklace|earring|\bring|bracelet"}


def види(q):
    c = q["pool"]["cols"]
    return {р[c.index("n")]: р[c.index("kind")] for р in q["pool"]["rows"]}


def образи(текст):
    """Відповідь запису: після рядка «── ВІДПОВІДЬ …» JSON; наш файл — JSON цілком."""
    if "── ВІДПОВІДЬ" in текст:
        текст = текст[текст.index("\n", текст.index("── ВІДПОВІДЬ")) + 1:]
    return json.loads(текст)["outfits"]


def рахунок(о, вид):
    """→ (образів, з сумкою, з прикрасами, записів left_out, з них «з невідомо», приклади «з невідомо»)"""
    з_сумкою = sum(any(вид.get(н) == "bag" for н in ob["items"]) for ob in о)
    з_прикр = sum(any(вид.get(н) in ПРИКРАСИ for н in ob["items"]) for ob in о)
    записи = [е for ob in о for е in ob.get("left_out") or []]
    невід = [е for е in записи if НЕВІДОМО.search(str(е.get("why", "")))]
    return len(о), з_сумкою, з_прикр, len(записи), len(невід), невід


def справа_сказаного(о, вид):
    """Образів, де сумки/прикрас у `items` нема, а `left_out` каже про них «з невідомо»."""
    рез = {}
    for назва, шаблон in ЩО.items():
        рез[назва] = sum(any(re.search(шаблон, str(е.get("what", "")), re.I) and НЕВІДОМО.search(str(е.get("why", "")))
                             for е in ob.get("left_out") or []) for ob in о)
    return рез


def запит_unknown(q):
    """Скільки значень `unknown` у `case` і в усьому запиті поза пулом (`pool`)."""
    def ходити(в):
        if isinstance(в, dict):
            for к, з in в.items():
                yield from ходити(з)
        elif isinstance(в, list):
            for з in в:
                yield from ходити(з)
        else:
            yield в
    случай = sum(в == "unknown" for в in ходити(q["case"]))
    решта = sum(в == "unknown" for к, з in q.items() if к != "pool" for в in ходити(з))
    не_казала = sum(в == "not_said" for в in ходити(q["case"]))
    return случай, решта, не_казала


вив = []
запис = sys.argv[1]
вив.append("### Запит: значення `unknown` / `not_said` у `case`\n")
вив.append("| сцена | варіант | `unknown` у `case` | `not_said` у `case` | `unknown` у запиті поза `pool` | довжина, симв. |")
вив.append("|---|---|---|---|---|---|")
for с in ("ж3", "ж8"):
    for в in ("стар", "нов"):
        т = open(f"{К}/запити/{с}__{в}.json", encoding="utf-8").read()
        c, р, н = запит_unknown(json.loads(т))
        вив.append(f"| {с} | {в} | {c} | {н} | {р} | {len(т)} |")

вив.append("\n### Відповіді: образи, сумка, прикраси, причини з «невідомо»\n")
вив.append("«Записано» — відповідь моделі на записаний запит (`*ПАКЕТ_V1_ОБРАЗИ_V1*.txt`: сьомий і десятий файли сцени — два запити складання з різним пулом, "
           "те саме подання `case`); «я» — мої відповіді цього повтору. «Сумка (невід.)» і «прикраси (невід.)» — образів, де "
           "`left_out` називає її й причина — «з невідомо».\n")
вив.append("| сцена | джерело | образів | з сумкою | з прикрасами | записів left_out | причин «з невідомо» | сумка (невід.) | прикраси (невід.) |")
вив.append("|---|---|---|---|---|---|---|---|---|")
приклади = []
for с, сцена in (("ж3", "ж3_мороз_зміна_з_чату"), ("ж8", "ж8_зима")):
    q = json.load(open(f"{К}/запити/{с}__стар.json", encoding="utf-8"))
    вид = види(q)
    джерела = [(f"записано, файл {os.path.basename(ф).split('_')[1]}",
                образи(open(ф, encoding="utf-8").read()))
               for ф in sorted(glob.glob(f"{запис}/{сцена}__ПІСЛЯ/VIDPOVIDI/*ПАКЕТ_V1_ОБРАЗИ_V1*.txt"))]
    джерела += [(f"я, {в} запит", json.load(open(f"{К}/відповіді/{с}__{в}__я.json", encoding="utf-8"))["outfits"])
                for в in ("стар", "нов")]
    for назва, о in джерела:
        n, сум, пр, зап, нев, ех = рахунок(о, вид)
        с2 = справа_сказаного(о, вид)
        вив.append(f"| {с} | {назва} | {n} | {сум} | {пр} | {зап} | {нев} | {с2['сумка']} | {с2['прикраси']} |")
        приклади.append((с, назва, ех))
вив.append("\n### Причини «з невідомо» дослівно (кожна — один запис `left_out`)\n")
for с, назва, ех in приклади:
    вив.append(f"- {с}, {назва}: " + ("; ".join(f"«{е['what']}» → «{е['why']}»" for е in ех[:12]) + (f"; … ще {len(ех) - 12}" if len(ех) > 12 else "") if ех else "нема"))
print("\n".join(вив))
