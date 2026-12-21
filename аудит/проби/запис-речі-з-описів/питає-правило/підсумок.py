"""Дві зведені лічби: умова проти поля оком і «чисті» умови.

    python3 підсумок.py -> підсумок.json
"""
import collections, json

import лічба as Л, питання as П
import поля

читай = lambda н: json.loads((П.ТУТ / н).read_text(encoding="utf-8"))  # noqa: E731
око = {ід: dict(д) for ід, д in читай("оком.json").items() if ід != "про"}
for ід, д in читай("оком2.json").items():
    if ід != "про":
        око.setdefault(ід, {}).update(д)
ф, ф2, о = ({ід: д["відповіді"] for ід, д in Л.рука(р).items()} for р in ("фото", "фото2", "опис"))
т, _ = поля.умови("поля")
пари = collections.Counter()
for ід in т:
    for к, х in т[ід].items():
        if None not in (х, ф[ід][к]) and х != ф[ід][к]:
            п = око[ід][к]
            пари["спірно" if п == "спірно" else "правий вислів правила" if п == ф[ід][к] else "праве поле таблиці"] += 1
текст = collections.Counter()
for ід, д in читай("оком.json").items():
    for к, п in (д.items() if ід != "про" else ()):
        if п != "спірно":
            текст["мовчить" if о[ід][к] is None else "вірно" if о[ід][к] == п else "хибно"] += 1
гойдаються = {к for ід in ф for к in ф[ід] if None not in (ф[ід][к], ф2[ід][к]) and ф[ід][к] != ф2[ід][к]}
хибні = {к for ід, д in око.items() for к, п in д.items() if п != "спірно" and ф[ід][к] not in (None, п)}
спірні = {к for д in око.values() for к, п in д.items() if п == "спірно"}
є_так = {к for д in ф.values() for к, х in д.items() if х == "так"}
усі = {п[0] for п in П.ПИТАННЯ}
вихід = {"умова ~ поле, так проти ні": dict(пари), "опис на парах оком.json": dict(текст),
         "гойдаються між двома читаннями": sorted(гойдаються), "хибні хоч раз": sorted(хибні), "спірна межа": sorted(спірні - хибні - гойдаються),
         "чисті, «так» бувало": sorted(є_так - гойдаються - хибні - спірні), "жодного «так» на 32 речах": sorted(усі - є_так - гойдаються - хибні - спірні)}
(П.ТУТ / "підсумок.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(json.dumps(вихід, ensure_ascii=False, indent=1))
print({к: len(в) for к, в in вихід.items()})
