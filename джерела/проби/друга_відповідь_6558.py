"""Друга відповідь ходу на записаних обмінах (#6558): скільки відкинуто старим читанням і що дає нове.

Старе читання вимагало від другої відповіді JSON `{"reply": …}` (`договір_розмови.МЕЖА_ТЕКСТУ`): проза відкидалась.
Нове читає її звичайним текстом (`ситуація._відповідь_з_результату`). Проба обходить теки записів (`argv`), бере кожен обмін
розмови із `tool_result` у запиті й лічить: скільки других відповідей було, скільки старе читання відкинуло, скільки
нове відкидає, і чи текст їй той самий там, де JSON був цілий.

    python3 -I проби/друга_відповідь_6558.py <тека записів>...
Очікуване: після правки «відкинуто нове» — лише порожні й сирі об'єкти; де старе читання дало текст, нове дає той самий.
"""
import json
import os
import sys


def старе(текст):
    """Те, що давала `читач.читати(…, МЕЖА_ТЕКСТУ)`: `reply`, якщо відповідь — ціле JSON-обʼєкт з рядком reply."""
    try:
        о = json.loads(текст)
    except (TypeError, ValueError):
        return None
    return о["reply"] if isinstance(о, dict) and isinstance(о.get("reply"), str) and о["reply"] else None


def нове(текст):
    """Те, що дає ход тепер (`ситуація._текст_другої_відповіді`)."""
    from ядро import ситуація

    return ситуація._текст_другої_відповіді({"текст": текст})[0]


def обміни(тека):
    for корінь, _, файли in os.walk(тека):
        for ім in sorted(файли):
            if not ім.endswith(".json"):
                continue
            try:
                with open(os.path.join(корінь, ім), encoding="utf-8") as ф:
                    д = json.load(ф)
            except (OSError, ValueError):
                continue
            if not isinstance(д, dict) or "запит" not in д or "відповідь" not in д:
                continue
            запит, відп = д["запит"], д["відповідь"]
            if isinstance(запит, dict) and "messages" in запит:
                зміст = запит["messages"][0]["content"]
                зміст = зміст if isinstance(зміст, str) else "".join(
                    б.get("text", "") for б in зміст if isinstance(б, dict))
            else:
                зміст = json.dumps(запит, ensure_ascii=False)
            if '"tool_result"' not in зміст:
                continue
            if isinstance(відп, dict) and "body" in відп:
                try:
                    відп = "".join(б.get("text", "") for б in json.loads(відп["body"]).get("content", []))
                except ValueError:
                    відп = ""
            if isinstance(відп, str):
                yield os.path.join(корінь, ім), відп


def головне(теки):
    всього = було_відкинуто = стало_відкинуто = той_самий = цілих = 0
    for тека in теки:
        р = [0, 0, 0]
        for файл, відп in обміни(тека):
            було, стало = старе(відп), нове(відп)
            р[0] += 1
            р[1] += був_відкинуто(було)
            р[2] += стало is None
            цілих += було is not None
            той_самий += було is not None and стало == було
            if було is not None and стало != було:
                print("ЗМІНИЛОСЬ:", файл)
        print(f"{тека}: других відповідей {р[0]}, відкинуто було {р[1]}, стало {р[2]}")
        всього += р[0]
        було_відкинуто += р[1]
        стало_відкинуто += р[2]
    print(f"РАЗОМ: других відповідей {всього}; відкинуто було {було_відкинуто}, стало {стало_відкинуто}; "
          f"де JSON був цілий ({цілих}) — той самий текст: {той_самий}")


def був_відкинуто(було):
    return int(було is None)


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    головне(sys.argv[1:])
