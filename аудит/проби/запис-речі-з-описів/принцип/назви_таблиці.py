"""Чи каже назва коду те саме, що його межа (принцип, п.4). Модель читає таблицю частинами без речей."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.getcwd())
from ядро import запис
рядки = []
def обійти(шлях, з):
    if not isinstance(з, dict): return
    if "коди" in з:
        межі = з.get("межі", {})
        рядки.append(f"{шлях}: " + "; ".join(f"{к} = {межі.get(к, '—')}" for к in з["коди"]))
    for к, в in з.get("частини", {}).items(): обійти(f"{шлях}.{к}", в)
for п, о in запис.ПОЛЯ.items():
    обійти(п, о.get("значення", {}))
print(len(рядки), file=sys.stderr)
СИСТ = ("Below are fields of a clothing code table. Each line: field: code = its boundary; code = its boundary; ... "
        "A model that codes an item reads the code names first. Find codes whose NAME says something different from "
        "its boundary, so a model trusting the name would pick a wrong code (e.g. a code named 'one' whose boundary is "
        "'one or two elements'). Also find field names that mislead about what the field holds. Ignore style; list only "
        "real mismatches. Return only JSON [{\"field\":..., \"code\":..., \"name_says\":..., \"boundary_says\":...}].")
куски = [рядки[і::4] for і in range(4)]
def виклик(к):
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": "\n".join(к)}]}}, ensure_ascii=False) + "\n"
    п = subprocess.run(["/opt/node22/bin/claude", "-p", "--model", "haiku", "--effort", "high", "--tools", "", "--strict-mcp-config", "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--system-prompt", СИСТ], input=вхід, capture_output=True, text=True, timeout=900, cwd="/tmp/назви", env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for л in п.stdout.splitlines():
        try: о = json.loads(л)
        except ValueError: continue
        if о.get("type") == "result":
            t = о.get("result") or ""
            try: return json.loads(t[t.index("["):t.rindex("]") + 1])
            except ValueError: return [{"сире": t}]
    return [{"порожньо": п.stderr[-300:]}]
with ThreadPoolExecutor(4) as пул: рез = [x for r in пул.map(виклик, куски) for x in r]
json.dump(рез, open("/tmp/назви/аудит.json", "w"), ensure_ascii=False, indent=1)
print(len(рез))
