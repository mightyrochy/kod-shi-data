"""Речення, які жінка бачила в «Чому цей образ» і «Як це носити» руки 1–2, з ознаками."""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import обміни as О
ОЗНАКИ = {
    "шаблон_покупки": r"Перед покупкою",
    "запасний_невідомого": r"Не вдалося перевірити",
    "недоступне": r"недоступне",
    "третя_особа": r"\b(Стилістка|Стиліст|Люстерко)\b",
    "вирок_проти_образу": r"надто|не відповіда|перерізає|простіш|не вписується|суперечить|нічого не втратить|перевищує",
    "з_малої": r"^[a-zа-яіїєґ]",
    "латиниця": r"[A-Za-z]{3,}",
}
лік = collections.defaultdict(collections.Counter)
for с in О.сцени() + ["S:" + x for x in О.сцени(О.SONNET)]:
    т = os.path.join(О.SONNET, с[2:]) if с.startswith("S:") else os.path.join(О.ПРОГІН, с)
    з = О.звіт_ядра(т)
    if not з: continue
    м = "sonnet" if с.startswith("S:") else "місцева"
    for к in з["картки"]:
        if к["рука"] not in (1, 2): continue
        текст = к.get("текст") or ""
        м1 = re.search(r"Чому цей образ(.*?)(Приміряти на себе|Або додати картинку|Вдягнеш\?)", текст, re.S)
        if not м1: continue
        тіло = м1.group(1).replace("Як це носити", "\n")
        речення = [р.strip() for р in re.split(r"(?<=[.!?])\s*|\n", тіло) if len(р.strip()) > 3]
        ключ = (м, к["рука"])
        лік[ключ]["карток"] += 1
        лік[ключ]["речень"] += len(речення)
        for р in речення:
            for н, в in ОЗНАКИ.items():
                if re.search(в, р): лік[ключ][н] += 1
        if к["рука"] == 1:
            print(с, len(речення), [н for р in речення for н, в in ОЗНАКИ.items() if re.search(в, р)])
for к, в in лік.items(): print(к, dict(в))
