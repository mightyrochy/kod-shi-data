"""Прогін ядра на записаній сцені с7 (#5084): повний каталог, ситуація з руки.jsonl, відповіді — складач над запитом.

Розмір кожного запиту моделі за весь хід (знаків, оцінка токенів `міра_токенів`, рядків пулу) — ДО/ПІСЛЯ наряду
Ядро-запит-складання-обсяг. Мосту не кличе. Запуск з кореня:
`python3 аудит/проби/ядро-запит-обсяг/вимір_запитів.py аудит/проби/ядро-вантаж-сайт-2911/ядро/1/с7`
(`env ВИХІД=<тека>` — ще й тіла запитів файлами)."""
import json, os, sys, time, gzip, shutil
ПРОХІД_ = os.path.abspath(sys.argv[1])
ДЖ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "джерела"))
sys.path.insert(0, ДЖ); os.chdir(ДЖ)
import bridge
from міра_токенів import токенів
from ядро.тести import обвязка
ПРОХІД = ПРОХІД_
рядки = [json.loads(р) for р in open(os.path.join(ПРОХІД, "руки.jsonl"), encoding="utf-8")]
ситуація = рядки[-1]["ситуація"]
каталог = os.path.join(ДЖ, "каталог_повний.xml")
if not os.path.exists(каталог):
    with gzip.open(os.path.join(ДЖ, "..", "каталог_повний.xml.gz"), "rb") as в, open(каталог, "wb") as н:
        shutil.copyfileobj(в, н)
профіль = json.load(open(os.environ.get("ПРОФІЛЬ", os.path.join(ДЖ, "фікстури", "профіль_ж3_с7.json"))))
ВИХІД = os.environ.get("ВИХІД")
if ВИХІД: os.makedirs(ВИХІД, exist_ok=True)
вхід = {"розмова": "с7-обсяг", "сід": int(os.environ.get("SID", "178637")), "дата": "2026-11-29", "ситуація": ситуація,
        "профіль": профіль, "каталог": каталог,
        "модель": {"вихід": 4000, "межа_повідомлень": 396000, "вікно": 200000, "джерело_вікна": "model_docs",
                   "мова_картки": "uk"},
        "перемикачі": {"вибір": "list", "запис": "повний", "частин": 1, "записи_речі": "нові"}}
журнал = []
def відп(**поля):
    return {"текст": json.dumps({"version": "1", **поля}, ensure_ascii=False)}
def складач(з):
    тіло = json.loads(з["модель"]["messages"][0]["content"])
    текст = з["модель"]["messages"][0]["content"]
    журнал.append({"рука": з["рука"], "вид": з["вид"], "ключ": з["ключ"], "знаків": len(текст),
                   "оцінка": токенів(текст), "фото": len(з.get("фото") or ()),
                   "рядків": len((тіло.get("pool") or тіло.get("candidates") or {}).get("rows", ()))})
    if ВИХІД:
        json.dump(з, open(os.path.join(ВИХІД, "%02d_%s_%s.json" % (len(журнал), з["рука"], з["вид"])), "w"), ensure_ascii=False)
    if з["вид"] == "складання":
        к = тіло["pool"]["cols"]; види = {}
        for р in тіло["pool"]["rows"]:
            види.setdefault(р[к.index("kind")], []).append(р[к.index("n")])
        основа = [в for в in ("dress",) if в in види]
        образи = []
        for і in range(10):
            речі = []
            for вид in ("dress", "shoes", "bag", "outerwear", "earrings"):
                if вид in види: речі.append(види[вид][і % len(види[вид])])
            образи.append({"id": f"o{і+1}", "items": речі})
        return відп(outfits=образи)
    if з["вид"] == "ремонт":
        return відп(outfits=[{"id": о["id"], "items": о["items"]} for о in тіло["verdict"]])
    if з["вид"] == "вибір":
        return відп(chosen=тіло["verdict"][0]["id"])
    if "facts" in тіло:
        return {"текст": json.dumps({"sections": {}}, ensure_ascii=False)}
    return dict(відп(text="Fixture outfit.", about_items=[{"n": р["n"], "text": "Fixture item."} for р in тіло["outfit"]["items"]]),
                фото=[ф["n"] for ф in з["фото"]])
відповідач = обвязка._руки_без_коду(складач)
def повний(з):
    if з["вид"] in ("образ", "перелік"):
        текст = з["модель"]["messages"][0]["content"]
        журнал.append({"рука": з["рука"], "вид": з["вид"], "ключ": з["ключ"], "знаків": len(текст), "оцінка": токенів(текст), "фото": 0, "рядків": 0})
    return відповідач(з)
повний.без_коду = False
from types import SimpleNamespace
т0 = time.time()
кінець, _ = обвязка.прогнати(SimpleNamespace(виклик=lambda з: bridge.виклик("ядро", з)), вхід, повний)
for з in журнал:
    print(json.dumps(з, ensure_ascii=False))
print("секунд", round(time.time() - т0, 1), "запитів", len(журнал), "оцінка разом", sum(з["оцінка"] for з in журнал),
      "картки", [(к["рука"], len(к["речі"])) for к in кінець["картки"]], "відмови", [(в["рука"], (в.get("збій") or {}).get("вид")) for в in кінець.get("відмови", [])])
