"""Однакові словосполучення у різних контекстах. Збережені дерева дозволяють тест без моделі."""
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4] / "джерела"))

from аналіз import дерево, мережа
from збирання import підстави
from назви import ТУТ
from належність import належність
from словник import з_дерева

ПРИКЛАДИ = (
    ("сукня", "The dress has an A-line silhouette.", "silhouette", "назва", "dress", ""),
    ("сукня", "The dress has an A-line skirt.", "silhouette", "інше місце", "skirt", ""),
    ("низ", "The skirt has an A-line silhouette.", "silhouette", "назва", "skirt", ""),
    ("сукня", "The skirt of the dress has an A-line shape.", "silhouette", "дві назви", "dress", ""),
    ("верх", "The shirt has a cuff that closes with buttons.", "fastening.means", "назва", "shirt", "cuff"),
    ("верх", "The shirt closes with buttons.", "fastening.means", "назва", "shirt", ""),
    ("верхній_шар", "The coat has pockets with metal zippers.", "fastening.means", "назва", "coat", "pocket"),
    ("верхній_шар", "The coat has no pockets with metal zippers.", "fastening.means", "заперечення", "coat", "pocket"),
    ("верхній_шар", "The coat is shown with a shirt with long sleeves.", "sleeve_length", "інше місце", "shirt", "sleeve"),
    ("сукня", "The item is a dress. It has long sleeves.", "sleeve_length", "займенник", "dress", "sleeve"),
    ("сукня", "The dress and a coat are pictured. It has long sleeves.", "sleeve_length", "невідомо", "it", "sleeve"),
)
ФАЙЛ = ТУТ / "дерева.json"


def зберегти():
    модель = мережа()
    записи = {т: дерево(модель(т)) for м, т, *_ in ПРИКЛАДИ}
    ФАЙЛ.write_text(json.dumps(записи, ensure_ascii=False) + "\n")


def перевірити():
    дерева = json.loads(ФАЙЛ.read_text())
    правильно = 0
    раніше, тепер = [], []
    for м, текст, поле, стан, кінець, частина in ПРИКЛАДИ:
        раніше.append([к["код"] for к in з_дерева(м, дерева[текст])])
        записи = підстави(м, дерева[текст])
        адреси = [а for п, к, рядки in записи if п == поле for а in рядки]
        if len(адреси) != 1:
            print("Неоднозначна підказка", текст, адреси)
            continue
        _, _, _, шлях, маркери = адреси[0]
        результат, частини = належність(м, шлях, маркери)
        деталі = [л for в, _, л, *_ in шлях if в in частини]
        if результат != стан or шлях[-1][2] != кінець or (частина and частина not in деталі):
            print(текст, результат, шлях, маркери, деталі)
            continue
        тепер.append((результат, деталі))
        правильно += 1

    print("Знайдено очікуваний шлях і стан", правильно, "з", len(ПРИКЛАДИ))
    assert правильно == len(ПРИКЛАДИ)
    пари = [(0, 1), (4, 5), (6, 7), (9, 10)]
    for назва, дані in (("код #6014", раніше), ("стан і деталі", тепер)):
        print(назва, "розрізняє", sum(дані[а] != дані[б] for а, б in пари), "з", len(пари))
    assert all(тепер[а] != тепер[б] for а, б in пари)


if __name__ == "__main__":
    if "--зберегти" in sys.argv:
        зберегти()
    перевірити()
