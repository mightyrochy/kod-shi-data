"""Новий крок коду (форма з усіма полями місця, один виклик, effort high) на ЧИННИХ описах речей, де суддя знайшов
суперечність. Фото не читає."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.getcwd())
from ядро import запис
from ядро.записи_речей import записи
з = записи()
суд = json.load(open('/tmp/суддя/суддя.json'))
ids = [і for і, v in суд.items() if isinstance(v, list) and v]
def виклик(і):
    місце = з[і]['місце']
    поля = [п for п in запис.поля_моделі(місце) if п not in запис.ВИВЕДЕНІ]
    повне = запис.підказка_фактів("<<D>>", місце, поля=поля)
    стале = повне[:повне.rindex("\nDescription: ")]
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": "Description: " + json.dumps(з[і]['опис'], ensure_ascii=False)}]}}, ensure_ascii=False) + "\n"
    п = subprocess.run(["/opt/node22/bin/claude", "-p", "--model", "haiku", "--effort", "high", "--tools", "", "--strict-mcp-config", "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--system-prompt", "You write the code record of one clothing item. Return only JSON.\n" + стале], input=вхід, capture_output=True, text=True, timeout=600, cwd="/tmp/суддя", env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for л in п.stdout.splitlines():
        try: о = json.loads(л)
        except ValueError: continue
        if о.get("type") == "result":
            u = о["usage"]
            return і, {"текст": о.get("result"), "вхід_новий": u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0), "кеш": u.get("cache_read_input_tokens", 0), "вихід": u.get("output_tokens")}
    return і, None
with ThreadPoolExecutor(8) as пул: рез = dict(пул.map(виклик, ids))
json.dump(рез, open('/tmp/суддя/наново.json', 'w'), ensure_ascii=False)
print(len(рез))
