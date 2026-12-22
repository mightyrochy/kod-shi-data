"""#6708. Приклад відповіді `готові` для екрана «Барви» (#5653): три різні жінки й одна без рис, один день. Друга взяла
палітру й замінила в ній акцент (`взята`), решта нічого не взяли (`null`).

З джерела/: python -B проби/готові_палітри_6708.py [--записати]
Без аргументу звіряє файл `аудит/проби/готові-палітри-6708.json` з тим, що модуль рахує зараз.
"""
import json
import sys
from pathlib import Path

ТУТ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ТУТ))
ФАЙЛ = ТУТ.parent / "аудит" / "проби" / "готові-палітри-6708.json"


def профіль(драп=None, **поля):
    return {"колір": {"шкіра": ["#e2b898"], "волосся": ["#c0a070"], "очі": "#7090a0", "колір_очей": поля["eye_family"],
                      "колорит": {"поля": {"hair_grey": "none", **поля}, "невідомо": {}, "слово": []}},
            "драп": драп or {}}


ЖІНКИ = {
    "блакитні очі, золотаве волосся, її метал — золото": профіль(
        {"метал": "золото"}, skin_depth="light", skin_undertone="warm", hair_depth="light", hair_tone="golden",
        eye_family="blue", eye_depth="light", clarity="soft"),
    "карі очі, темне волосся, її білий — оптичний, метал — срібло": профіль(
        {"метал": "срібло", "білий": "оптичний"}, skin_depth="mid_light", skin_undertone="cool", hair_depth="deep",
        hair_tone="neutral", eye_family="brown", eye_depth="deep", clarity="mid_chroma"),
    "зелені очі, чорне волосся, підтону не сказала": профіль(
        skin_depth="very_light", skin_undertone="neutral", hair_depth="very_deep", hair_tone="ash",
        eye_family="green", eye_depth="mid_lightness", clarity="clear"),
    "без рис": {"колір": {}},
}


def приклад():
    from ядро.готові_палітри import для_неї
    from ядро.поняття import Ситуація

    відповіді = {назва: для_неї(п, Ситуація(1)) for назва, п in ЖІНКИ.items()}
    взяла = list(ЖІНКИ)[1]
    перша = відповіді[взяла]["готові"][0]
    вибір = {**перша["вибір"], "акцент": перша["заміни"]["акцент"][0]}
    return {**відповіді, взяла: для_неї(ЖІНКИ[взяла], Ситуація(1), вибір)}


if __name__ == "__main__":
    текст = json.dumps(приклад(), ensure_ascii=False, indent=1) + "\n"
    if "--записати" in sys.argv:
        ФАЙЛ.write_text(текст, encoding="utf-8")
    збіг = ФАЙЛ.read_text(encoding="utf-8") == текст
    print("приклад збігається з модулем" if збіг else "приклад застарів: --записати")
    sys.exit(not збіг)
