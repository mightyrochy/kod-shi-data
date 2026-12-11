"""Код поля з фраз опису за рішеннями означенням (`дані/рішення.json`), без моделі; покриття на речах місця поля."""
import os, json, sys, collections
ТЕКА = os.environ.get("ТЕКА_СЛОВНИКА", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "дані"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import фрази as Ф
СЛУЖБОВІ_КЛЮЧІ = ("не_поле", "старшинство", "після_голови", "перед_головою", "шкала", "без_кінців", "голови_місць")


def код_фрази(ф, р):
    """Коди, які кажуть слова фрази за рішеннями головного слова (послідовності — від довшої, без перекриття)."""
    с = ф.split(" ")
    if any(с_ in р["не_поле"] for с_ in с):
        return set()
    голова = next((г for г in р if г not in СЛУЖБОВІ_КЛЮЧІ and any(Ф.є_голова(г, т) for т in с)), None)
    if голова is None:
        return set()
    відомі = {x for п in р[голова] for x in п.split(" ")}
    с = [т if т in відомі else _основа(т, р.get("без_кінців", ())) for т in с]
    послідовності = sorted(р[голова], key=lambda п: -len(п.split(" ")))
    вихід, зайняті = set(), set()
    for п in послідовності:
        пс = п.split(" ")
        for і in range(len(с) - len(пс) + 1):
            if с[і:і + len(пс)] == пс and not зайняті & set(range(і, і + len(пс))):
                к = р[голова][п]
                вихід |= {к} if isinstance(к, str) else set(к)
                зайняті |= set(range(і, і + len(пс)))
    return вихід
# «leaf-like», «zebra-print», «ribbed-looking», «mohair-blend» кажуть те саме, що основа: слово не знає рішення — його
# основа без цього кінця.
КІНЦІ = ("-like", "-style", "-inspired", "-shaped", "-patterned", "-print", "-printed", "-effect", "-look", "-looking",
         "-blend", "-type")
def _основа(т, без=()):
    """Слово без кінця схожості; `без` — кінці, які поле лишає: «lace-like» — схоже на мереживо, а не мереживо."""
    for к in КІНЦІ:
        if к in без:
            continue
        if len(т) > len(к) and т[-len(к):] == к:
            return т[:-len(к)]
    return т
def коди_опису(текст, поле, р, місце=None):
    """Коди поля з опису речі. `місце` — каталожне місце речі: голова з «голови_місць» діє лише в названих місцях
    («wide-leg» в описі жакета — штани з образу)."""
    свої = р.get("голови_місць", {})
    голови = tuple(г for г in р if г not in СЛУЖБОВІ_КЛЮЧІ and (місце is None or г not in свої or місце in свої[г]))
    вихід = set()
    приймає = lambda ф: not any(с in р["не_поле"] for с in ф.split(" "))
    for ф in Ф.найдовші_фрази(текст, голови, приймає, р.get("після_голови", ()), р.get("перед_головою", ())):
        вихід |= код_фрази(ф, р)
    for точніший, розмитий in р.get("старшинство", ()):
        if точніший in вихід:
            вихід.discard(розмитий)
    шкала = р.get("шкала", ())
    if len(вихід) == 2 and вихід <= set(шкала):
        а, б = sorted(вихід, key=шкала.index)
        if шкала.index(б) - шкала.index(а) == 1:
            return {а + "–" + б}  # два сусідні щаблі — діапазон, як велить означення поля шкали
    return вихід
if __name__ == "__main__":
    рішення = json.load(open(os.path.join(ТЕКА, "рішення.json"), encoding="utf-8"))
    м = json.load(open("джерела/ядро/дані/мітки_речі.json", encoding="utf-8"))["поля"]
    ост = {}
    for р in map(json.loads, open(sys.argv[1], encoding="utf-8")):
        ост[р["ід"]] = р
    зап = [р["запис"] for р in ост.values() if р["статус"] == "ok"]
    for поле, р in рішення.items():
        if поле == "про":
            continue
        де = set(м[поле]["де"])
        свої = [з for з in зап if isinstance(з.get("місце"), str) and з["місце"] in де]
        частини = м[поле]["значення"].get("частини") or {None: None}
        for частина in частини:
            л, пари = collections.Counter(), collections.Counter()
            for з in свої:
                к = коди_опису(з["опис"], поле, р)
                if частина:
                    к = {x for x in к if x.split(":")[0] == частина}
                л["жодного" if not к else "один" if len(к) == 1 else "кілька"] += 1
                if len(к) > 1:
                    пари[" + ".join(sorted(к))] += 1
            print(поле, частина or "", len(свої), dict(л), "кілька:", пари.most_common(6))
