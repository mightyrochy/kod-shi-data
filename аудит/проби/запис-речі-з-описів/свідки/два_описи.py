"""Два незалежні описи тієї самої речі для проби #6473: де вони кажуть різне, знає текстова модель без фото.

Опис однієї моделі ніщо не звіряє, а вичитка проти фото другою моделлю знаходить третину хибних тверджень
(`вичитка.py`). Тут другий свідок пише свій опис сам, не бачачи першого, і розбіжності двох текстів шукає модель, що
читає лише їх. Проба міряє, скільки хибних тверджень, названих сліпим суддею, лежить у таких розбіжностях.

    python3 два_описи.py різниця <тека з описами А> <суфікс А> <тека з описами Б> <суфікс Б> <тека різниці> <модель>
    python3 два_описи.py звести  <тека з описами А> <суфікс А> <тека різниці> <тека зведених> <модель>
    python3 два_описи.py звірити <тека різниці> <ключ> <вироки>

«звести» — опис А, у якому спірне сказано як спірне: текстова модель дістає опис і перелік розбіжностей, фото не
бачить.

Описи — `<тека>/<ід><суфікс>.json` з полем `опис` (у пробі `надійно/описи`: суфікси `_haiku` і `_sonnet`).
"""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ))
import читач as Ч  # noqa: E402

СИСТЕМА = ("Two people independently described the same clothing item from the same photos. List every fact on which "
           "the two descriptions disagree: a detail that one states one way and the other states differently, or that "
           "one states as present and the other as absent or as not visible. Leave out facts that only one of them "
           "mentions and differences of wording. Return raw JSON: a list of {\"a\": the words of description A, "
           "\"b\": the words of description B, \"about\": the part or property in two or three words}; an empty list "
           "when they agree.")
СИСТЕМА_ЗВЕДЕННЯ = ("You edit a description of a clothing item. A second person described the same item independently "
                     "from the same photos; below the description are the facts on which the two disagree. Rewrite "
                     "the description so that it asserts no disputed fact as certain. Where the two give different "
                     "values, write it as one observer who cannot tell which: \"either X or Y\". Where the second "
                     "person says the part is not visible, drop the claim or say it cannot be seen. Never mention "
                     "the second person, the other description or the disagreement itself. Keep every other "
                     "sentence as it is and add no new facts. Return only the rewritten description.")


def звести(з):
    ід, опис, пари, тека, модель = з
    вихід = тека / f"{ід}_опис.json"
    if вихід.exists():
        return вихід
    if not пари:
        текст, ціна = опис, 0
    else:
        спірне = "\n".join(f"- {п.get('about', '')}: first person — \"{п.get('a', '')}\"; second person — "
                           f"\"{п.get('b', '')}\"" for п in пари)
        о = Ч.claude(модель, СИСТЕМА_ЗВЕДЕННЯ, [{"type": "text", "text": f"DESCRIPTION\n{опис}\n\nDISPUTED\n{спірне}"}],
                     тека)
        if not о:
            return None
        текст, ціна = о["result"].strip(), о.get("total_cost_usd")
    вихід.write_text(json.dumps({"id": ід, "модель": модель, "опис": текст, "спірних": len(пари), "cost": ціна},
                                ensure_ascii=False, indent=1), encoding="utf-8")
    return вихід


def різниця(з):
    ід, а, б, тека, модель = з
    вихід = тека / f"{ід}.json"
    if вихід.exists():
        return вихід
    о = Ч.claude(модель, СИСТЕМА, [{"type": "text", "text": f"DESCRIPTION A\n{а}\n\nDESCRIPTION B\n{б}"}], тека)
    if о:
        текст = о["result"]
        try:
            пари = json.loads(текст[текст.index("["):текст.rindex("]") + 1])
        except ValueError:
            пари = [{"_сире": текст}]
        вихід.write_text(json.dumps({"id": ід, "модель": модель, "різне": пари, "cost": о.get("total_cost_usd")},
                                    ensure_ascii=False, indent=1), encoding="utf-8")
        return вихід


def _слова(текст):
    return {с for с in re.findall(r"[a-z]{4,}", текст.lower())}


def звірити(тека, ключ, вироки):
    """Хибні твердження обох описів за суддею: чи лежить таке твердження в розбіжності двох описів."""
    усього, знайдено = {"переклад_haiku": 0, "переклад_sonnet": 0}, {"переклад_haiku": 0, "переклад_sonnet": 0}
    розбіжностей = 0
    for ід, річ in ключ.items():
        пари = json.loads((тека / f"{ід}.json").read_text(encoding="utf-8"))["різне"]
        розбіжностей += len(пари)
        for мітка, шлях in річ["описи"].items():
            if шлях not in усього:
                continue
            бік = "a" if шлях == "переклад_haiku" else "b"
            for х in вироки[ід]["descriptions"].get(мітка) or []:
                усього[шлях] += 1
                цитата = _слова(х["quote"])
                влучив = any(len(цитата & _слова(str(п.get(бік, "")))) >= max(2, len(цитата) // 3) for п in пари)
                знайдено[шлях] += влучив
                print(f"{'+' if влучив else '-'} {ід} {шлях}: «{х['quote'][:90]}» — {х['why'][:90]}")
    print(f"розбіжностей названо {розбіжностей}; хибних тверджень у розбіжностях: Haiku {знайдено['переклад_haiku']} із "
          f"{усього['переклад_haiku']}, Sonnet {знайдено['переклад_sonnet']} із {усього['переклад_sonnet']}")


if __name__ == "__main__":
    if sys.argv[1] == "звірити":
        звірити(Path(sys.argv[2]).resolve(), json.loads(Path(sys.argv[3]).read_text(encoding="utf-8")),
                json.loads(Path(sys.argv[4]).read_text(encoding="utf-8")))
    elif sys.argv[1] == "звести":
        та, са, різне, тека, модель = sys.argv[2:7]
        тека = Path(тека).resolve()
        тека.mkdir(parents=True, exist_ok=True)
        завдання = [(ф.stem, json.loads((Path(та) / f"{ф.stem}{са}.json").read_text(encoding="utf-8"))["опис"],
                     json.loads(ф.read_text(encoding="utf-8"))["різне"], тека, модель)
                    for ф in sorted(Path(різне).glob("*.json"))]
        with ThreadPoolExecutor(4) as п:
            for ш in п.map(звести, завдання):
                print(ш)
    else:
        та, са, тб, сб, тека, модель = sys.argv[2:8]
        тека = Path(тека).resolve()
        тека.mkdir(parents=True, exist_ok=True)
        завдання = []
        for ф in sorted(Path(та).glob(f"*{са}.json")):
            ід = ф.name[: -len(са + ".json")]
            б = Path(тб) / f"{ід}{сб}.json"
            if б.exists():
                завдання.append((ід, json.loads(ф.read_text(encoding="utf-8"))["опис"],
                                 json.loads(б.read_text(encoding="utf-8"))["опис"], тека, модель))
        with ThreadPoolExecutor(4) as п:
            for ш in п.map(різниця, завдання):
                print(ш)
