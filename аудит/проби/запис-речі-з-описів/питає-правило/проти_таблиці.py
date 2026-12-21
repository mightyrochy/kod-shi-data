"""Те саме фото, та сама модель: питання таблиці (проба «повернення», рука «прямо») проти умови правила (рука «фото»).
Відповідь таблиці читають ті самі читачі правил, тож видно саму ціну перекладу «умова ↔ поле».

    python3 проти_таблиці.py
"""
import collections, json

import лічба as Л, питання as П

НЕВ = {"hidden", "unknown", "not said", None, ""}


def значення(в):
    if isinstance(в, dict) and "uncertain" in в:
        return {"не_певний": [к for к in в["uncertain"] if к not in НЕВ]}
    if isinstance(в, dict):
        return "невідомо" if "unknown" in в else {к: значення(х) for к, х in в.items()}
    if isinstance(в, list):
        return [значення(х) for х in в]
    return "невідомо" if в in НЕВ else в


речі = {р["id"]: р for р in json.loads((П.ТУТ.parent / "повернення/речі.json").read_text(encoding="utf-8"))}
таблиця, питано = {}, {}
for ід, р in речі.items():
    в = json.loads((П.ТУТ.parent / f"повернення/відповіді/{ід}_цілий.json").read_text(encoding="utf-8"))["прямо"]
    питано[ід] = set(в)
    код = {п: значення(х.get("answer") if isinstance(х, dict) else х) for п, х in в.items()}
    if код.get("toe_opening") == "open":
        код["toe_shape"] = "open"
    elif isinstance(код.get("toe_contour"), str):
        код["toe_shape"] = код["toe_contour"]
    try:
        річ = П.читати({"id": ід, "слот": р["місце"], "мітки_речі": {"місце": р["місце"], "код": код}, "фото": ("x.jpg",)})
        таблиця[ід] = {п[0]: п[4](річ) for п in П.для(р["місце"])}
    except Exception as е:  # noqa: BLE001
        print("не читається", ід, repr(е)[:150])
спільні = ("ноги_вище_середини_стегна", "коліна_відкриті", "край_на_стегнах", "край_на_литці", "нижче_коліна", "декольте", "плече_голе",
           "руки_голі", "живіт_голий", "квадрат_на_грудях", "нема_чим_закрити", "два_ряди_ґудзиків", "є_рисунок", "рисунок_видно_здалеку",
           "рисунок_більший_за_долоню", "один_великий_мотив", "є_метал", "метал_жовтий", "метал_білий", "голі_пальці", "гола_пʼята", "гладка_підошва")
фото = {ід: д["відповіді"] for ід, д in Л.рука("фото").items()}
ч = Л.чинне(фото)
око = json.loads((П.ТУТ / "оком.json").read_text(encoding="utf-8"))
ПОЛЕ = {"ґудзиків": "front_closure", "закрити": "front_closure", "рисунок": "print", "мотив": "print", "метал": "metal_tone", "пальці": "toe_opening",
        "пʼята": "heel_opening", "підошва": "tread", "декольте": "neckline", "грудях": "neckline", "плече": "neckline", "руки": "sleeve_length"}


def річи_без(ід, к):
    """Чи таблиця цього поля в тій пробі не питала (рисунок у взуття)."""
    поле = next((п for с, п in ПОЛЕ.items() if с in к), "length")
    return поле not in питано[ід]


л = collections.Counter()
for ід in таблиця if __name__ == "__main__" else ():
    for к in спільні:
        if к not in таблиця[ід] or річи_без(ід, к):
            continue
        т, ф = таблиця[ід][к], фото[ід][к]
        л["однакові" if т == ф else "так проти ні" if None not in (т, ф) else "таблиця мовчить" if т is None else "умова мовчить"] += 1
        if т != ф:
            print(ід, к, "умова:", ф, "таблиця з фото:", т, "чинний:", ч[ід][к], "оком:", око.get(ід, {}).get(к, "—"))
if __name__ == "__main__":
    print(dict(л))
