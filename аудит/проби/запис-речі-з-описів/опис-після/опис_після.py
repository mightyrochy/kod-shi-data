"""Проба «опис після відповідей» (#6473): відповіді на питання правил уже є, і опис пишуть, маючи їх перед очима.

Так у речі одне джерело правди: стилістка читає те саме, що й код. Речі, кадри й відповіді — з `../усі-кадри/`.
    сам    — опис із фото, відповідей модель не бачить;
    після  — той самий запит, але відповіді вже записано; де фото їм прямо суперечить, модель це називає.

    python3 опис_після.py   # виклики за підпискою -> описи.json
"""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parent / "усі-кадри"))
import усі_кадри as У  # noqa: E402

ОПИС = """The photos show one item from a shop card: {вид}. Write its description for a stylist who will never see the photos and will combine this item with others.
{відомо}
Write about this item only, from top to bottom: colours and where each one sits, cut, how the fabric looks and falls, every trim, closure, pocket and hardware with its place and size. State what is there. Leave out the photo, the background, the model, other garments, and features the item does not have. About 900 characters, plain English.

Return only raw JSON: {{"description": text{ще}}}"""
ВІДОМО = """
Already on file about it, read from the same photos ("hidden" and "unknown": the photos do not show it):
{відповіді}
The description must agree with the file. Do not copy the codes; say what they mean on this item.
"""
ЩЕ = ', "wrong_on_file": [names of the answers on file that the photos plainly contradict; [] if none]'


def один(з):
    р, рука = з
    вид = р["вид"] if isinstance(р["вид"], str) else (р["вид"].get("не_певний") or [р["місце"]])[0]
    в = json.loads((У.ТУТ / "відповіді" / f'{р["id"]}.json').read_text(encoding="utf-8"))["фото"]
    відповіді = "\n".join(f"- {п}: {json.dumps(х.get('answer') if isinstance(х, dict) else х)}" for п, х in в.items())
    текст = ОПИС.format(вид=вид, відомо=ВІДОМО.format(відповіді=відповіді) if рука == "після" else "",
                        ще=ЩЕ if рука == "після" else "")
    try:
        о, ціна = У.модель(У.фото(р), текст)
    except Exception as е:  # noqa: BLE001 — збій друкуємо, опису нема
        print("ЗБІЙ", р["id"], рука, repr(е)[:300], flush=True)
        return None
    return р["id"], рука, {**о, "ціна": ціна}


if __name__ == "__main__":
    т = time.time()
    речі = json.loads((У.ТУТ / "речі.json").read_text(encoding="utf-8"))
    описи = {р["id"]: {"архів": {"description": р["опис"]}} for р in речі}
    with ThreadPoolExecutor(8) as п:
        for х in п.map(один, [(р, рука) for р in речі for рука in ("сам", "після")]):
            if х:
                описи[х[0]][х[1]] = х[2]
    (ТУТ / "описи.json").write_text(json.dumps(описи, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(round(time.time() - т), "с")
