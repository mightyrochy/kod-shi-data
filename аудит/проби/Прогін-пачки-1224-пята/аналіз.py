#!/usr/bin/env python3
"""Числа ЗВІТ.md із записів прогону: ціна, час, фото, склад образів рук 1–2. Вжиток: аналіз.py [тека прогону]
Ціна: «список» — `total_cost_usd` CLI; «звичайний вхід» — увесь вхід (без кешу, запис і читання кешу) по $2 за млн і
вихід по $10 за млн (спосіб — #5652; список CLI: запис кешу $4, читання $0.2)."""
import json, glob, re, sys, datetime as dt
from pathlib import Path
Т = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
dec = json.JSONDecoder()


def jsonу(s, після):
    s = s.split(після, 1)[1]
    return dec.raw_decode(s[s.index('{'):])[0]


def вид(ім, п):
    if "ПАКЕТ_V1" in ім: return "складання"
    if "ВЕРДИКТ" in ім: return "ремонт і вибір"
    if "проза" in ім or "перелік" in ім: return "руки 3–4"
    if "інший_промпт" in ім:
        return "опис" if п and п.get("photos") else "руки 3–4"
    if "палітри" in ім: return "палітра"
    return "мова"


def виклики(д):
    ряд = [json.loads(р) for р in (д / "ціна.jsonl").read_text(encoding="utf-8").splitlines() if р]
    ряд.sort(key=lambda р: р["початок"])
    файли = sorted((д / "VIDPOVIDI").glob("seed3_*.txt"), key=lambda ф: int(ф.name.split("_")[1]))
    вих = []
    for ф in файли:
        s = ф.read_text(encoding="utf-8")
        п = None
        try: п = jsonу(s, "── ПРОМПТ")
        except Exception: pass
        try: в = jsonу(s, "── ВІДПОВІДЬ")
        except Exception: в = None
        вих.append({"№": int(ф.name.split("_")[1]), "вид": вид(ф.name, п), "п": п, "в": в})
    assert len(вих) == len(ряд), (д.name, len(вих), len(ряд))
    for к, р in zip(вих, ряд):
        u = (р["result"] or {}).get("usage") or {}
        вхід = sum(u.get(x) or 0 for x in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        к.update(t0=dt.datetime.fromisoformat(р["початок"]), t1=dt.datetime.fromisoformat(р["кінець"]), rc=р["rc"],
                 список=(р["result"] or {}).get("total_cost_usd") or 0, звич=(вхід * 2 + (u.get("output_tokens") or 0) * 10) / 1e6,
                 вхід=вхід, вихід=u.get("output_tokens") or 0)
        к["с"] = (к["t1"] - к["t0"]).total_seconds()
    return вих


def вікно_збору(лог, вих):
    """Номери викликів між дотиком «Зібрати» (рядок 1е) і підсумком ПЛАНУВАЛЬНИК · збирання."""
    ряд = лог.split("чат після збирання · хід")[0].splitlines()   # перший збір; розмова й другий збір — окремо
    а = next((i for i, р in enumerate(ряд) if re.match(r"\s*1е[.:]", р)), None)
    б = next((i for i, р in enumerate(ряд) if "ПЛАНУВАЛЬНИК · збирання" in р), None)
    без_плану = б is None
    if без_плану: б = next((i for i, р in enumerate(ряд) if "усі картки:" in р), None)
    if а is None or б is None: return set(), None
    ном = {int(м.group(1)) for р in ряд[а:б] for м in [re.search(r"↔ модель #(\d+) ", р)] if м}
    м = None if без_плану else re.search(r"викликів (\d+)", ряд[б])
    return ном, int(м.group(1)) if м and not без_плану else None


def фото_карток(д):
    """Рука → (речей із власним фото, з них без жодного завантаженого кадру) за `фото_карток.txt` і логом."""
    ф = д / "знімки/фото_карток.txt"
    бло = {}
    if ф.exists():
        for б in re.split(r"═══ картка ", ф.read_text(encoding="utf-8"))[1:]:
            рука = int(re.search(r"рука (\d)", б).group(1))
            бло[рука] = (len(set(re.findall(r"✔ \S+\s+(\S+)", б))), len(set(re.findall(r"✗ (?:\S+\s+)?(https?\S+)", б))))
    return бло


def сцена(д):
    лог = (д / "лог.txt").read_text(encoding="utf-8")
    вих = виклики(д)
    ном, план = вікно_збору(лог, вих)
    о = {"назва": д.name.replace("__ПІСЛЯ", ""), "rc": json.loads((д / "результат.json").read_text())["rc"],
         "усього викликів": len(вих)}
    м = re.search(r"усі картки: ([\d.]+) с", лог); о["усі картки"] = float(м.group(1)) if м else None
    о["read_catalog_file"] = (re.search(r"read_catalog_file=(\w+)", лог) or [None, "рядка нема"])[1]
    о["повторів"] = (re.search(r"ПЛАНУВАЛЬНИК · збирання.*?повторів (\d+)", лог) or [None, None])[1]
    збір = [к for к in вих if к["№"] in ном]
    до = [к for к in вих if ном and к["№"] < min(ном)]
    після = [к for к in вих if ном and к["№"] > max(ном)]
    for назв, гр in (("до", до), ("збір", збір), ("після", після), ("уся", вих)):
        о[назв] = {"викл": len(гр), "список": round(sum(к["список"] for к in гр), 2), "звич": round(sum(к["звич"] for к in гр), 2),
                  "вхід": sum(к["вхід"] for к in гр), "вихід": sum(к["вихід"] for к in гр)}
    о["планувальник"] = план
    if not ном: return о
    поч = min(к["t0"] for к in збір)
    види = {}
    for к in збір:
        в = види.setdefault(к["вид"], {"викл": 0, "с": 0, "поч": к["t0"], "кін": к["t1"], "список": 0, "звич": 0})
        в["викл"] += 1; в["с"] += к["с"]; в["поч"] = min(в["поч"], к["t0"]); в["кін"] = max(в["кін"], к["t1"])
        в["список"] += к["список"]; в["звич"] += к["звич"]
    о["види"] = {н: {"викл": в["викл"], "сума с": round(в["с"], 1), "від": round((в["поч"] - поч).total_seconds(), 1),
                     "до": round((в["кін"] - поч).total_seconds(), 1), "звич": round(в["звич"], 2),
                     "список": round(в["список"], 2)} for н, в in види.items()}
    вих_зб = json.loads((д / "знімки/вихід_збору_seed3.json").read_text(encoding="utf-8"))
    заяви = вих_зб["вироки_ядра"]
    скл = [к for к in збір if к["вид"] == "складання"]
    день = скл[0]["п"]["day"]
    о["день"] = {"нагода": день["occasion"]["value"] if isinstance(день["occasion"], dict) else день["occasion"], "смуга": день["weather_band"]["value"],
                 "діапазон": день.get("weather_band_range"), "опади": день.get("precipitation", {}) if isinstance(день.get("precipitation"), str) else день.get("precipitation", {}).get("value")}
    о["приписів_складання"] = [sum(1 for р in к["п"]["style_rules"] if р.get("rule")) for к in скл]
    фк = фото_карток(д)
    описи = [к for к in збір if к["вид"] == "опис"]
    ремонти = [к for к in збір if к["вид"] == "ремонт і вибір"]
    руки = {}
    for карт in вих_зб["картки"]:
        р = карт["рука"]
        if р not in (1, 2): continue
        наз = карт["вирок"]; база = наз.rsplit(":", 1)[0]
        суд = {з["образ"]: з["склад"] for з in заяви if з.get("заява") == "outfit_judged" and з.get("рука") == р}
        def підходить(к):
            в = (к["п"] or {}).get("verdict", [])
            return any(v["id"] == база and v["items"] == суд.get(база) for v in в)
        рв = next((к for к in ремонти if підходить(к)), None)
        вердикт = next((v for v in рв["п"]["verdict"] if v["id"] == база), None) if рв else None
        стр = {}
        if рв:
            кол = рв["п"]["candidates"]["cols"]
            стр = {рядок[0]: dict(zip(кол, рядок)) for рядок in рв["п"]["candidates"]["rows"]}
        склад = суд.get(наз) or суд.get(база) or []
        назви = {х["назва"] for х in карт["речі"]}
        def спільне(к):
            return len(назви & {f.get("label") for f in к["п"]["facts"].values() if f.get("state") == "item"})
        опис = max(описи, key=спільне, default=None)
        if опис and not спільне(опис): опис = None
        факти = {f.get("label"): f for f in опис["п"]["facts"].values() if f.get("state") == "item"} if опис else {}
        речі = []
        for i, х in enumerate(карт["речі"]):
            н = склад[i] if i < len(склад) else None
            ряд = стр.get(н, {})
            ф = факти.get(х["назва"], {})
            довж = ф.get("length")
            if not довж and ряд.get("shop"):
                m = re.search(r"(?:garment length[^,;]*?|довжина виробу\)?)\s*([\d.]+(?:[–-][\d.]+)?)", ряд["shop"])
                довж = (m.group(1) + " см") if m else None
            речі.append({"назва": х["назва"], "слот": х["слот"], "№": н, "тепло": ряд.get("warmth") or ф.get("warmth"),
                         "довжина": довж, "крій": ф.get("cut"), "ошатність": ряд.get("dressiness"), "крамниця": ряд.get("shop"), "опис_фото": ряд.get("description")})
        items_до = суд.get(база, [])
        порівн = next((з for з in заяви if з.get("заява") == "repair_cause_compared" and з.get("рука") == р), None)
        dep = [з["заява"] for з in заяви if з.get("рука") == р and з.get("заява") in
               ("repair_lost_evidence", "repair_additions_rejected", "replacement_without_reason")]
        без = next((к for к in збір if к is рв), None)
        руки[р] = {"образ": наз, "речі": речі,
                   "замінено": [f"{a}→{b}" for a, b in zip(items_до, склад) if a != b] + (["+" + x for x in склад[len(items_до):]]),
                   "прибрано_додано": [sorted(set(items_до) - set(склад)), sorted(set(склад) - set(items_до))],
                   "знахідки_обраного": [(з["code"], з["rule"]) for з in (вердикт or {}).get("findings", [])],
                   "приписів_вироку": sum(1 for п in рв["п"]["style_rules"] if п.get("rule")) if рв else None,
                   "порівняння": {k: порівн[k] for k in ("прибрано", "лишилось", "зʼявилось")} if порівн else None,
                   "відхилення": dep, "ремонт_с": round(рв["с"], 1) if рв else None,
                   "фото": фк.get(р)}
        м2 = re.search(r"^\s+рука %d (\{.*)$" % р, лог, re.M)
        if м2:
            мм = re.search(r'"речей":(\d+),"фото":(\d+),"без_свого":(\d+)', м2.group(1))
            руки[р]["лог_фото"] = list(map(int, мм.groups()))
    о["руки"] = руки
    о["тексти_заяв"] = [з.get("заява") or з.get("збій", {}).get("що") for з in заяви
                        if з.get("заява") in ("left_out_sentences_dropped",) or з.get("крок") == "текст_картки"]
    о["до_складання_с"] = round((min(к["t0"] for к in скл) - поч).total_seconds(), 1)
    return о


if __name__ == "__main__":
    всі = [сцена(д) for д in sorted(Т.glob("*__ПІСЛЯ"))]
    print(json.dumps(всі, ensure_ascii=False, indent=1, default=str))
