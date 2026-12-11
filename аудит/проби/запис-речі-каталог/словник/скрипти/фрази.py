"""Фрази поля з описів: до трьох слів перед головним словом і зворот після нього («sleeves are long», «sleeves end at
the wrist») у межах звороту (кома, крапка, крапка з комою); частота — у скількох описах."""
import os, json, re, sys, collections
ТЕКА = os.environ.get("ТЕКА_СЛОВНИКА", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "дані"))
СЛОВО = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*|[,.;:!?()]")
МЕЖА = {",", ".", ";", ":", "!", "?", "(", ")"}
# Зворот після зв'язки йде й за кому: уточнення там («long, reaching to about the mid-forearm»).
МЕЖА_ЗВОРОТУ = МЕЖА - {","}
ДОВЖИНА_ЗВОРОТУ = 10
# …але не в нове речення («, and the heel …») і не в «with»: там уже інша частина речі («with no visible cuffs»).
НОВЕ_РЕЧЕННЯ = {"and", "but", "while", "whereas", "which", "where", "with", "giving", "creating"}
СЛУЖБОВІ = {"the", "a", "an", "and", "its", "each", "with", "of", "to", "in", "on", "or", "her", "their", "his", "both",
            "two", "this", "that", "is", "are", "has", "have", "at", "by", "for", "from", "as", "but", "s", "these", "those"}
ДІЄСЛОВА = {"is", "are", "was", "were", "sit", "sits", "end", "ends", "reach", "reaches", "stop", "stops", "fall", "falls",
            "come", "comes", "run", "runs", "finish", "finishes", "extend", "extends", "measure", "measures", "rises",
            "hits", "hit", "lands", "grazes", "skims"}
# Зворот «coat is worn over a fitted top» — про те, з чим річ показано, а не про неї: на цих словах він кінчається.
ПОКАЗ = {"worn", "paired", "styled", "layered", "teamed", "combined", "tucked", "matched"}
ГОЛОВИ = {"neckline": ("neck",), "sleeve_length": ("sleeve", "strap"), "heel_shape": ("heel",)}
def описи(журнал):
    ост = {}
    for л in open(журнал, encoding="utf-8"):
        р = json.loads(л)
        if р["статус"] == "ok":
            ост[р["ід"]] = р["запис"]["опис"]
    return ост
def фрази_опису(текст, голови):
    """Кандидати фраз поля в описі: для кожного головного слова — кінці фрази перед ним (3, 2, 1 слово) і зворот після
    нього, якщо за ним дієслово-зв'язка."""
    for _, бік, ф in фрази_з_місцем(текст, голови):
        yield (бік, ф)
def є_голова(г, т):
    """Головне слово в слові опису: частиною слова, а з «=» — лише цілим словом, його множиною чи частиною через дефіс
    («=hem» — «hem», «hemline», «knee-length» для «=length», але не «them»)."""
    if г[:1] != "=":
        return г in т
    г = г[1:]
    return т in (г, г + "s", г + "line", г + "lines") or т.startswith(г + "-") or т.endswith("-" + г) or "-" + г + "-" in т
def _ціле(т, цілі):
    """Те саме, що `є_голова` з «=», для множини головних слів разом — швидко."""
    if not цілі:
        return False
    if т in цілі or т[-1:] == "s" and т[:-1] in цілі or т[-4:] == "line" and т[:-4] in цілі or т[-5:] == "lines" and т[:-5] in цілі:
        return True
    return "-" in т and any(ч in цілі for ч in т.split("-"))
def найдовші_фрази(текст, голови, приймає, після_голови=(), перед_головою=()):
    """Для кожного входження головного слова й боку — найдовша фраза, яку поле приймає: коротші — її ж слова, і другий
    код з них («block» у «flat block heel») сказав би те, що довша фраза вже уточнила."""
    взяті = set()
    for і, бік, ф in фрази_з_місцем(текст, голови, після_голови, перед_головою):
        if (і, бік) not in взяті and приймає(ф):
            взяті.add((і, бік))
            yield ф
def фрази_з_місцем(текст, голови, після_голови=(), перед_головою=()):
    """Як `фрази_опису`, з місцем головного слова; слово з `після_голови` одразу за ним знімає входження («three-quarter
    length sleeves» — не довжина речі), слово з `перед_головою` за чотири слова до нього — теж («sleeves are full length»)."""
    с = СЛОВО.findall(текст.lower())
    цілі = {г[1:] for г in голови if г[:1] == "="}
    частини = [г for г in голови if г[:1] != "="]
    for і, т in enumerate(с):
        if т in МЕЖА or not (_ціле(т, цілі) or any(г in т for г in частини)):
            continue
        if і + 1 < len(с) and с[і + 1] in після_голови or any(x in перед_головою for x in с[max(0, і - 4):і]):
            continue
        поч = і
        while поч > 0 and і - поч < 3 and с[поч - 1] not in СЛУЖБОВІ and с[поч - 1] not in МЕЖА:
            поч -= 1
        for п in range(поч, і + 1):
            yield (і, "перед", " ".join(с[п:і + 1]))
        if і + 1 < len(с) and с[і + 1] in ДІЄСЛОВА:
            кін = і + 2
            while (кін < len(с) and кін - і <= ДОВЖИНА_ЗВОРОТУ and с[кін] not in МЕЖА_ЗВОРОТУ and с[кін] != "with" and с[кін] not in ПОКАЗ
                   and not (с[кін] == "," and кін + 1 < len(с) and с[кін + 1] in НОВЕ_РЕЧЕННЯ)):
                кін += 1
            for к in range(кін, і + 2, -1):
                yield (і, "після", " ".join(с[і:к]))
if __name__ == "__main__":
    о = описи(sys.argv[1])
    for поле, голови in ГОЛОВИ.items():
        дф = collections.Counter()
        for т in о.values():
            дф.update(set(ф for _, ф in фрази_опису(т, голови)))
        сталі = {ф: н for ф, н in дф.items() if н >= 5}
        print(поле, "фраз ≥5:", len(сталі))
        json.dump(dict(sorted(сталі.items(), key=lambda x: -x[1])), open(f"{ТЕКА}/{поле}.json", "w"),
                  ensure_ascii=False, indent=0)
