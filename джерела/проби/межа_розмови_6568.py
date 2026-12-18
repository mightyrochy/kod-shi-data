# -*- coding: utf-8 -*-
"""Заміри наряду #6568: скільки відповідей розмови на записаних прогонах іде в повтор за межею «знак замість назви».

Записи — `аудит/проби/{Прогін-пачки-1218-хмара,Прогін-пачки-1217-хмара-3,розмова-перелік-1,розмова-перелік-2,
розмова-інструменти-6477}/**/обмін*.json`; відповіді моделі зроблено на старому промпті (без знаків), тож число — верхня
межа: нова модель назви пише знаком. Старий сторож показу (`знятиНепридатніРеченняП` на `main` aaa5948db) на цих самих
відповідях зняв 5 речень у 3 відповідях («волcurrent» двічі, сміття 6477 один раз).

    python3 джерела/проби/межа_розмови_6568.py
"""
import collections
import glob
import json
import os
import sys

ТУТ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ТУТ))
from межа_текстів import Межа  # noqa: E402

КОРІНЬ = os.path.join(os.path.dirname(os.path.dirname(ТУТ)), "аудит", "проби")
ТЕКИ = ("Прогін-пачки-1218-хмара", "Прогін-пачки-1217-хмара-3", "розмова-перелік-1", "розмова-перелік-2",
        "розмова-інструменти-6477")


def розмови():
    """(тека, файл, тіло запиту, текст відповіді) кожного обміну розмови."""
    for тека in ТЕКИ:
        for файл in sorted(glob.glob(os.path.join(КОРІНЬ, тека, "**", "*.json"), recursive=True)):
            if "/обмін" not in файл:
                continue
            try:
                запис = json.load(open(файл, encoding="utf-8"))
            except ValueError:
                continue
            if not isinstance(запис, dict) or "запит" not in запис or "відповідь" not in запис:
                continue
            запит, відповідь = запис["запит"], запис["відповідь"]
            if isinstance(запит, dict) and "messages" in запит:
                вміст = запит["messages"][0]["content"]
                шматки = [ч["text"] for ч in вміст if isinstance(ч, dict) and ч.get("type") == "text"] \
                    if isinstance(вміст, list) else [вміст]
                шматки = [т for т in шматки if починається_завданням(т)]
                try:
                    тіло = json.loads(шматки[-1])
                except (IndexError, ValueError):
                    continue
            elif isinstance(запит, dict):
                тіло = запит
            else:
                continue
            завдання = тіло.get("task")
            if not (isinstance(завдання, dict) and str(завдання.get("role", "")).startswith("You are the stylist of the app talking")):
                continue
            if isinstance(відповідь, dict) and "body" in відповідь:
                try:
                    відповідь = "".join(б.get("text", "") for б in json.loads(відповідь["body"]).get("content", []))
                except ValueError:
                    continue
            if isinstance(відповідь, str):
                yield тека, файл, тіло, відповідь


def починається_завданням(текст):
    return isinstance(текст, str) and текст.startswith('{"task":')


def текст_відповіді(відповідь):
    try:
        ціле = json.loads(відповідь)
    except ValueError:
        return відповідь
    return ціле["reply"] if isinstance(ціле, dict) and isinstance(ціле.get("reply"), str) else відповідь


def main():
    бачені, лічба, слова = set(), collections.Counter(), collections.Counter()
    for тека, файл, тіло, відповідь in розмови():
        ключ = (тека, json.dumps(тіло, sort_keys=True, ensure_ascii=False), відповідь)
        if ключ in бачені:
            continue
        бачені.add(ключ)
        ряд = "друга" if "tool_result" in тіло else "перша"
        лічба[ряд] += 1
        _, чому = Межа().підставити_знаки(текст_відповіді(відповідь))
        if чому:
            лічба[ряд + "_у_повтор"] += 1
            if "outside a sign (" in чому:
                слова.update(чому.split("outside a sign (", 1)[1].split("):", 1)[0].split(", "))
    print("відповідей:", dict(лічба))
    print("слова, що назвав би повтор:", dict(слова.most_common(25)))


if __name__ == "__main__":
    main()
