#!/usr/bin/env python3
"""Лічба знаків назв у записаних обмінах #6606: що модель написала на місці назви речі, яку форму поставив код і скільки
повторів межі дала хибна форма. Запуск: python3 лічба.py <тека-прогону>... Обміни: с2 — `обміни/*.json`, ж4 —
`<сцена>/VIDPOVIDI/обмін/*.json`. Відмінок за знаком-літерою (до правки) чи за словом форми (після) — як у записі."""
import glob, json, re, sys

ЗНАК = re.compile(r"\{\s*(f\d+)\s*(?::([^{}]*))?\}")


def відповіді(тека):
    for ф in sorted(glob.glob(тека + "/обміни/*.json")):
        j = json.load(open(ф, encoding="utf-8")); yield ф, j["запит_повний"], str(j["відповідь"])
    for ф in sorted(glob.glob(тека + "/*/VIDPOVIDI/обмін/*.json")):
        j = json.load(open(ф, encoding="utf-8")); запит = json.dumps(j["запит"], ensure_ascii=False)
        тіло = j["відповідь"]["body"] if isinstance(j["відповідь"], dict) else str(j["відповідь"])
        try:
            відповідь = "".join(б.get("text", "") for б in json.loads(тіло)["content"])
        except Exception:
            відповідь = тіло
        yield ф, запит, відповідь


def форми_в_запиті(запит):
    """f → форми, з запису в запиті моделі (`"f":"f3"` поруч із `"forms":{…}`)."""
    вих = {}
    for м in re.finditer(r'"forms":\s*(\{[^{}]*\})', запит.replace('\\"', '"')):
        після = запит.replace('\\"', '"')[м.end():м.end() + 1500]
        ф = re.search(r'"f":\s*"(f\d+)"', після) or re.search(r'"f":\s*"(f\d+)"', запит.replace('\\"', '"')[max(0, м.start() - 1500):м.start()][::-1][::-1])
        if ф:
            try:
                вих.setdefault(ф.group(1), json.loads(м.group(1)))
            except Exception:
                pass
    return вих


def main():
    всього = повторів = хибна_форма = 0
    for тека in sys.argv[1:]:
        for ф, запит, відповідь in відповіді(тека):
            повтор = re.findall(r'"?reason"?:\s*"((?:wrong_form|a sign holds|Latin letters|a sign names|a brace)[^"]{0,160})', запит.replace('\\"', '"'))
            if '"rejected"' in запит.replace('\\"', '"') and повтор:
                повторів += 1; хибна_форма += any(р.startswith("a sign holds") for р in повтор)
            форми = форми_в_запиті(запит)
            for м in ЗНАК.finditer(відповідь):
                всього += 1
                ліворуч = " ".join(відповідь[:м.start()].split()[-4:]); праворуч = " ".join(відповідь[м.end():].split()[:2])
                зміст = (м.group(2) or "").strip()
                поставлено = форми.get(м.group(1), {}).get(зміст, "") if len(зміст) == 1 else зміст
                print(f"{ф.split('/')[-1]:>10} | …{ліворуч} [{м.group(0)} → {поставлено}] {праворуч}…")
    print(f"\nзнаків назв: {всього}; повторів межі: {повторів}; з них хибна форма: {хибна_форма}")


main()
