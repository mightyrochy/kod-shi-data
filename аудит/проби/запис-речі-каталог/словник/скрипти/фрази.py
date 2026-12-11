"""Фрази поля з описів: до трьох слів перед головним словом і зворот після нього («sleeves are long», «sleeves end at
the wrist») у межах звороту (кома, крапка, крапка з комою); частота — у скількох описах."""
import os, json, re, sys, collections
ТЕКА = os.environ.get("ТЕКА_СЛОВНИКА", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "дані"))
СЛОВО = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*|[,.;:!?()]")
МЕЖА = {",", ".", ";", ":", "!", "?", "(", ")"}
СЛУЖБОВІ = {"the", "a", "an", "and", "its", "each", "with", "of", "to", "in", "on", "or", "her", "their", "his", "both",
            "two", "this", "that", "is", "are", "has", "have", "at", "by", "for", "from", "as", "but", "s", "these", "those"}
ДІЄСЛОВА = {"is", "are", "was", "were", "sit", "sits", "end", "ends", "reach", "reaches", "stop", "stops", "fall", "falls",
            "come", "comes", "run", "runs", "finish", "finishes", "extend", "extends", "measure", "measures", "rises"}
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
    с = СЛОВО.findall(текст.lower())
    for і, т in enumerate(с):
        if т in МЕЖА or not any(г in т for г in голови):
            continue
        поч = і
        while поч > 0 and і - поч < 3 and с[поч - 1] not in СЛУЖБОВІ and с[поч - 1] not in МЕЖА:
            поч -= 1
        for п in range(поч, і + 1):
            yield ("перед", " ".join(с[п:і + 1]))
        if і + 1 < len(с) and с[і + 1] in ДІЄСЛОВА:
            кін = і + 2
            while кін < len(с) and кін - і <= 6 and с[кін] not in МЕЖА:
                кін += 1
            for к in range(кін, і + 2, -1):
                yield ("після", " ".join(с[і:к]))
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
