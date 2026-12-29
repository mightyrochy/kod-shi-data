"""З кореня репозиторію запустіть python аудит/проби/Поради-примірки-7698/звірити.py.

Два необов'язкові аргументи — тека джерел (наприклад, з 8a6f63d13) і тека проб.
У stdout ідуть пари «порада картки — дія в примірці» у форматі JSONL, у stderr — кількість.
Для порівняння версій передайте обом ту саму теку проб. Моделі й мережі не потрібно.
"""
import json
import re
import sys
from pathlib import Path


def поради(проби):
    різні = {}
    for шлях in sorted(проби.glob("Десять-*/прогони/*/VIDPOVIDI/обмін/*.json")):
        запис = json.loads(шлях.read_text(encoding="utf-8"))
        тіло = запис["відповідь"].get("body", "")
        if "advice" not in тіло:
            continue
        for блок in json.loads(тіло).get("content", []):
            текст = блок.get("text", "")
            if '"advice"' not in текст:
                continue
            for порада in json.loads(текст).get("advice", []):
                # У показ уже приходять розкриті назви й зняті посилання на речі.
                рядок = re.sub(r"\{f\d+:([^}]+)\}", r"\1", порада["says"])
                рядок = re.sub(r"\s*\(f\d+\)", "", рядок)
                різні.setdefault(рядок, "чоловіків" in шлях.relative_to(проби).parts[0])
    if not різні:
        raise SystemExit("У теці проб немає записаних обмінів Десять-*")
    return різні


def звірити(джерела, проби):
    sys.path.insert(0, str(джерела.resolve()))
    from приміряння import промпт
    from ядро.стать import ЖІНКА, ЧОЛОВІК

    усі = поради(проби)
    лишилося = 0
    for рядок, чоловік in sorted(усі.items()):
        def дії(повтор):
            запит = промпт([{"слот": "верх"}], як_носити=[рядок], повтор=повтор, стать=ЧОЛОВІК if чоловік else ЖІНКА)
            return json.loads(запит).get("how_to_wear", [])

        перші = дії(False)
        if перші != дії(True):
            raise AssertionError(f"Повтор змінив дію для «{рядок}»")
        лишилося += bool(перші)
        print(json.dumps([рядок, перші], ensure_ascii=False))
    print(f"Різних порад {len(усі)}, із них у запиті {лишилося}", file=sys.stderr)


if __name__ == "__main__":
    звірити(Path(sys.argv[1] if len(sys.argv) > 1 else "джерела"),
            Path(sys.argv[2] if len(sys.argv) > 2 else "аудит/проби"))
