"""Головний відтінок запису, що суперечить кольору, який каже його опис (давній прохід каталогу, #5985).

Менеджер 14.12 (#6058, коментар 7697825006): у 4 974 записах опис зве колір не тим словом, що картка, а #6166 змінив
лише слово. Код читають палітра пулу, вибір основи й суд кольорів, тож хибний код — втрата запису.

Вибір (`вибір.json`, 4 941 запис): записи, чий опис починає колір словом, якому не відповідає слово, яким картка зве
головний відтінок запису. Правило те саме, що в `аудит/звіти/показ-колір-слово-опису-1012/назви_відтінків.py`.

Мала модель за підпискою (Haiku) читала опис і головний відтінок кожного запису (`запит.txt`). Вона відповідала «keep»,
коли відтінок пасує до кольору опису й розбіжна лише назва, або давала код відтінку з реєстру, коли опис ясно каже інший
колір основи. Перше читання — `відповіді.json`. Записи, де воно дало новий код, прочитано вдруге, окремо:
`відповіді-перевірка.json`.

Другий вибір (`вибір-складені.json`, 640 записів): записи зі складеними сірими відтінками (light_bluish_gray,
light_grayish_brown, light_purplish_gray, yellowish_gray, grayish_brown), які #6166 зве складеним словом
(«сіро-коричневий»), тож перше правило їх уже не ловило, а опис починає колір словом іншої родини (наприклад, «сірий»
при light_grayish_brown). Той самий запит, два окремі читання всіх 640: `відповіді-складені.json`,
`відповіді-складені-перевірка.json`.

Третій вибір (`вибір-слово.json`, 648 записів поза двома першими): перше слово кольору опису (англійською) з іншої
родини реєстру, ніж головний відтінок, за таблицею `ядро/дані/слова_кольору.json` (звірка кроку запису, #6205). Слово
з опису — лише відбір; рішення — два окремі читання того самого запиту: `відповіді-слово.json`,
`відповіді-слово-перевірка.json`.

Для багатоколірних речей зміна основи не може забрати барву іншої ділянки. Висновки звірки й цитати в palette-review.json.

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/колір-давнього-проходу/доповнити.py джерела/каталог_записи_речей_v2.jsonl.gz
"""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
ПРОХОДИ = (("вибір.json", "відповіді.json", "відповіді-перевірка.json"),
           ("вибір-складені.json", "відповіді-складені.json", "відповіді-складені-перевірка.json"),
           ("вибір-слово.json", "відповіді-слово.json", "відповіді-слово-перевірка.json"))


def _частка(ч):
    в = ч.get("share")
    return в if isinstance(в, (int, float)) and not isinstance(в, bool) else 0


def reviewed_palette(entry):
    """Rename a shade only when it describes the same area. Otherwise retain the distinct colour."""
    before, after = entry["original"], entry["revision"]
    if entry["keep_distinct"]:
        old, body = next((a["shade"], b["shade"]) for a, b in zip(before, after, strict=True) if a != b)
        # Neither the lost accent nor the newly identified ground has a reliable individual share.
        others = [part for part in before if part["shade"] not in (old, body)]
        return [{"shade": body}, {"shade": old}, *others]
    totals = {}
    for part in after:
        shade = part["shade"]
        if shade not in totals:
            totals[shade] = dict(part)
        elif "share" in part and "share" in totals[shade]:
            totals[shade]["share"] = round(totals[shade]["share"] + part["share"], 4)
        else:
            totals[shade].pop("share", None)
    return list(totals.values())


def apply_review(record, entry):
    code = record["код"]
    if "revision" in entry:
        palette = reviewed_palette(entry)
        if code["colour"] not in (entry["original"], entry["revision"], palette):
            raise ValueError("Palette changed since the review")
        code["colour"] = palette
    sources = {"description": record["опис"], "colour_regions": code.get("colour_regions")}
    placements = []
    for reading in entry.get("review", []):
        for quote in reading["quotes"]:
            for source, text in quote.items():
                if not text or text not in sources[source]:
                    raise ValueError("The palette evidence changed since the review")
    for row in entry.get("placements", []):
        if len(row["proofs"]) < 2:
            raise ValueError("A placement needs independent evidence")
        for proof in row["proofs"].values():
            for source, text in proof.items():
                if not text or text not in sources[source]:
                    raise ValueError("The source text changed since the review")
        placements.append(row["binding"])
    if placements:
        code["colour_placements"] = placements


def main(архів):
    review = json.loads((ТУТ / "palette-review.json").read_text(encoding="utf-8"))
    нові = {}
    for вибір, перше, друге in ПРОХОДИ:
        вибір = json.loads((ТУТ / вибір).read_text(encoding="utf-8"))
        а = json.loads((ТУТ / перше).read_text(encoding="utf-8"))
        б = json.loads((ТУТ / друге).read_text(encoding="utf-8"))
        for н, (ід, було) in enumerate(вибір):
            x, y = а.get(str(н)), б.get(str(н))
            if x and x == y and x != "keep" and x != було:
                нові[ід] = (було, x)
    рядки, лік = [], Counter()
    with gzip.open(архів, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            і, запис = json.loads(рядок)
            колір = (запис.get("код") or {}).get("colour")
            if і in review:
                original = dict(запис["код"])
                apply_review(запис, review[і])
                if original != запис["код"]:
                    лік["записів"] += 1
                    лік["перегляд палітри й розміщення"] += 1
            elif і in нові and isinstance(колір, list) and колір and all(isinstance(ч, dict) for ч in колір):
                було, стало = нові[і]
                головний = max(колір, key=_частка)
                if головний.get("shade") == було:
                    if any(part["shade"] == стало for part in колір):
                        raise ValueError(f"Review the distinct colours of {і} before replacing a shade")
                    головний["shade"] = стало
                    лік[f"{було} → {стало}"] += 1
                    лік["записів"] += 1
            рядки.append(json.dumps([і, запис], ensure_ascii=False, separators=(",", ":")))
    with open(архів, "wb") as сирий, gzip.GzipFile(fileobj=сирий, mode="wb", mtime=0) as ф:
        ф.write(("\n".join(рядки) + "\n").encode("utf-8"))
    print(json.dumps({"записів": лік.pop("записів", 0), "найчастіше": dict(лік.most_common(15))}, ensure_ascii=False,
                     indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
