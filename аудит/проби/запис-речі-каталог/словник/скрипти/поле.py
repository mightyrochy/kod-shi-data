"""Огляд поля для рішень: покриття, конфлікти з прикладом, часті фрази без коду. Аргументи: журнал опису, поле…"""
import os, json, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import рішення as Р, фрази as Ф
рішення = json.load(open(os.path.join(Р.ТЕКА, "рішення.json"), encoding="utf-8"))
м = json.load(open("джерела/ядро/дані/мітки_речі.json", encoding="utf-8"))["поля"]
ост = {}
for з in map(json.loads, open(sys.argv[1], encoding="utf-8")):
    ост[з["ід"]] = з
зап = [з["запис"] for з in ост.values() if з["статус"] == "ok" and isinstance(з["запис"].get("місце"), str)]
for поле in sys.argv[2:]:
    р = рішення[поле]
    голови = tuple(г for г in р if г not in Р.СЛУЖБОВІ_КЛЮЧІ)
    приймає = lambda ф: not any(с in р["не_поле"] for с in ф.split(" "))
    свої = [з for з in зап if з["місце"] in м[поле]["де"]]
    л, пари, приклад, без, коди = (collections.Counter(), collections.Counter(), {}, collections.Counter(),
                                   collections.Counter())
    for з in свої:
        к = Р.коди_опису(з["опис"], поле, р)
        л["жодного" if not к else "один" if len(к) == 1 else "кілька"] += 1
        if len(к) == 1:
            коди[next(iter(к))] += 1
        if len(к) > 1:
            п = " + ".join(sorted(к)); пари[п] += 1
            приклад.setdefault(п, [ф for ф in Ф.найдовші_фрази(з["опис"], голови, приймає, р.get("після_голови", ()), р.get("перед_головою", ())) if Р.код_фрази(ф, р)][:3])
        без.update(set(ф for ф in Ф.найдовші_фрази(з["опис"], голови, приймає, р.get("після_голови", ()), р.get("перед_головою", ())) if not Р.код_фрази(ф, р)))
    print(f"== {поле} {len(свої)} {dict(л)}")
    print("   один код:", коди.most_common(12))
    for п, н in пари.most_common(5):
        print(f"   {н} {п}: {приклад[п]}")
    print("   без коду:", [(ф[:40], н) for ф, н in без.most_common(25)])
