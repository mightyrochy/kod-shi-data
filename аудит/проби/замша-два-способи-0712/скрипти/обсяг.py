"""Скільки речі повного каталогу описує кожен частковий запис про шкіру й ворс — відмова, бажання чи названа річ
(`під_день.збіг`). Запуск із кореня робочої копії: `python3 аудит/проби/замша-два-способи-0712/скрипти/обсяг.py
<вихід.json>`; ДО — на `main`, ПІСЛЯ — на гілці, той самий каталог записів (`ядро.записи_речей.записи`)."""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "джерела"))

from ядро import під_день, річ  # noqa: E402
from ядро.записи_речей import записи  # noqa: E402

ЧАСТКОВІ = {
    "без замші, як досі": {"material": ["leather", "faux_leather"], "surface": ["short_pile"]},
    "без замші, новим кодом": {"material": ["suede"]},
    "без нубуку": {"material": ["nubuck"]},
    "без лакованої": {"material": ["patent_leather"]},
    "без шкіри": {"material": ["leather"]},
    "без ворсу": {"surface": ["short_pile"]},
}


def main(вихід):
    речі = []
    for ід, з in sorted(записи().items()):
        р = річ.читати({"id": ід, "слот": з.get("місце"), "назва": ід, "ціна": 1000,
                        "фото": ["https://example.org/x.jpg"], "мітки_речі": з})
        if not р.збої:
            речі.append(р)
    підсумок = {"речей": len(речі)}
    for слова, частковий in ЧАСТКОВІ.items():
        за_місцем = Counter(р.слот for р in речі if під_день.збіг(р, частковий))
        підсумок[слова] = {"усього": sum(за_місцем.values()), **dict(sorted(за_місцем.items()))}
        print(слова, підсумок[слова]["усього"], dict(за_місцем.most_common(4)))
    Path(вихід).write_text(json.dumps(підсумок, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
