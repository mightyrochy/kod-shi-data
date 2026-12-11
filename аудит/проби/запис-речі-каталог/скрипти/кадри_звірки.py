"""Кадри й описи 24 випадкових речей проходу описів (`--лише-опис`) — для звірки опису з кадрами.

Запуск: python3 кадри_звірки.py <журнал проходу> <тека виходу>."""
import json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import прохід_каталог as Х
П = Х.П
ост = {}
for л in open(sys.argv[1], encoding="utf-8"):
    р = json.loads(л); ост[р["ід"]] = р
ok = sorted(і for і, р in ост.items() if р["статус"] == "ok")
random.seed(1211)
вибір = random.sample(ok, 24)
рядки = П.рядки_каталогу(); v1 = П.v1(); черга, _ = П.пул(рядки, v1)
за_ід = {п["ід"]: п for п in черга}
for н, і in enumerate(вибір, 1):
    п = за_ід[і]; к, _ = П.картка(v1[п["ід_v1"]], п["слот"], п["фото_рядка"])
    фото, _ = Х.кадри_речі(к)
    тека = os.path.join(sys.argv[2], f"{н:02d}"); os.makedirs(тека, exist_ok=True)
    for м, б in enumerate(фото, 1):
        open(f"{тека}/кадр{м}.jpg", "wb").write(б)
    з = ост[і]["запис"]
    with open(f"{тека}/опис.txt", "w", encoding="utf-8") as ф:
        ф.write(f"ід: {і}\nназва (підпис фото): {к['назва']}\nвид із виклику виду: {json.dumps(з['код'].get('kind'))}; частини: {json.dumps(з['код'].get('parts'), ensure_ascii=False)}\n\nОПИС:\n{з['опис']}\n")
        for ч_н, ч in enumerate(з.get("частини_запису") or [], 1):
            ф.write(f"\nОПИС ЧАСТИНИ {ч_н}:\n{(ч or {}).get('опис', '— нема —')}\n")
    print(н, і, len(фото))
