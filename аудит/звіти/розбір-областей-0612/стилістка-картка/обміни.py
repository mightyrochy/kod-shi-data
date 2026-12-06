"""Спільне: читання обмінів сцени (VIDPOVIDI/обмін/*.json + назви seed-файлів), класифікація викликів."""
import glob
import json
import os
import re

КОРІНЬ = "/home/user/kod-shi-data/аудит/проби"
ПРОГІН = os.path.join(КОРІНЬ, "Прогін-пачки-0612")
SONNET = os.path.join(КОРІНЬ, "Перегляд-Sonnet-0512")


def сцени(тека=ПРОГІН):
    return sorted(d for d in os.listdir(тека) if os.path.isdir(os.path.join(тека, d)) and d.startswith("ж"))


def _текст_запиту(q):
    ч = []
    фото = 0
    for m in q.get("messages", []):
        c = m.get("content")
        if isinstance(c, str):
            ч.append(c)
        else:
            for x in c:
                if x.get("type") == "text":
                    ч.append(x["text"])
                else:
                    фото += 1
    return ч, фото


def _текст_відповіді(body):
    try:
        b = json.loads(body)
    except Exception:
        return body, {}, None
    if isinstance(b, dict) and "content" in b:
        t = "".join(x.get("text", "") for x in b["content"] if isinstance(x, dict))
        return t, b.get("usage") or {}, b.get("stop_reason")
    if isinstance(b, dict) and "choices" in b:
        return b["choices"][0]["message"].get("content", ""), b.get("usage") or {}, b["choices"][0].get("finish_reason")
    return body, {}, None


def вид(мітка, тіло, фото, формат):
    if формат is None and мітка.startswith("ПАКЕТ_V1_ОБРАЗИ"):
        формат = "outfit_assembly"
    if формат is None and мітка.startswith("ВЕРДИКТ_V1_ОБРАЗИ"):
        формат = "outfit_repair"
    if формат is None and мітка.startswith("ВЕРДИКТ_V1_ВИБІР"):
        формат = "outfit_choice"
    if формат == "outfit_assembly":
        return "складання"
    if формат == "outfit_repair":
        return "ремонт"
    if формат == "outfit_choice":
        return "вибір"
    if формат == "situation_v1":
        return "розмова"
    if "вибір_палітри" in мітка:
        return "палітра"
    if "проза" in мітка:
        return "р34_проза"
    if "перелік" in мітка:
        return "р34_перелік"
    if "коментар" in мітка:
        return "після_карток"
    if isinstance(тіло, dict) and тіло.get("task", {}).get("role") == "Ти стилістка Люстерка.":
        return "текст_картки"
    if "мовний_шар" in мітка:
        return "переклад"
    return "інше:" + мітка


def обміни(тека_сцени):
    v = os.path.join(тека_сцени, "VIDPOVIDI")
    мітки = {}
    for f in glob.glob(os.path.join(v, "seed*_*.txt")):
        м = re.match(r"seed\d+_(\d+)_(.*)\.txt$", os.path.basename(f))
        if м:
            мітки[int(м.group(1))] = м.group(2)
    вих = []
    for f in sorted(glob.glob(os.path.join(v, "обмін", "*.json"))):
        н = int(os.path.basename(f)[:-5])
        d = json.load(open(f, encoding="utf-8"))
        q = d["запит"]
        тексти, фото = _текст_запиту(q)
        головний = тексти[-1] if тексти else ""
        try:
            тіло = json.loads(головний)
        except Exception:
            тіло = None
        формат = (q.get("response_format") or {}).get("json_schema", {}).get("name")
        в = d.get("відповідь") or {}
        текст, usage, стоп = _текст_відповіді(в.get("body", ""))
        мітка = мітки.get(н, "?")
        вих.append(dict(н=н, мітка=мітка, вид=вид(мітка, тіло, фото, формат), формат=формат, тіло=тіло,
                        симв=len(головний), симв_усіх=sum(len(t) for t in тексти), фото=фото,
                        вхід_т=usage.get("input_tokens") or usage.get("prompt_tokens"),
                        вихід_т=usage.get("output_tokens") or usage.get("completion_tokens"),
                        стоп=стоп, с=в.get("секунд"), відповідь=текст, статус=в.get("status"),
                        temperature=q.get("temperature"), max_tokens=q.get("max_tokens")))
    return вих


def звіт_ядра(тека_сцени):
    f = os.path.join(тека_сцени, "знімки", "вихід_збору_seed3.json")
    if not os.path.exists(f):
        return None
    return json.load(open(f, encoding="utf-8"))


def json_відповіді(текст):
    """Перший JSON-об'єкт відповіді (з огорожею чи без)."""
    т = текст.strip()
    т = re.sub(r"^```(?:json)?\s*", "", т)
    т = re.sub(r"\s*```\s*$", "", т)
    try:
        return json.loads(т)
    except Exception:
        i = т.find("{")
        if i < 0:
            return None
        try:
            return json.JSONDecoder().raw_decode(т[i:])[0]
        except Exception:
            return None
