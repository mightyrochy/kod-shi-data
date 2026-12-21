"""Чи каже опис те саме, що відповіді з фото: модель без фото шукає суперечності опису з відповідями -> згода.json."""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parent / "усі-кадри"))
import усі_кадри as У  # noqa: E402

ЗАПИТ = """A description of one garment and a list of coded answers about the same garment follow. List only the answers that the description contradicts: both cannot be true of one garment. Silence, a wider or narrower word and another wording are not contradictions. Quote the description word for word. Return only raw JSON {{"contradictions": [{{"question": name, "answer": code, "quote": words}}]}}.

DESCRIPTION
{опис}

ANSWERS
{відповіді}"""


def один(пара):
    ід, рука, опис = пара
    ф = json.loads((ТУТ.parent / "усі-кадри" / "відповіді" / f"{ід}.json").read_text(encoding="utf-8"))["фото"]
    в = {п: х.get("answer") for п, х in ф.items() if isinstance(х, dict) and "hidden" not in json.dumps(х.get("answer"))}
    for _ in range(3):
        try:
            о = У.модель([], ЗАПИТ.format(опис=опис, відповіді=json.dumps(в, ensure_ascii=False, indent=1)))[0]
            return [ід, рука, [с for с in о["contradictions"] if с["quote"].strip(" .…\"“”") in опис]]
        except (json.JSONDecodeError, RuntimeError, KeyError) as е:
            print("ЗБІЙ", ід, рука, repr(е)[:100])
    return [ід, рука, None]


if __name__ == "__main__":
    описи = json.loads((ТУТ / "описи.json").read_text(encoding="utf-8"))
    пари = [(ід, рука, о if isinstance(о, str) else о["description"]) for ід, х in описи.items()
            for рука, о in х.items() if рука in ("архів", "сам", "після")]
    with ThreadPoolExecutor(12) as п:
        вихід = list(п.map(один, пари))
    (ТУТ / "згода.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for рука in ("архів", "сам", "після"):
        є = [с for с in вихід if с[1] == рука and с[2] is not None]
        print(рука, "суперечностей", sum(len(с[2]) for с in є), "речей", sum(bool(с[2]) for с in є), "із", len(є))
        for с in є:
            for х in с[2]:
                print("  ", с[0], х["question"], str(х["answer"])[:50], "|", х["quote"][:110])
