"""Третейський суддя спору для проби #6473 «свідки»: клітинки, де два читачі не зійшлись, розв'язує третій погляд
на ті самі фото. Суддя бачить кадри, питання з означенням і обидві відповіді без імен; описів і оглядів читачів не
бачить.

    python3 суддя_спору.py <тека кадрів> <читання а> <читання б> <тека вироків> <модель> [ід,ід]

Вироки — `<тека вироків>/<ід>.json`; готові пропускає; річ без спору суддя не бачить.
"""
import json, random, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ))
import звести as З  # noqa: E402
import читач as Ч  # noqa: E402
from таблиця import картка  # noqa: E402

ЗАПИТ = """You are a senior garment expert settling disagreements about one item for a styling app. You see the shop's photos of the item, numbered in the order given. Two examiners looked at the same photos and answered the questions below differently; their answers are listed in no particular order, and either or both may be wrong.

Look at the photos yourself and answer each question by its definition.

Three answers are not values:
- {"unknown": "hidden"} - the part this question is about cannot be seen well enough in any photo (covered, out of frame, too small or blurred), or only the shop can know the answer;
- {"uncertain": [a, b]} - what the photos show lies between two values and they do not let you choose;
- "n/a" - the question has no meaning for this kind of item.

Return raw JSON {"code": {field: answer}, "why": {field: what in the photos decides it, in a few words}}."""


def судити(з):
    річ, кадри, спори, тека, модель = з
    ід = річ["id"].split("@")[0]
    вихід = тека / f"{ід}.json"
    if вихід.exists() or not спори:
        return вихід if вихід.exists() else None
    жереб = random.Random(ід)
    питання = []
    for поле, ва, вб in спори:
        пара = [json.dumps(ва, ensure_ascii=False), json.dumps(вб, ensure_ascii=False)]
        жереб.shuffle(пара)
        питання.append(f"{картка(поле)}\nThe examiners answered: {пара[0]} and {пара[1]}")
    вміст = Ч.кадри_речі(річ, кадри) + [{"type": "text", "text": "Item: " + Ч.опис_доказу.підпис(річ)
                                         + "\n\nQUESTIONS\n\n" + "\n\n".join(питання)}]
    о = Ч.claude(модель, ЗАПИТ, вміст, тека)
    if о:
        в = Ч.json_відповіді(о["result"])
        вихід.write_text(json.dumps({"id": річ["id"], "модель": модель, "код": в.get("code", в),
                                     "чому": в.get("why", {}), "cost": о.get("total_cost_usd"),
                                     "modelUsage": о.get("modelUsage")}, ensure_ascii=False, indent=1),
                         encoding="utf-8")
        return вихід


if __name__ == "__main__":
    кадри, та, тб, тека, модель = sys.argv[1:6]
    тека = Path(тека).resolve()
    тека.mkdir(parents=True, exist_ok=True)
    а, б = З.читання(та), З.читання(тб)
    спори = {}
    for ід, поле, ва, вб, згода, _ in З.клітинки(а, б):
        if згода == "спір":
            спори.setdefault(ід, []).append((поле, ва, вб))
    речі = [р for р, _ in а.values()]
    if len(sys.argv) > 6:
        речі = [р for р in речі if р["id"].split("@")[0] in sys.argv[6].split(",")]
    with ThreadPoolExecutor(4) as п:
        for ш in п.map(судити, [(р, кадри, спори.get(р["id"].split("@")[0]), тека, модель) for р in речі]):
            print(ш)
