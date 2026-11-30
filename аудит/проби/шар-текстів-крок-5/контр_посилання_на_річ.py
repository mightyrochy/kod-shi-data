# -*- coding: utf-8 -*-
"""Прохід #5117 (48219552): причини відхилень `текст_картки` як є і за умови, що посилання на факт зі станом item
дописано в about (аргумент «як_є» | «речі»), плюс відхилені речення перших відповідей рук 1–2. Без моделі.
Запуск з кореня: python3 аудит/проби/шар-текстів-крок-5/контр_посилання_на_річ.py як_є"""
import json,sys
sys.path.insert(0,"аудит/проби/шар-текстів-крок-5"); sys.path.insert(0,"джерела")
import повтор_межі as п
import межа_текстів as мт
from collections import Counter
режим=sys.argv[1]
orig=мт.Межа._речення
def пат(self,ч,де):
    if режим=="речі" and isinstance(ч,dict) and isinstance(ч.get("about"),dict) and isinstance(ч.get("says"),str):
        _,пос,_=мт.зняти_посилання(" ".join(ч["says"].split()))
        ч=dict(ч,about=dict(ч["about"],**{н:"item" for н in пос if н not in ч["about"] and self.факти.get(н,{}).get("state")=="item"}))
    return orig(self,ч,де)
мт.Межа._речення=пат
for сц in ("с3","с7"):
    for р in п.повтор(f"аудит/проби/шар-текстів-крок-5/прохід-{сц}/ядро/1/{сц}/обміни.jsonl"):
        print(сц,р["обмін"],"фото",р.get("фото"),р.get("причини"))
print("=== деталі")
from ядро import розбір
for сц,нн in (("с3",[18,22]),("с7",[14,17])):
    for номер,тіло,текст,тексти in п.обміни(f"аудит/проби/шар-текстів-крок-5/прохід-{сц}/ядро/1/{сц}/обміни.jsonl"):
        if номер not in нн: continue
        м=п.межа_з(тіло); д=розбір._дані({"текст":текст},"опис",1,усе_за_схемою=False)
        _,розб,_=розбір._тексти_картки(д,м)
        for р in розб:
            ф={н:{k:v for k,v in м.факти[н].items() if k in("state","field","label","value")} for н in (р.get("about") or {}) if н in м.факти}
            print(сц,номер,р.get("частина"),р["чому"],р.get("про"),"|",р.get("зняте"),"| about",р.get("about"),"| факти",json.dumps(ф,ensure_ascii=False)[:300])
