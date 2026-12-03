"""Усі записані відповіді розмови прогону `автоживий-2b616664` — через читач `ядро.ситуація.розібрати`.

Запуск із кореня репозиторію: `python3 аудит/звіти/розмова-розбір-2b616664/лічба.py`. Моделі не кличе.
Питання: що відкидає відповідь мовної моделі — огорожа коду довкола JSON чи сама відповідь."""
import collections
import glob
import json
import os
import re
import sys

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(КОРІНЬ, "джерела"))
from ядро import ситуація  # noqa: E402

ПРОГІН = os.path.join(КОРІНЬ, "аудит", "проби", "автоживий-2b616664e04290b1429019ba16a8d76ae21a3ac6")
ОГОРОЖА = re.compile(r"```(?:json)?\s*\n(.*)\n```", re.S)


def головне():
    усього, огорож, моделі = 0, 0, collections.Counter()
    як_є, без_огорожі, без_луни = collections.Counter(), collections.Counter(), collections.Counter()
    причини_луни = collections.Counter()
    причини, сцени, повтори = collections.Counter(), collections.defaultdict(list), collections.Counter()
    for файл in sorted(glob.glob(os.path.join(ПРОГІН, "*", "VIDPOVIDI", "обмін", "*.json"))):
        обмін = json.load(open(файл, encoding="utf-8"))
        вміст = обмін["запит"]["messages"][0]["content"]
        запит = вміст[0]["text"] if isinstance(вміст, list) else вміст
        if "talking with a woman" not in запит[:500]:
            continue
        усього += 1
        вхід = json.loads(запит)
        if "retry" in вхід:
            повтори[вхід["retry"].get("reason")] += 1
        моделі[(обмін["запит"].get("model"), (обмін["відповідь"].get("headers") or {}).get("x-model"))] += 1
        текст = json.loads(обмін["відповідь"]["body"])["content"][0]["text"]
        репліки = [{"хто": "вона" if р["who"] == "her" else "стилістка", "текст": р["text"]}
                   for р in вхід.get("conversation", [])]
        огорож += bool(ОГОРОЖА.fullmatch(текст.strip()))
        голе = (ОГОРОЖА.fullmatch(текст.strip()) or [None, текст])[1]
        try:  # третій вимір: з відповіді прибрано ще й розділи, що мають назву розділу входу (луна входу)
            обʼєкт = json.loads(голе)
            чисте = json.dumps({к: в for к, в in обʼєкт.items() if к not in вхід}, ensure_ascii=False)
        except ValueError:
            чисте = голе
        for лічильник, тіло in ((як_є, текст), (без_огорожі, голе), (без_луни, чисте)):
            try:
                ситуація.розібрати(тіло, репліки, None)
                вердикт = "прийнято"
            except ситуація._НеЗаСхемою as п:
                вердикт = "не JSON" if str(п.що).startswith("not JSON") else "не за схемою"
                if лічильник is без_огорожі:
                    причини[f"{п.поле} — {str(п.що)[:60]}"] += 1
                if лічильник is без_луни:
                    причини_луни[f"{п.поле} — {str(п.що)[:60]}"] += 1
            лічильник[вердикт] += 1
        сцени[os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(файл))))].append(вердикт == "прийнято")
    print(f"відповідей розмови: {усього}; сцен із розмовою: {len(сцени)}")
    print("модель у запиті → модель, що відповіла:", dict(моделі))
    print("відповідей, цілком загорнутих в огорожу ```:", огорож)
    print("читач на відповіді як є:", dict(як_є))
    print("читач на відповіді без огорожі:", dict(без_огорожі))
    print("сцен, де без огорожі прийнято хоч одну відповідь:", sum(any(в) for в in сцени.values()), "із", len(сцени))
    print("причина, яку продукт назвав моделі в повторі:", dict(повтори))
    print("причини без огорожі:")
    for причина, шт in причини.most_common():
        print(f"  {шт:>3}  {причина}")
    print("читач на відповіді без огорожі й без розділів із назвою розділу входу:", dict(без_луни))
    for причина, шт in причини_луни.most_common():
        print(f"  {шт:>3}  {причина}")


if __name__ == "__main__":
    головне()
