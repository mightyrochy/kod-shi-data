import json, glob, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.getcwd())
from ядро import запис
from ядро.записи_речей import записи
з = записи()
оп = {}
for f in glob.glob('/tmp/в60/опис_*.json'):
    for r in json.load(open(f)): оп[r['id']] = r
ids = [і for і in оп if з[і]['місце'] == 'сукня'][:6]
def виклик(і):
    повне = запис.підказка_фактів("<<DESC>>", 'сукня')
    сталe = повне[:повне.rindex("\nDescription: ")]
    сист = "You write the code record of one clothing item. Return only JSON.\n" + сталe
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": "Description: " + json.dumps(оп[і]['description'], ensure_ascii=False)}]}}, ensure_ascii=False) + "\n"
    п = subprocess.run(["/opt/node22/bin/claude", "-p", "--model", "haiku", "--effort", "low", "--tools", "", "--strict-mcp-config", "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--system-prompt", сист], input=вхід, capture_output=True, text=True, timeout=600, cwd="/tmp/малий", env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for л in п.stdout.splitlines():
        try: о = json.loads(л)
        except ValueError: continue
        if о.get("type") == "result":
            u = о["usage"]; return (u.get("input_tokens"), u.get("cache_creation_input_tokens"), u.get("cache_read_input_tokens"), u.get("output_tokens"))
рез = [виклик(ids[0])]
with ThreadPoolExecutor(5) as пул: рез += list(пул.map(виклик, ids[1:]))
print("новий вхід, запис у кеш, читання з кешу, вихід:", рез)
