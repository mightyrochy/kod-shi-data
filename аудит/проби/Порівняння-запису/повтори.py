#!/usr/bin/env python3
"""Скільки тексту запитів повторюється — з уже записаних обмінів, без викликів.

    python3 повтори.py <тека прогону живої моделі> [--дні <тека дня А> <тека дня Б>]

Знаки — текст запиту з `VIDPOVIDI`. Токени — частка знаків × токени входу другого виклику пари (`ціна.jsonl`;
для запитів заглушки — токенів на знак першого складання живого прогону). Однакові рядки пулу поза спільним початком —
рядки `pool.rows` / `candidates.rows`, збіжні весь, крім номера `n` (номер у кожному запиті свій).
"""
import argparse, json, os
from pathlib import Path


def обмін(ф):
    голова, _, хвіст = ф.read_text(encoding="utf-8").partition("\n── ВІДПОВІДЬ (")
    return голова.partition("\n")[2], хвіст.partition("\n")[2]


def рядки(текст):
    о = json.JSONDecoder().raw_decode(текст[текст.find("{"):])[0]
    пул = о.get("pool") or о.get("candidates") or {}
    стовпці = пул.get("cols", [])
    н = стовпці.index("n") if "n" in стовпці else None
    return о, [json.dumps([х for і, х in enumerate(р) if і != н], ensure_ascii=False, separators=(",", ":")) for р in пул.get("rows", [])]


def токени(тека):
    """{ім'я обміну: токени входу} для живого прогону: виклик знаходиться за текстом відповіді."""
    ціна = [json.loads(л)["result"] for л in (тека / "ціна.jsonl").read_text(encoding="utf-8").splitlines()]
    вийшло = {}
    for ф in sorted((тека / "VIDPOVIDI").glob("seed*.txt")):
        відповідь = "".join(обмін(ф)[1].split())
        збіги = [x for x in ціна if x and "".join(str(x.get("result")).split()) in відповідь]
        if збіги:
            x = max(збіги, key=lambda x: len(str(x.get("result"))))
            ціна.remove(x)
            u = x["usage"]
            вийшло[ф.name] = u["input_tokens"] + u["cache_creation_input_tokens"] + u["cache_read_input_tokens"]
    return вийшло


def пара(назва, а, б, ткн):
    спільне = len(os.path.commonprefix([а, б]))
    оа, ра = рядки(а)
    об, рб = рядки(б)
    ключі = list(об)
    завдання = json.dumps(об["task"], ensure_ascii=False, separators=(",", ":"))
    і = б.find(завдання)
    межа = і + len(завдання) if і >= 0 and оа["task"] == об["task"] else 0
    мають = set(ра)
    # рядок за спільним початком: шукаємо його місце в другому запиті
    поза, чув = [], б.find('"rows"')
    for р in рб:
        хвіст = р[1:]
        місце = б.find(хвіст, чув)
        if р in мають and (місце < 0 or місце + len(хвіст) > спільне):
            поза.append(р)
    знаків = sum(map(len, поза))
    на_знак = ткн / len(б)
    де = next((к for к in ключі if оа.get(к) != об.get(к)), "—")
    return (назва, len(б), ткн, f"{спільне} · {спільне / len(б):.1%} · {спільне * на_знак:,.0f}", де,
            f"{межа} · {межа / len(б):.1%} · {межа * на_знак:,.0f}",
            f"{len(поза)} із {len(рб)}" if рб else "—", f"{знаків} · {знаків / len(б):.1%} · {знаків * на_знак:,.0f}")


def головна():
    п = argparse.ArgumentParser(description=__doc__)
    п.add_argument("тека", type=Path)
    п.add_argument("--дні", type=Path, nargs=2)
    а = п.parse_args()
    ткн = токени(а.тека)
    склад = sorted((а.тека / "VIDPOVIDI").glob("seed*ПАКЕТ*"))
    суд = sorted((а.тека / "VIDPOVIDI").glob("seed*ВЕРДИКТ*"))
    т = lambda ф: обмін(ф)[0]
    р = [пара("складання рука 1 → рука 2", т(склад[0]), т(склад[1]), ткн[склад[1].name])]
    for ф in суд:
        свої = set(рядки(т(ф))[1])
        с = max(склад, key=lambda х: len(свої & set(рядки(т(х))[1])))
        р.append(пара(f"складання → вибір і ремонт, та сама рука (виклики {с.name[6:8]} → {ф.name[6:8]})", т(с), т(ф), ткн[ф.name]))
    if а.дні:
        д = [т(sorted((х / "VIDPOVIDI").glob("seed*складання*"))[0]) for х in а.дні]
        на_знак = ткн[склад[0].name] / len(т(склад[0]))
        р.append(пара("складання: день А → день Б (заглушка)", д[0], д[1], round(len(д[1]) * на_знак)))
    print("| пара запитів | знаків у другому | токенів входу | спільний початок: знаків · частка · токенів | перший відмінний ключ "
          "| однакове `task` (межа кешу мосту) | спільні рядки поза початком | їхні знаки · частка · токенів |")
    print("|" + "---|" * 8)
    for х in р:
        print("| " + " | ".join(str(в).replace(",", " ") for в in х) + " |")


if __name__ == "__main__":
    головна()
