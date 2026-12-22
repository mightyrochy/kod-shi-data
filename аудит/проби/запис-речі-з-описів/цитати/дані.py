"""Вибірки #5907 і #5908 з уже наявними цитатами."""
import gzip
import json
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parents[1]


def товари(назва):
    вихід = {}
    for тека in ("початок", "частини/5908-01"):
        for шлях in sorted((КОРІНЬ / тека / назва).glob("*.jsonl.gz")):
            with gzip.open(шлях) as ф:
                for р in map(json.loads, ф):
                    assert р["ід"] not in вихід
                    вихід[р["ід"]] = р
    assert len(вихід) == 400
    return вихід


def отримати(напрям):
    вхід = товари("вхід")
    записи = товари("записи")
    for і in sorted(вхід):
        текст = вхід[і]["опис"]
        цитати = []
        for р in записи[і][напрям]:
            if р["джерело"] != "опис":
                continue
            if напрям == "колір":
                стан = "основа" if р["місце"] == "основа" else "інше"
            else:
                стан = р["стан"]
                if стан not in ("є", "нема"):
                    continue
            слова = р["слова"]
            if слова and текст.count(слова) == 1:
                а = текст.index(слова)
                цитати.append((а, а + len(слова), стан))
        yield і, текст, sorted(set(цитати))
