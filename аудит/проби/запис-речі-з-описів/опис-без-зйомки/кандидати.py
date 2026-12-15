"""Кандидати на прибирання: речення описів архіву зі словами про зйомку, пачками по 600 для малої моделі.

З кореня репозиторію: python3 аудит/проби/запис-речі-з-описів/опис-без-зйомки/кандидати.py <архів> <тека пачок>
Пише в теку пачок `кандидати.json` ([ід, номер речення, речення]) і пачки `в_<N>.json` ({"<номер кандидата>":
речення}). Відповіді моделі (`о_<N>.json`, номери кандидатів) зводить `звести.py` у `прибрані.json.gz`."""
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from речення import кандидат, речення  # noqa: E402


def main(архів, тека):
    тека = Path(тека)
    тека.mkdir(parents=True, exist_ok=True)
    записи = {}
    with gzip.open(архів, "rt", encoding="utf-8") as ф:
        for рядок in ф:
            і, запис = json.loads(рядок)
            записи[і] = запис
    канд = [(і, н, р) for і in sorted(записи) for н, р in enumerate(речення(записи[і].get("опис") or "")) if кандидат(р)]
    (тека / "кандидати.json").write_text(json.dumps(канд, ensure_ascii=False), encoding="utf-8")
    for п in range(0, len(канд), 600):
        пачка = {str(п + к): х[2] for к, х in enumerate(канд[п:п + 600])}
        (тека / f"в_{п // 600}.json").write_text(json.dumps(пачка, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(канд))


if __name__ == "__main__":
    main(*sys.argv[1:3])
