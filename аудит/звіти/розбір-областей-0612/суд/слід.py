"""Які файли джерела/ реально виконуються, коли суд ядра судить записаний склад ж8_зима (рука 1, прогін 06.12)."""
import sys, os, json, unittest
sys.dont_write_bytecode=True
К='/home/user/kod-shi-data/джерела'
sys.path.insert(0,К)
os.chdir('/tmp')
виконано={}
def трас(кадр, подія, арг):
    if подія=='call':
        ф=кадр.f_code.co_filename
        if ф.startswith(К):
            виконано.setdefault(os.path.relpath(ф,К),set()).add(кадр.f_code.co_name)
    return None
import importlib
т=importlib.import_module('ядро.тести.тест_н2')
from ядро import суд, знання
# 1) лише суд: вирок над складом ж8 (без пори), трасування тільки під час суд.судити
case=т.БлискУдень('test_пори_не_названо_утримане'); case.setUp()
оригінал=суд.судити
def обгортка(*a,**k):
    sys.settrace(трас)
    try: return оригінал(*a,**k)
    finally: sys.settrace(None)
суд.судити=обгортка
вирок, ід = case._вирок("іду на роботу пішки, мінус десять", [])
суд.судити=оригінал
json.dump({ф:sorted(ф_) for ф,ф_ in виконано.items()}, open('/tmp/розбір/суд/слід_суду_ж8.json','w'), ensure_ascii=False, indent=1)
print(len(виконано),'файлів виконано в суд.судити')
for ф in sorted(виконано): print(ф, len(виконано[ф]))
# стани правил над цим складом на поточному main
стани={к:в for к,в in вирок.чекліст.items()}
json.dump({'чекліст':стани,'заяви':[(з.правило,з.код,з.значення.get('регістр'),bool(з.значення.get('утримано'))) for з in вирок.заяви]},
          open('/tmp/розбір/суд/вирок_ж8_main.json','w'),ensure_ascii=False,indent=1)
