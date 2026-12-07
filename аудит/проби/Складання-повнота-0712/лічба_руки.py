"""Лічба каталожних образів у записаних запитах складання: образів, речей на образ, доповнень і скількох образів маєвид сумки, шарфа, головного убору, сережок, ременя. Вхід — теки VIDPOVIDI прогону (файли ПАКЕТ із запитом складання,`outfits_wanted`, і відповіддю). Запуск: python3 -I лічба_руки.py <тека VIDPOVIDI> …"""
import json, sys, os
from collections import Counter
for тека in sys.argv[1:]:
    образів, речей, види, доп = 0, [], Counter(), 0
    for f in sorted(os.listdir(тека)):
        if "ПАКЕТ" not in f: continue
        t = open(os.path.join(тека, f)).read()
        i = t.index('{"version"'); j = t.index('── ВІДПОВІДЬ')
        тіло = json.loads(t[i:j].strip())
        if "outfits_wanted" not in тіло: continue
        ki = тіло["pool"]["cols"].index("kind")
        вид = {р[0]: р[ki] for р in тіло["pool"]["rows"]}
        від = t[j:].split("\n", 1)[1]
        відп = json.JSONDecoder().raw_decode(від[від.index("{"):])[0]
        for о in відп["outfits"]:
            образів += 1; речей.append(len(о["items"])); доп += len(о.get("additions") or [])
            for в in set(вид.get(x, "?") for x in о["items"]): види[в] += 1
    print(тека.split("/")[-3], тека.split("/")[-2], f"образів {образів}, речей {min(речей)}–{max(речей)}, середнє {sum(речей)/len(речей):.1f}; доповнень {доп};",
          "з видом:", {в: види[в] for в in ("bag", "scarf", "headwear", "earrings", "belt")})
