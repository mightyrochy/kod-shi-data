#!/usr/bin/env python3
"""Прилад проби: зведення сцени з запису стенда — картки рук, речі каталогу руки 1, опис, ходи чату після збирання.
Аргумент — тека `знімки` сцени або `<git-ref>:<шлях до теки знімки>` (тоді файли читає `git show`)."""
import json, subprocess, sys

def читати(тека, ім):
    if ":" in тека and not тека.startswith("/"):
        ref, шлях = тека.split(":", 1)
        try:
            return json.loads(subprocess.check_output(["git", "show", f"{ref}:{шлях}/{ім}"], stderr=subprocess.DEVNULL))
        except subprocess.CalledProcessError:
            return None
    try:
        return json.load(open(f"{тека}/{ім}", encoding="utf-8"))
    except FileNotFoundError:
        return None

for тека in sys.argv[1:]:
    в = читати(тека, "вихід_збору_seed3.json")
    if в is None:
        print(json.dumps({"тека": тека, "вихід_збору": None}, ensure_ascii=False)); continue
    картки = []
    for к in в["картки"]:
        т = к.get("текст") or ""
        картки.append({"рука": к["рука"], "збій": bool(к["збій"]), "речей": len(к["речі"]),
                       "з_каталогу": sum(1 for р in к["речі"] if str(р["id"]).startswith("ж")),
                       "опис_чому": "Чому цей образ" in т})
    р1 = [к for к in картки if к["рука"] == 1]
    ч = читати(тека, "чати_після_збирання_seed3.json") or []
    print(json.dumps({"тека": тека, "смуга_погоди": в.get("смуга_погоди"), "карток": len(картки),
                      "зі_збоєм": sum(к["збій"] for к in картки), "рука_1": р1[0] if р1 else None,
                      "порядок_рук": [к["рука"] for к in картки],
                      "ходи_чату": [{"хід": х["хід"], "відповідь": " ".join(р["текст"] for р in х["відповідь"])[:120],
                                     "різниця": х["різниця"][0]} for х in ч]}, ensure_ascii=False, indent=1))
