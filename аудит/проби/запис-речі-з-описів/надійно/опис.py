"""Опис речі від фото для доказу #6473: одне читання, короткий запит, тексту крамниці модель не бачить.

Кадри (до шести, JPEG, довший бік до 1568 px) ідуть у повідомленні напряму; інструментів і запиту обгортки нема.
Підпис — лише вид речі з її запису (`kind`; у `речі.json` — «вид»): назва крамниці несе твердження («на широких
бретелях», «з ангори»), і модель переказує їх як побачене.

    python3 опис.py <тека кадрів> <тека відповідей> <модель> <зусилля> [ід,ід]

Відповіді — `<тека відповідей>/<ід>_<модель>.json`; готові пропускає. Виклик — `claude -p` за підпискою.
"""
import base64, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
ЗАПИТ = ("Look carefully at these photos and describe in full detail, in English, the item named in the caption, so "
         "that a stylist who will never see the photos can picture it exactly. Describe only the item itself: nothing "
         "about the background, the model or mannequin, the photos, the caption, other items or what to wear it "
         "with; where a part of the item is hidden, just say that this part is not visible. Write plain prose. End "
         "with two lines of values only: \"Warmth:\" light, medium or warm; \"Dressiness:\" the range it suits, "
         "from lowest to highest, on the scale home, everyday, neat, smart, formal, very smart, ceremonial.")
СИСТЕМА = "You describe clothing items from shop photos."


def підпис(річ):
    return річ["вид"].replace("_", " ")


def виклик(з):
    річ, кадри, відповіді, модель, зусилля = з
    ід = річ["id"].split("@")[0]
    вихід = Path(відповіді) / f"{ід}_{модель}.json"
    if вихід.exists():
        return вихід
    вміст = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
              "data": base64.b64encode((Path(кадри) / н).read_bytes()).decode()}} for н in річ["кадри"]]
    вміст.append({"type": "text", "text": ЗАПИТ + "\n\nCaption: " + підпис(річ)})
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": вміст}}) + "\n"
    r = subprocess.run(["claude", "-p", "--model", модель, "--effort", зусилля, "--tools", "", "--strict-mcp-config",
                        "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json",
                        "--verbose", "--system-prompt", СИСТЕМА],
                       input=вхід, capture_output=True, text=True, timeout=900, cwd=відповіді,
                       env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
                                # Кадри речі більше ніхто не читає: запис у кеш лише подвоює ціну входу.
                                DISABLE_PROMPT_CACHING="1"))
    підсумок = None
    for рядок in r.stdout.splitlines():
        try:
            о = json.loads(рядок)
        except ValueError:
            continue
        if о.get("type") == "result":
            підсумок = о
    if not підсумок or підсумок.get("is_error"):
        print("ЗБІЙ", річ["id"], r.stdout[-400:], r.stderr[-300:])
        return None
    вихід.write_text(json.dumps({"id": річ["id"], "модель": модель, "зусилля": зусилля, "підпис": підпис(річ),
                                 "опис": підсумок.get("result"), "modelUsage": підсумок.get("modelUsage"),
                                 "cost": підсумок.get("total_cost_usd")}, ensure_ascii=False, indent=1), encoding="utf-8")
    return вихід


if __name__ == "__main__":
    кадри, відповіді, модель, зусилля = sys.argv[1:5]
    речі = json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
    if len(sys.argv) > 5:
        речі = [р for р in речі if р["id"].split("@")[0] in sys.argv[5].split(",")]
    with ThreadPoolExecutor(4) as п:
        for ш in п.map(виклик, [(р, кадри, відповіді, модель, зусилля) for р in речі]):
            print(ш)
