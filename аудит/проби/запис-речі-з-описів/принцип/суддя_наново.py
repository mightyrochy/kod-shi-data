"""Чи суперечить чинний код опису (#6058, принцип п.1): 60 речей вибірки, текст без фото. Модель бачить чинний опис і
чинні коди полів правил та її слів і називає коди, які опис прямо заперечує. Один виклик `claude -p` на річ."""
import json, glob, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.getcwd())
from ядро import запис
from ядро.записи_речей import записи
from ядро.договір_розмови import ЧАСТИНИ_ЗАПИСУ
з = записи()
нові = {}
правила = json.load(open('/tmp/суддя/правила60б.json'))
for і_, р_ in json.load(open('/tmp/суддя/наново.json')).items():
    t = р_['текст']
    try:
        к_ = json.loads(t[t.index('{'):t.rindex('}') + 1])['code']
        t2 = правила[і_]['текст']; п_ = json.loads(t2[t2.index('{'):t2.rindex('}') + 1])['code']
        нові[і_] = {k: v for k, v in к_.items() if k in п_}
    except (ValueError, KeyError): pass
ids = list(нові)
СИСТ = ("You check a code record of a clothing item against its description. Codes come from a fixed table; {\"uncertain\": [a, b]} means one of the two; each "
        "field shows its code and the code's meaning. List only fields whose code the description clearly "
        "contradicts (the description states another value). Do not list fields the description does not mention. "
        'Return only JSON [{"field": <name>, "code": <code>, "description_says": <short quote>}], or [] if none.')
def поля(і):
    місце = з[і]['місце']; к = нові[і]; вихід = {}
    for п in к:
        в = к.get(п)
        if в in (None, "невідомо") or п in ("dressiness", "warmth", "colour"): continue
        сп = запис.ПОЛЯ.get(п, {}).get("значення", {})
        межі = сп.get("межі", {}) if isinstance(в, str) else {}
        вихід[п] = {"code": в, "meaning": межі[в]} if isinstance(в, str) and межі.get(в) else {"code": в}
    return вихід
def виклик(і):
    текст = json.dumps({"description": з[і]['опис'], "codes": поля(і)}, ensure_ascii=False)
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": текст}]}}, ensure_ascii=False) + "\n"
    п = subprocess.run(["/opt/node22/bin/claude", "-p", "--model", "haiku", "--effort", "high", "--tools", "", "--strict-mcp-config", "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--system-prompt", СИСТ], input=вхід, capture_output=True, text=True, timeout=600, cwd="/tmp/суддя", env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for л in п.stdout.splitlines():
        try: о = json.loads(л)
        except ValueError: continue
        if о.get("type") == "result":
            t = о.get("result") or ""
            try: return і, json.loads(t[t.index("["):t.rindex("]") + 1])
            except ValueError: return і, {"сире": t}
    return і, None
with ThreadPoolExecutor(8) as пул: рез = dict(пул.map(виклик, ids))
json.dump(рез, open('/tmp/суддя/суддя_наново.json', 'w'), ensure_ascii=False, indent=1)
print(len(рез), sum(len(v) for v in рез.values() if isinstance(v, list)))
