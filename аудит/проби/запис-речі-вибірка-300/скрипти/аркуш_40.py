#!/usr/bin/env python3
"""Аркуш на очі: 40 речей огляду власника (`приклади.yaml`) — фото, ручна розмітка, запис 03.12 й нове читання поруч.
Крок 4 наряду #5657. Без мережі й моделей; фото — `ohliad-zapysu/foto/<ід>.jpg` (480 px, перший кадр).

  python3 аудит/проби/запис-речі-вибірка-300/скрипти/аркуш_40.py <журнал.jsonl> <вихід.html> [<окремий журнал.jsonl>]

Рядок поля — `ручна · 03.12 · нове`; нижче — усе, що в новому читанні додалось чи змінилось проти запису 03.12 (до 40 полів)."""
import gzip
import html
import json
import os
import sys

ТУТ = os.path.dirname(os.path.abspath(__file__))
КОРІНЬ = os.path.abspath(os.path.join(ТУТ, "../../../.."))
sys.path[:0] = [ТУТ, os.path.join(КОРІНЬ, "джерела")]
os.chdir(КОРІНЬ)
import збіг_коду  # noqa: E402
import мірило_кроку_4 as М  # noqa: E402
from ядро import запис as З  # noqa: E402

КЛЮЧОВІ = ["kind", "warmth", "dressiness", "dressiness_basis", "water_protection", "water_resistance", "purpose",
           "shop_occasion", "exposure", "tread", "sole_stiffness"]


def коротко(в, н=170):
    т = збіг_коду.кан(в) if в is not None else "—"
    return т if len(т) <= н else т[:н] + "…"


def головна():
    журнал, вихід = sys.argv[1:3]
    нові, сирі, _ = М.нові_записи(журнал)
    if len(sys.argv) > 3:  # журнал речей поза вибіркою (без показу)
        н2, с2, _ = М.нові_записи(sys.argv[3])
        нові.update(н2)
        сирі.update(с2)
    старі = М.старі_записи()
    рука = збіг_коду.ручний()
    v1 = {}
    for л in gzip.open(os.path.join(КОРІНЬ, "каталог_записи_v1.jsonl.gz"), "rt", encoding="utf-8"):
        р = json.loads(л)
        if "ід" in р:
            v1[р["ід"]] = р
    за_v1 = {к.split("@")[0]: к for к in нові}
    частини = ["<!doctype html><meta charset=utf-8><title>40 речей огляду: ручна розмітка, запис 03.12, нове читання</title>",
               "<style>body{font:13px/1.35 sans-serif;max-width:1100px;margin:0 auto}.р{display:flex;gap:12px;border-top:3px solid #333;"
               "padding:8px 0;page-break-inside:avoid}.р img{width:230px;height:auto;align-self:flex-start}.т{flex:1;min-width:0}"
               "table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:1px 4px;vertical-align:top;font-size:12px}"
               "th{background:#eee;text-align:left}h3{margin:0 0 4px}.о{color:#444;margin:4px 0}.з{color:#060}.х{color:#900}</style>",
               "<h2>40 речей огляду: ручна розмітка · запис 03.12 · нове читання (Haiku, усі поля, до п'яти кадрів)</h2>"]
    пропущено = []
    for н, (ід, з) in enumerate(рука.items(), 1):
        к = за_v1.get(ід)
        if not к:
            пропущено.append(ід)
            continue
        нов, ст = нові[к], старі.get(к) or {"код": {}, "опис": "—"}
        р = v1[ід]
        частини.append("<div class=р><img src='../../../../ohliad-zapysu/foto/%s.jpg'><div class=т><h3>%d. %s · %s · %d фото</h3>"
                       "<div>%s</div>" % (ід, н, ід, html.escape(str(нов["місце"])), сирі[к].get("фото", 0), html.escape(р["назва"][:120])))
        частини.append("<table><tr><th>поле<th>ручна<th>03.12<th>нове</tr>")
        for поле in КЛЮЧОВІ:
            if поле not in З.ПОЛЯ or (поле not in нов["код"] and поле not in ст["код"] and поле not in рука[ід]["запис"]["код"]):
                continue
            частини.append("<tr><td>%s<td>%s<td>%s<td>%s</tr>" % (поле, html.escape(коротко(рука[ід]["запис"]["код"].get(поле))),
                                                                html.escape(коротко(ст["код"].get(поле))), html.escape(коротко(нов["код"].get(поле), 260))))
        частини.append("</table>")
        зміни, додано = [], []
        for поле in sorted(set(нов["код"]) | set(ст["код"])):
            if поле in КЛЮЧОВІ or поле in З.ВИВЕДЕНІ:
                continue
            a, b = ст["код"].get(поле), нов["код"].get(поле)
            sa, sb = М.стан(a), М.стан(b)
            if sb in ("відомо", "не певний") and sa not in ("відомо", "не певний"):
                додано.append("<b>%s</b>: %s" % (поле, html.escape(коротко(b, 90))))
            elif sa in ("відомо", "не певний") and sb in ("відомо", "не певний") and збіг_коду.кан(a) != збіг_коду.кан(b):
                зміни.append("<b>%s</b>: %s → %s" % (поле, html.escape(коротко(a, 70)), html.escape(коротко(b, 70))))
            elif sa in ("відомо", "не певний") and sb not in ("відомо", "не певний"):
                зміни.append("<b class=х>%s</b>: %s → <i>%s</i>" % (поле, html.escape(коротко(a, 70)), sb))
        частини.append("<div class=о><b>Змінилось (%d):</b> %s</div>" % (len(зміни), " · ".join(зміни) or "—"))
        частини.append("<div class=о><b>Додалось (%d):</b> %s</div>" % (len(додано), " · ".join(додано) or "—"))
        частини.append("<div class=о><b>Опис 03.12:</b> %s</div><div class=о><b>Опис нове:</b> %s</div></div></div>" % (
            html.escape(str(ст.get("опис"))[:420]), html.escape(str(нов.get("опис"))[:620])))
    частини.append("<p>Не читались: %s (позначка `без_показу` — п.12 паспорта).</p>" % ", ".join(пропущено))
    open(вихід, "w", encoding="utf-8").write("\n".join(частини))
    print("аркуш", вихід, "речей", len(рука) - len(пропущено), "пропущено", пропущено)


if __name__ == "__main__":
    головна()
