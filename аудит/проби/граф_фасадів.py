"""Статичне мірило К8. Запуск: python3 аудит/проби/граф_фасадів.py джерела [фасад]."""
import argparse
import ast
import json
from pathlib import Path


def заявлені_модулі(джерела):
    дерево = ast.parse((джерела / "status.py").read_text(encoding="utf-8"))
    for вузол in дерево.body:
        if isinstance(вузол, ast.Assign) and any(
            isinstance(назва, ast.Name) and назва.id == "МОДУЛІ_ПРОДУКТУ"
            for назва in вузол.targets
        ):
            return set(ast.literal_eval(вузол.value))
    raise ValueError("У status.py немає МОДУЛІ_ПРОДУКТУ")


def імпорти(дерево):
    for вузол in ast.walk(дерево):
        if isinstance(вузол, ast.Import):
            for назва in вузол.names:
                yield назва.name.split(".")[0]
        elif isinstance(вузол, ast.ImportFrom) and not вузол.level and вузол.module:
            yield вузол.module.split(".")[0]


def досяжні(граф, початок):
    бачені = {початок}
    черга = [початок]
    while черга:
        нові = граф[черга.pop()] - бачені
        бачені.update(нові)
        черга.extend(нові)
    return бачені


def найбільша_група(граф):
    обернений = {імʼя: set() for імʼя in граф}
    for звідки, куди in граф.items():
        for імʼя in куди:
            обернений[імʼя].add(звідки)
    решта = set(граф)
    найбільша = 0
    while решта:
        імʼя = next(iter(решта))
        група = досяжні(граф, імʼя) & досяжні(обернений, імʼя)
        найбільша = max(найбільша, len(група))
        решта -= група
    return найбільша


def вимір(джерела, фасад):
    імена = заявлені_модулі(джерела)
    дерева = {
        імʼя: ast.parse((джерела / f"{імʼя}.py").read_text(encoding="utf-8"))
        for імʼя in імена
    }
    граф = {імʼя: set(імпорти(дерево)) & імена for імʼя, дерево in дерева.items()}
    ядро = sorted(
        шлях for шлях in (джерела / "ядро").rglob("*.py")
        if "тести" not in шлях.relative_to(джерела / "ядро").parts
    )
    імпорти_фасаду = sum(
        назва == фасад
        for дерево in дерева.values()
        for назва in імпорти(дерево)
    ) + sum(
        назва == фасад
        for шлях in ядро
        for назва in імпорти(ast.parse(шлях.read_text(encoding="utf-8")))
    )
    фасади = [
        імʼя for імʼя, дерево in дерева.items()
        if граф[імʼя] and not any(
            isinstance(вузол, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            for вузол in ast.walk(дерево)
        )
    ]
    return {
        "модулі": len(дерева),
        "прохідні_модулі": sorted(фасади),
        "імпорти_фасаду": імпорти_фасаду,
        "найбільша_група": найбільша_група(граф),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("джерела", type=Path)
    parser.add_argument("фасад", nargs="?", default="feed")
    args = parser.parse_args()
    print(json.dumps(вимір(args.джерела, args.фасад), ensure_ascii=False, indent=2))
