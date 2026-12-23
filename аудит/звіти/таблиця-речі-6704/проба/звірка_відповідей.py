"""Чи кожна відповідь — слово з переліку. python3 звірка_відповідей.py ПИТАННЯ.md відповіді.json …
Перелік береться з самих питань: `ключ` [місця]: а | б | в  або  {підключ: а | б; …}; види — розділ «Види»."""
import collections, json, re, sys


def слова(т):
    return {re.sub(r"\s*\(.*?\)\s*$", "", x).strip() for x in т.split("|")}


def поділити(т):
    """Ділить тіло {…} на пари «підключ: відповіді»."""
    return {re.sub(r"\s*\(.*?\)\s*$", "", к).strip(): слова(в) for к, _, в in (ч.partition(":") for ч in т.split(";"))}


def переліки(текст):
    п, види, у_видах = {}, {}, False
    тіло_ = re.search(r"«За шкалою тіла» — одне зі слів шкали: (.*)\.", текст)
    for р in текст.splitlines():
        if р.startswith("## "):
            у_видах = р == "## Види"
        elif у_видах and р.startswith("- "):
            м, _, т = р[2:].partition(": ")
            види[м] = слова(т)
        elif з := re.match(r"- `([^`]+)` \[(.*?)\]: (.*)", р):
            к, _, т = з.groups()
            т = re.sub(r"за шкалою тіла", тіло_.group(1) if тіло_ else "за шкалою тіла", т)
            т = re.sub(r"^список частин.*?\{|^список: \{|^список, від найпомітнішої: \{|^до двох, від помітнішого: \{|^нема, або \{", "{", т)
            if "{" in т:
                тіло, хвіст = т[т.index("{") + 1:].split("}", 1)
                if ":" in тіло:
                    п[к] = поділити(тіло)
                else:                       # {а | б}: х | у — ключі й спільні відповіді
                    спільні = слова(re.split(r"\. ", хвіст.lstrip(": "), maxsplit=1)[0])
                    п[к] = {я.split(",")[0]: спільні for я in слова(тіло)} | {"*": спільні}
            else:
                п[к] = слова(re.split(r"\. ", т, maxsplit=1)[0])
    return п, види


def лист(v):
    return v if isinstance(v, list) else [v]


інше = collections.Counter()      # «інше: своє слово» — дозволено, та рахуємо


def звірити(о, п, види, поза, усього, вільні=("назва", "звично")):
    def одне(к, v, дозволені):
        for x in лист(v):
            усього[0] += 1
            if isinstance(x, str) and x.startswith("інше: "):
                інше[к, x[6:]] += 1
            elif x not in дозволені and x not in ("?", None):
                поза[к, str(x)] += 1
    for к, v in о.items():
        if к == "речі":
            for р in v:
                звірити(р, п, види, поза, усього)
        elif к == "вид":
            одне(к, v, set().union(*(види.get(м, set()) for м in лист(о.get("місце")))))
        elif к not in п:
            поза["ключ", к] += 1
        elif isinstance(п[к], dict):
            for ч in лист(v):
                if not isinstance(ч, dict):
                    одне(к, ч, {"нема", "нічого"} | п[к].get("*", set()))
                    continue
                for пк, пv in ч.items():
                    if пк not in вільні:
                        одне(f"{к}.{пк}", пv, п[к].get(пк, п[к].get("*", set())))
        else:
            одне(к, v if not isinstance(v, dict) else [y for w in v.values() for y in лист(w)] if к == "справжнє" else list(v), п[к])


if __name__ == "__main__":
    п, види = переліки(open(sys.argv[1], encoding="utf-8").read())
    for шлях in sys.argv[2:]:
        поза, усього = collections.Counter(), [0]
        for о in json.load(open(шлях, encoding="utf-8")).values():
            звірити(о, п, види, поза, усього)
        print(шлях, "відповідей", усього[0], "поза переліком", sum(поза.values()), поза.most_common(60), "інше", sum(інше.values()), list(інше))
        інше.clear()
