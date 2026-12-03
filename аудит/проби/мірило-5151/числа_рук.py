"""Числа мірила #5151 з теки одного проходу (…/ядро/<прохід>/<ситуація>): речі кожної руки на останній картці,
виклики моделі з обміни.jsonl (якщо він є) Запуск: python3 -I числа_рук.py <тека>."""
import json
import sys
from pathlib import Path

тека = Path(sys.argv[1])
рядки = [json.loads(р) for р in (тека / "руки.jsonl").read_text(encoding="utf-8").splitlines() if р.strip()]
for картка in рядки[-1]["картки"]:
    речі = картка["речі"]
    print(f"рука {картка['рука']}: речей {len(речі)}; слоти {[р.get('слот') for р in речі]}; "
          f"без посилання крамниці {sum(1 for р in речі if not р.get('урл'))}")
файл = тека / "обміни.jsonl"
if файл.is_file():
    вхід = вихід = виклики = 0
    for р in файл.read_text(encoding="utf-8").splitlines():
        о = json.loads(р)
        виклики += 1
        try:
            вжиток = json.loads(о["відповідь"]).get("usage") or {}
        except (TypeError, ValueError):
            вжиток = {}
        вхід += вжиток.get("input_tokens", 0)
        вихід += вжиток.get("output_tokens", 0)
    print(f"виклики моста {виклики}; токени входу {вхід}, виходу {вихід}")
