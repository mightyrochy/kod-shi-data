"""Читач речі для проби #6473 «свідки»: той, хто відповідає на питання таблиці, бачить фото.

Одне читання — три кроки тієї самої моделі з тими самими кадрами: огляд (яку частину речі фото дають роздивитись, а
яку ні), опис коротким запитом (`надійно/опис.py`; таблиці модель ще не бачила), відповіді на кодбук місця з кадрами,
оглядом і своїм описом перед очима. Два читання тієї самої речі одне одного не бачать: їхню згоду й незгоду лічить
`звести.py`.

    python3 читач.py огляд <тека кадрів> <тека читання> <модель> [ід,ід]
    python3 читач.py опис  <тека кадрів> <тека читання> <модель> [ід,ід]
    python3 читач.py код   <тека кадрів> <тека читання> <модель> [ід,ід]
    python3 читач.py свідок <тека кадрів> <тека читання> <модель> [ід,ід]   # лише кадри й кодбук
    python3 читач.py запит - <тека запитів> -                                # запит свідка файлом, для іншого рушія

Вибірка — `надійно/речі.json` або файл зі змінної оточення `VYBIRKA`. Тека читання: `<ід>_огляд.json`, `<ід>_опис.json`, `<ід>_код.json`; готові пропускає. Опис і код беруть огляд, коли
він є в теці. Виклик — `claude -p` за підпискою.
"""
import base64, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
НАДІЙНО = ТУТ.parent / "надійно"
sys.path.insert(0, str(НАДІЙНО))
import опис as опис_доказу  # noqa: E402
from таблиця import кодбук  # noqa: E402

ЧАСТИНИ = {
    "взуття": "toe, vamp, sides, heel, back of the heel, sole edge, sole underside, inside, closures",
    "низ": "front, back, inside, waistband, closures, legs or skirt body, hem, pockets",
    "сумка": "front, back, sides, base, inside, closures, handles and straps",
    "одяг": "front, back, inside, neckline and collar, shoulders, sleeves and cuffs, closures, waist, hem, pockets",
    "інше": "each side, edges or brim, inside, fastenings",
}
ЗАПИТ_ОГЛЯДУ = ("Item: {вид}. Which parts of this item do these photos let a viewer examine, and which not? Go through "
                "the item part by part ({частини}). For each part answer one of: seen clearly; seen partly (say what "
                "hides it); not seen. One line per part, nothing else.")
СИСТЕМА_ОГЛЯДУ = "You examine shop photos of clothing items."
ПЕРЕД_ОПИСОМ = "\n\nWhat these photos let a viewer examine of the item, noted beforehand:\n"

ЗАПИТ_КОДУ = """You are a garment expert coding one item for a styling app. You see the shop's photos of the item, numbered in the order given, and a description of the item written from the same photos. Below is the codebook: every question about this kind of item, with its definition and its values.

Answer every question from what the photos show. The description is a colleague's account, not evidence: where it and the photos differ, the photos decide. Choose the value whose definition fits.

Three answers are not values:
- {"unknown": "hidden"} - the part this question is about cannot be seen well enough in any photo (covered, out of frame, too small or blurred; the note of what the photos let a viewer examine says so), or only the shop can know the answer;
- {"uncertain": [a, b]} - what the photos show lies between two values;
- "n/a" - the question has no meaning for this kind of item.

Return raw JSON {"code": {field: answer}, "seen": {field: [numbers of the photos the answer rests on]}}, with every field of the codebook in its order; no "seen" entry for hidden and n/a.

CODEBOOK

"""


def кадри_речі(річ, кадри):
    return [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
             "data": base64.b64encode((Path(кадри) / н).read_bytes()).decode()}} for н in річ["кадри"]]


def claude(модель, система, вміст, де, час=1500):
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": вміст}}) + "\n"
    r = subprocess.run(["claude", "-p", "--model", модель, "--effort", os.environ.get("EFFORT", "high"), "--tools", "", "--strict-mcp-config",
                        "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json",
                        "--verbose", "--system-prompt", система],
                       input=вхід, capture_output=True, text=True, timeout=час, cwd=str(де),
                       env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for рядок in r.stdout.splitlines():
        try:
            о = json.loads(рядок)
        except ValueError:
            continue
        if о.get("type") == "result" and not о.get("is_error"):
            return о
    print("ЗБІЙ", r.stdout[-300:], r.stderr[-200:])
    return None
ЗАПИТ_СВІДКА = """You are a garment expert coding one item for a styling app. You see the shop's photos of the item, numbered in the order given. Below is the codebook: every question about this kind of item, with its definition and its values.

Answer every question from what the photos show. Choose the value whose definition fits.

Three answers are not values:
- {"unknown": "hidden"} - the part this question is about cannot be seen well enough in any photo (covered, out of frame, too small or blurred), or only the shop can know the answer;
- {"uncertain": [a, b]} - what the photos show lies between two values;
- "n/a" - the question has no meaning for this kind of item.

Return raw JSON {"code": {field: answer}, "seen": {field: [numbers of the photos the answer rests on]}}, with every field of the codebook in its order; no "seen" entry for hidden and n/a.

CODEBOOK

"""


def json_відповіді(текст):
    м = re.search(r"\{.*\}", текст, re.S)
    try:
        return json.loads(м.group(0))
    except (ValueError, AttributeError):
        return {"_сире": текст}


def частини(місце):
    return ЧАСТИНИ.get(місце) or ЧАСТИНИ["одяг" if місце in ("верх", "сукня", "верхній_шар", "комплект") else "інше"]


def оглянути(з):
    річ, кадри, тека, модель = з
    ід = річ["id"].split("@")[0]
    вихід = тека / f"{ід}_огляд.json"
    if вихід.exists():
        return вихід
    вміст = кадри_речі(річ, кадри) + [{"type": "text", "text": ЗАПИТ_ОГЛЯДУ.format(
        вид=опис_доказу.підпис(річ), частини=частини(річ["місце"]))}]
    о = claude(модель, СИСТЕМА_ОГЛЯДУ, вміст, тека)
    if о:
        вихід.write_text(json.dumps({"id": річ["id"], "модель": модель, "огляд": о["result"],
                                     "cost": о.get("total_cost_usd"), "modelUsage": о.get("modelUsage")},
                                    ensure_ascii=False, indent=1), encoding="utf-8")
        return вихід


def огляд_речі(тека, ід):
    ф = тека / f"{ід}_огляд.json"
    return json.loads(ф.read_text(encoding="utf-8"))["огляд"] if ф.exists() else None


def описати(з):
    річ, кадри, тека, модель = з
    ід = річ["id"].split("@")[0]
    вихід = тека / f"{ід}_опис.json"
    if вихід.exists():
        return вихід
    огляд = огляд_речі(тека, ід)
    вміст = кадри_речі(річ, кадри) + [{"type": "text", "text": опис_доказу.ЗАПИТ + "\n\nCaption: "
                                       + опис_доказу.підпис(річ) + (ПЕРЕД_ОПИСОМ + огляд if огляд else "")}]
    о = claude(модель, опис_доказу.СИСТЕМА, вміст, тека)
    if о:
        вихід.write_text(json.dumps({"id": річ["id"], "модель": модель, "опис": о["result"],
                                     "cost": о.get("total_cost_usd"), "modelUsage": о.get("modelUsage")},
                                    ensure_ascii=False, indent=1), encoding="utf-8")
        return вихід


def кодувати(з):
    річ, кадри, тека, модель = з
    ід = річ["id"].split("@")[0]
    вихід = тека / f"{ід}_код.json"
    if вихід.exists():
        return вихід
    опис = json.loads((тека / f"{ід}_опис.json").read_text(encoding="utf-8"))["опис"]
    огляд = огляд_речі(тека, ід)
    вміст = кадри_речі(річ, кадри) + [{"type": "text", "text": "Item: " + опис_доказу.підпис(річ)
                                       + (ПЕРЕД_ОПИСОМ + огляд if огляд else "")
                                       + "\n\nDescription:\n" + опис}]
    о = claude(модель, ЗАПИТ_КОДУ + кодбук(річ["місце"]), вміст, тека)
    if о:
        в = json_відповіді(о["result"])
        вихід.write_text(json.dumps({"id": річ["id"], "модель": модель, "код": в.get("code", в),
                                     "кадри": в.get("seen", {}), "cost": о.get("total_cost_usd"),
                                     "modelUsage": о.get("modelUsage")}, ensure_ascii=False, indent=1),
                         encoding="utf-8")
        return вихід


def свідчити(з):
    """Другий свідок: лише кадри й кодбук — ні опису, ні огляду першого читача він не бачить."""
    річ, кадри, тека, модель = з
    ід = річ["id"].split("@")[0]
    вихід = тека / f"{ід}_код.json"
    if вихід.exists():
        return вихід
    вміст = кадри_речі(річ, кадри) + [{"type": "text", "text": "Item: " + опис_доказу.підпис(річ)}]
    о = claude(модель, ЗАПИТ_СВІДКА + кодбук(річ["місце"]), вміст, тека)
    if о:
        в = json_відповіді(о["result"])
        вихід.write_text(json.dumps({"id": річ["id"], "модель": модель, "код": в.get("code", в),
                                     "кадри": в.get("seen", {}), "cost": о.get("total_cost_usd"),
                                     "modelUsage": о.get("modelUsage")}, ensure_ascii=False, indent=1),
                         encoding="utf-8")
        return вихід


def запит_свідка(з):
    """Запит другого свідка файлом — для рушія, якого звідси не викликати: фото він бере за адресами крамниці."""
    річ, _, тека, _ = з
    вихід = тека / f"{річ['id'].split('@')[0]}.md"
    вихід.write_text(ЗАПИТ_СВІДКА + кодбук(річ["місце"]) + "\n\nPHOTOS (in this order)\n\n" + "\n".join(річ["адреси"])
                     + "\n\nItem: " + опис_доказу.підпис(річ) + "\n", encoding="utf-8")
    return вихід


if __name__ == "__main__":
    крок, кадри, тека, модель = sys.argv[1:5]
    тека = Path(тека).resolve()
    тека.mkdir(parents=True, exist_ok=True)
    речі = json.loads(Path(os.environ.get("VYBIRKA") or НАДІЙНО / "речі.json").read_text(encoding="utf-8"))
    if len(sys.argv) > 5:
        речі = [р for р in речі if р["id"].split("@")[0] in sys.argv[5].split(",")]
    with ThreadPoolExecutor(4) as п:
        for ш in п.map({"огляд": оглянути, "опис": описати, "код": кодувати, "свідок": свідчити, "запит": запит_свідка}[крок], [(р, кадри, тека, модель) for р in речі]):
            print(ш)
