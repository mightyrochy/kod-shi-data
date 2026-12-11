"""Збої записів журналу (останній ok-рядок речі) за полем і формою: python3 збої.py <журнал> [прикладів]"""
import json, re, sys, collections
журнал = sys.argv[1]; н = int(sys.argv[2]) if len(sys.argv) > 2 else 2
останні = {}
for л in open(журнал):
    р = json.loads(л)
    if р.get('статус') == 'ok':
        останні[р['ід']] = р['запис'].get('збої', [])
лік = collections.Counter(); речей = collections.Counter(); прик = collections.defaultdict(list)
for ід, зз in останні.items():
    бачено = set()
    for з in зз:
        поле = з.split(':')[0]
        форма = re.sub(r"'[^']*'", "'…'", з.split(':', 1)[1]) if ':' in з else з
        форма = re.sub(r'"[^"]*"', '"…"', форма)
        форма = re.sub(r"\d+(\.\d+)?", "N", форма)[:80]
        к = (поле, форма); лік[к] += 1
        if len(прик[к]) < н: прик[к].append(f"{ід}: {з[:220]}")
        бачено.add(поле)
    for п in бачено: речей[п] += 1
print(f"речей {len(останні)}, зі збоєм {sum(1 for з in останні.values() if з)}")
print("за полем (речей):", речей.most_common(25))
for (п, ф), ч in лік.most_common(60):
    print(f"{ч:5} {п:28} {ф}")
    for x in прик[(п, ф)]: print("        ", x)
