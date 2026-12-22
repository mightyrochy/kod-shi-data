"""Перевірка однакового застосування словника в пакеті та до однієї речі."""
import hashlib
from pathlib import Path
import sys

# У проєкті є власний profile.py. Стандартний модуль має лишитися доступним spaCy.
sys.path.append(str(Path(__file__).resolve().parents[4] / "джерела"))
from аналіз import читати, мережа
from ядро import записи_речей
from дані_словника import ТУТ
from словник import кандидат, з_дерева, з_опису


def перевірити(тека):
    база = записи_речей.записи()
    підказки = dict(читати(ТУТ / "кандидати.jsonl.gz"))
    лишилося = set(база)
    for н in range(3):
        for і, х, слова in читати(тека / f"{н}.jsonl.gz"):
            лишилося.remove(і)
            assert х == hashlib.sha256(база[і]["опис"].encode()).hexdigest()
            з_пакета = [кандидат(*р) for р in підказки.get(і, [])]
            if з_дерева(база[і]["місце"], слова) != з_пакета:
                raise ValueError(і)
    assert not лишилося
    print("Однакові підказки", len(база))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        перевірити(Path(sys.argv[1]))
    else:
        import json
        print(json.dumps(з_опису(sys.argv[1], sys.argv[2], мережа()), ensure_ascii=False))
