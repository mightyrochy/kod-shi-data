"""Код речі для доказу #6473: модель без фото читає опис і повний кодбук місця та відповідає на кожне питання,
виводячи відповідь з усього опису, а не шукаючи в ньому слів таблиці.

«Невідомо» має причину: «hidden» — опис каже, що цієї частини не видно (або відповідь дає лише крамниця), «not said»
— частину видно, а опис питання не закриває. «n/a» — питання для такої речі нічого не значить.

    python3 код.py <тека описів> <модель опису> <тека кодів> <мітка> [модель кодування] [ід,ід]

Відповіді — `<тека кодів>/<ід>_<модель опису>_<мітка>.json`; готові пропускає. Виклик — `claude -p` за підпискою.
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ))
from таблиця import кодбук  # noqa: E402

ЗАПИТ = """You are a garment expert coding one item for a styling app. You get its description, written by someone who looked at the shop's photos; you do not see the photos. Below is the codebook: every question about this kind of item, with its definition and its values.

Answer every question as an expert who has read and understood the whole description. Work each answer out from everything it says about the item - its kind, cut, lengths, widths, materials and construction - and from what an expert knows follows from them, not only from sentences that use the codebook's words. Choose the value whose definition fits.

The description is meant to be complete for what the photos show. Where it describes a part and mentions no such feature there, the feature is absent ("none"); a property it does not mention is the ordinary one for such an item. The basis of such an answer is the word "silence".

Three answers are not values:
- {"unknown": "hidden"} - the description says this part is not visible, or only the shop can know it (measurements, composition);
- {"unknown": "not said"} - the part is visible, but neither the description nor expert knowledge settles the question;
- "n/a" - the question has no meaning for this kind of item.

Return raw JSON {"code": {field: answer}, "basis": {field: the words of the description the answer stands on}}, with every field of the codebook in its order; no basis for unknown and n/a.

CODEBOOK

"""


def виклик(з):
    річ, опис, вихід, модель = з
    if вихід.exists():
        return вихід
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": [
        {"type": "text", "text": "Description:\n" + опис}]}}, ensure_ascii=False) + "\n"
    r = subprocess.run(["claude", "-p", "--model", модель, "--effort", "high", "--tools", "", "--strict-mcp-config",
                        "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json",
                        "--verbose", "--system-prompt", ЗАПИТ + кодбук(річ["місце"])],
                       input=вхід, capture_output=True, text=True, timeout=1200, cwd=str(вихід.parent),
                       env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for рядок in r.stdout.splitlines():
        try:
            о = json.loads(рядок)
        except ValueError:
            continue
        if о.get("type") == "result" and not о.get("is_error"):
            м = re.search(r"\{.*\}", о["result"], re.S)
            try:
                відповідь = json.loads(м.group(0))
            except (ValueError, AttributeError):
                відповідь = {"_сире": о["result"]}
            вихід.write_text(json.dumps({"id": річ["id"], "код": відповідь.get("code", відповідь),
                                         "підстава": відповідь.get("basis", {}), "cost": о.get("total_cost_usd"),
                                         "modelUsage": о.get("modelUsage")}, ensure_ascii=False, indent=1),
                             encoding="utf-8")
            return вихід
    print("ЗБІЙ", річ["id"], r.stdout[-300:], r.stderr[-200:])


if __name__ == "__main__":
    описи, модель, коди, мітка = sys.argv[1:5]
    кодувальник = sys.argv[5] if len(sys.argv) > 5 else "haiku"
    речі = json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
    if len(sys.argv) > 6:
        речі = [р for р in речі if р["id"].split("@")[0] in sys.argv[6].split(",")]
    Path(коди).mkdir(parents=True, exist_ok=True)
    завдання = []
    for р in речі:
        ід = р["id"].split("@")[0]
        опис = json.loads((Path(описи) / f"{ід}_{модель}.json").read_text(encoding="utf-8"))["опис"]
        завдання.append((р, опис, Path(коди) / f"{ід}_{модель}_{мітка}.json", кодувальник))
    with ThreadPoolExecutor(4) as п:
        for ш in п.map(виклик, завдання):
            print(ш)
