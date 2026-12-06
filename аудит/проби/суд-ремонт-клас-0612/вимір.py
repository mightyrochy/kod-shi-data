"""Секунди коду ядра на відповідь складання (суд, доповнення, наступний запит) — CPython, сцена ядра; каталог
прогріто дією `каталог`, як у показі до «Зібрати» (`--без-прогріву` — без неї; `--профіль` — cProfile руки 1).
Відповідь складання — записана Sonnet 05.12 (ж8, 10 образів), речі якої переведено на пул цієї сцени за видом."""
import cProfile, io, json, os, pstats, sys, time
джерела, записана, сцена = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "с8")
профіль = "--профіль" in sys.argv
os.chdir(джерела); sys.path.insert(0, джерела)
from фід_каталог import база_прогону
from ядро import протокол
from ядро.тести import ситуації
from ядро import ситуація as ч1
ШЛЯХ = "каталог_повний.xml"
база_прогону(ШЛЯХ, ліміт_фото=0, кеш="кеш.json")
if "--без-прогріву" not in sys.argv: протокол.виклик({"дія": "каталог", "вхід": {"каталог": ШЛЯХ}})
def пул_і_відповідь(текст):
    j = json.loads(текст[текст.find("{"):]) if isinstance(текст, str) else текст
    return j
зап = json.load(open(записана, encoding="utf-8"))
зм = зап["запит"]["messages"][0]["content"]
зм = зм if isinstance(зм, str) else " ".join(c.get("text", "") for c in зм if isinstance(c, dict))
зпул = json.loads(зм[зм.find("{"):])["pool"]
вид_зап = {р[0]: р[2] for р in зпул["rows"]}
зв = json.loads(json.loads(зап["відповідь"]["body"])["content"][0]["text"])
с = ситуації.ситуація(сцена)
вхід = {"розмова": "вимір", "сід": 3, "дата": "2026-12-05", "ситуація": ч1.скласти(1, dict(с.сказала), "2026-12-05").в_json(),
        "профіль": {"мірки": {"зріст": 165, "груди": 92, "талія": 74, "стегна": 100}},
        "перемикачі": {"вибір": "list", "запис": "повний", "частин": 1}, "каталог": ШЛЯХ}
def виклик(д):
    t = time.perf_counter(); в = json.loads(протокол.виклик(д)); return в, round(time.perf_counter() - t, 2)
def текст_запиту(з):
    м = з["модель"]
    for к in ("тіло", "запит", "body"):
        if к in м: м = м[к]; break
    повід = м["messages"][0]["content"] if isinstance(м, dict) and "messages" in м else м
    if isinstance(повід, list): повід = " ".join(c.get("text", "") for c in повід if isinstance(c, dict))
    return повід
def складена(з):
    j = json.loads((т := текст_запиту(з))[т.find("{"):])
    рядки = j["pool"]["rows"]; за_видом = {}
    for р in рядки: за_видом.setdefault(р[2], []).append(р[0])
    лічба = {}
    def взяти(вид):
        ряд = за_видом.get(вид) or []
        if not ряд: return None
        і = лічба.get(вид, 0); лічба[вид] = і + 1; return ряд[і % len(ряд)]
    образи = []
    for о in зв["outfits"]:
        речі = [взяти(вид_зап[н]) for н in о["items"]]
        мапа = dict(zip(о["items"], речі))
        речі = [р for р in dict.fromkeys(речі) if р]
        н = dict(о, items=речі)
        н["deliberate"] = [dict(д, item=мапа[д["item"]]) for д in о.get("deliberate", []) if мапа.get(д["item"])]
        н["worn"] = [dict(w, item=мапа[w["item"]]) for w in о.get("worn", []) if мапа.get(w["item"])]
        образи.append(н)
    return json.dumps(dict(зв, outfits=образи), ensure_ascii=False)
в, с_п = виклик({"дія": "почати", "поступово": True, "вхід": вхід}); сесія = в["сесія"]; кроки = [("почати", с_п)]
черга = list(в["запити"])
def відповісти(з, відповідь):
    return виклик({"дія": "відповідь", "сесія": сесія, "ключ": з["ключ"], "відповідь": відповідь})
пр = cProfile.Profile() if профіль else None
наступних = 0
while True:
    if not черга:
        if наступних >= 4: break
        в, т = виклик({"дія": "наступна_рука", "сесія": сесія}); наступних += 1; кроки.append(("наступна_рука", т)); черга += в["запити"]; continue
    з = черга.pop(0)
    if з["рука"] in (1, 2) and з["вид"] == "складання":
        відп = {"текст": складена(з)}
        if пр and з["рука"] == 1: пр.enable()
        в, т = відповісти(з, відп)
        if пр and з["рука"] == 1: пр.disable()
        кроки.append((f"відповідь складання руки {з['рука']}", т, [(x["рука"], x["вид"]) for x in в["запити"]]))
        for x in в["запити"]:
            if x["рука"] == з["рука"]: кроки.append((f"  наступний запит руки {з['рука']}", x["вид"]))
        continue
    в, т = відповісти(з, {"збій": {"вид": "вимір_без_моделі"}})
    черга += [x for x in в["запити"] if x["вид"] == "складання"]
for к in кроки: print(*к)
if пр:
    s = io.StringIO(); pstats.Stats(пр, stream=s).sort_stats("cumulative").print_stats(45); print(s.getvalue()[:9000])
