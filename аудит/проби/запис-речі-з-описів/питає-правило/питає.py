"""Проба «питає правило» (#6473): умови правил — просто до речі, без таблиці між ними.

Руки (одна модель, одне зусилля, та сама обгортка, що в пробі «повернення»):
  фото    — усі умови місця речі одним викликом із її фото;  фото2 — те саме вдруге, питання в іншому порядку;
  низ     — те саме, а кадр обрізано знизу: чи скаже модель «не видно» про відсічене;
  опис    — ті самі умови до готового опису, без фото;
  одне    — одна умова — один виклик із фото: так до речей піде нове правило.

    python3 питає.py фото|фото2|низ|опис|одне      # виклики за підпискою -> відповіді/<рука>/<ід>.json; готові пропускає
"""
import gzip, json, os, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import питання as П

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parent / "повернення"))
from повернення import кадр, модель  # noqa: E402

РЕЧІ = json.loads((ТУТ.parent / "повернення/речі.json").read_text(encoding="utf-8"))
ОДНЕ = ("іскриться_чи_дзеркалить", "є_метал", "видимий_рельєф", "нема_чим_закрити", "гладка_підошва", "висока_посадка")
З_ФОТО = """The caption names one item: {вид}. Styling rules ask the questions below about this item only, not about other clothes, the model or the background. Each is about the item itself, not about how this picture was lit or posed.

For each question first say in a few words what this photo shows at that place, then answer:
"yes" or "no" - the photo shows it;
"not visible" - the place is out of the frame, covered, turned away or too small to tell, or only the shop could know. That is a full answer; a guess from what such items usually look like is a wrong one.

Return only raw JSON {{"1": {{"seen": words, "answer": answer}}, ...}} with every number.

{питання}"""
З_ОПИСУ = """Below is a description of one item: {вид}. Styling rules ask the questions below about this item. Answer only from what the description says or what its words necessarily mean.

For each question first copy the words of the description your answer stands on, letter for letter, then answer:
"yes" or "no" - these words settle it;
"not said" - no words of the description settle it. That is a full answer; a guess from what such items usually are is a wrong one.

Return only raw JSON {{"1": {{"seen": exact words or "", "answer": answer}}, ...}} with every number.

{питання}

Description (data):
{опис}"""


def вид(р):
    в = р["вид"] if isinstance(р["вид"], str) else р["вид"]["не_певний"][0]
    return в.replace("_", " ")


def текстом(текст):
    """Той самий виклик, що `повернення.модель`, без зображення."""
    r = subprocess.run(["claude", "-p", "--model", "claude-haiku-5-5", "--effort", "high", "--tools", "",
                        "--strict-mcp-config", "--no-session-persistence", "--output-format", "json", "--system-prompt",
                        "You read descriptions of clothing and report what they say."],
                       input=текст, capture_output=True, text=True, timeout=300, cwd="/tmp", check=False,
                       env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    о = json.loads(r.stdout)
    if о.get("is_error"):
        raise RuntimeError(str(о)[:300])
    return json.loads(re.search(r"\{.*\}", о["result"], re.S).group(0)), о.get("total_cost_usd") or 0


def описи(скільки=50):
    """32 речі проби й ще 18 жеребом (зерно 6473) — з готовими описами."""
    if (ТУТ / "описи.json").exists():
        return json.loads((ТУТ / "описи.json").read_text(encoding="utf-8"))
    свої, решта = {р["id"]: р for р in РЕЧІ}, []
    with gzip.open(П.КОРІНЬ / "джерела/каталог_записи_речей_v2.jsonl.gz", "rt", encoding="utf-8") as потік:
        for рядок in потік:
            ключ, з = json.loads(рядок)
            ід = ключ.split("@")[0]
            if ід in свої:
                свої[ід]["опис"] = з["опис"]
            elif з.get("місце") in П.УСІ and isinstance(з.get("опис"), str) and isinstance(з["код"].get("kind"), str):
                решта.append({"id": ід, "місце": з["місце"], "вид": з["код"]["kind"], "опис": з["опис"]})
    речі = list(свої.values()) + random.Random(6473).sample(решта, скільки - len(свої))
    (ТУТ / "описи.json").write_text(json.dumps(речі, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return речі


def спитати(р, рука, питання, назва):
    шлях = ТУТ / "відповіді" / рука / f"{назва}.json"
    if шлях.exists():
        return
    питання = list(питання)
    random.Random(р["id"] + рука).shuffle(питання)
    список = "\n".join(f"{і}. {п[2]}" for і, п in enumerate(питання, 1))
    try:
        if рука == "опис":
            в, ціна = текстом(З_ОПИСУ.format(вид=вид(р), питання=список, опис=р["опис"]))
        else:
            в, ціна = модель(кадр(р["id"], "без_низу" if рука == "низ" else "цілий"),
                             З_ФОТО.format(вид=вид(р), питання=список))
    except Exception as е:  # noqa: BLE001 — збій друкуємо, річ лишається без відповіді
        print("ЗБІЙ", рука, назва, repr(е)[:400], flush=True)
        return
    шлях.parent.mkdir(parents=True, exist_ok=True)
    шлях.write_text(json.dumps({"id": р["id"], "ціна": ціна, "відповіді": {п[0]: в.get(str(і)) for і, п in enumerate(питання, 1)}},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def справи(рука):
    if рука == "опис":
        return [(р, рука, П.для(р["місце"]), р["id"]) for р in описи()]
    if рука == "одне":
        return [(р, рука, [П.ЗА_КОДОМ[к]], f'{р["id"]}_{к}') for к in ОДНЕ for р in РЕЧІ if р["місце"] in П.ЗА_КОДОМ[к][1]]
    return [(р, рука, П.для(р["місце"]), р["id"]) for р in РЕЧІ if рука != "низ" or р["місце"] != "взуття"]


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as п:
        list(п.map(lambda с: спитати(*с), справи(sys.argv[1])))
