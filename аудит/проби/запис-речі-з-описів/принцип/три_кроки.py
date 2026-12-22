"""Принцип на малому (#6058): ті самі 12 описів, без фото. Крок 2 — дані крамниці окремим викликом лише з картки (поля
крамниці, лінія, утеплення, висота підбора); крок 3 — код з опису формою з усіма полями місця. Кожен — окремий виклик
`claude -p` (Haiku), двічі."""
import json, glob, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.getcwd()); sys.path.insert(0, "../аудит/проби/запис-речі-з-описів/опис-від-фото")
import фід_розбір
from ядро import запис
from ядро.записи_речей import записи
from код import слова_крамниці
оп = {}
for f in glob.glob('/tmp/в60/опис_*.json'):
    for r in json.load(open(f)): оп[r['id']] = r
оффери = {о["id"]: о for о in фід_розбір.читати_yml("/tmp/br/каталог_повний.xml")[0]}
з = записи()
ids = sorted({р['ід'] for р in json.load(open('/tmp/малий/код_двічі.json'))})
КРАМНИЦЯ = [п for п, о in запис.ПОЛЯ.items() if о['джерела'] == ['крамниця']] + ["lining", "insulation", "heel_cm"]


def поля_кроку(місце, крок):
    поля = [п for п in запис.поля_моделі(місце) if п not in запис.ВИВЕДЕНІ]
    return [п for п in поля if (п in КРАМНИЦЯ) == (крок == 2)]


def виклик(арг):
    і, крок, раз = арг
    місце = з[і]['місце']
    if крок == 2:
        текст = запис.підказка_фактів("", місце, картка=True, слова_крамниці=слова_крамниці(оффери.get(і, {})),
                                      поля=поля_кроку(місце, 2))
    else:
        текст = (запис.підказка_фактів(оп[і]['description'], місце, поля=поля_кроку(місце, 3))
                 + "\nWarmth seen in the photos: " + json.dumps(оп[і].get('warmth')) + ".")
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": текст}]}},
                      ensure_ascii=False) + "\n"
    п = subprocess.run(["/opt/node22/bin/claude", "-p", "--model", "haiku", "--effort", "low", "--tools", "",
                        "--strict-mcp-config", "--no-session-persistence", "--input-format", "stream-json",
                        "--output-format", "stream-json", "--verbose", "--system-prompt",
                        "You write the code record of one clothing item. Return only JSON."],
                       input=вхід, capture_output=True, text=True, timeout=600, cwd="/tmp/малий",
                       env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for л in п.stdout.splitlines():
        try:
            о = json.loads(л)
        except ValueError:
            continue
        if о.get("type") == "result":
            u = о.get("usage", {})
            return {"ід": і, "крок": крок, "раз": раз, "текст": о.get("result"),
                    "вхід": u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                    + u.get("cache_read_input_tokens", 0), "вихід": u.get("output_tokens")}
    return {"ід": і, "крок": крок, "раз": раз, "помилка": п.stderr[-300:]}


with ThreadPoolExecutor(6) as пул:
    рез = list(пул.map(виклик, [(і, к, р) for і in ids for к in (2, 3) for р in (1, 2)]))
json.dump(рез, open('/tmp/малий/три_кроки.json', 'w'), ensure_ascii=False)
print(len(рез), sum('текст' in р for р in рез))
