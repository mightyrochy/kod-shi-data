"""#7297. Живий крок вибору палітри на семи записаних запитах Марти: розбір її слів і вибір палітри, без збору образів.

З джерела/ виконати python3.11 -B ../аудит/проби/Палітри-різні-7297/вибір.py <лічба.json> <відповіді.json> [повторів].
Модель — `claude -p` за підпискою, без платного API, як у стенді (`рв6_стенд.js`). Лічба — {блок: [речей, одяг, повтор]}
з `кольори_каталогу.порахувати` на свіжому каталозі. Риси Марти відновлено за палітрами третього прогону: портрет у
записах не лежить.
"""
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from unittest.mock import patch

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parents[2] / "джерела"))
ДАТА = "2026-12-24"
МОДЕЛЬ = {"вікно": 1_000_000, "джерело_вікна": "model_docs", "вихід": 4_000}
ПОЛЯ = {"hair_grey": "none", "eye_family": "brown", "skin_depth": "light", "skin_undertone": "neutral",
        "hair_depth": "mid_deep", "hair_tone": "neutral", "eye_depth": "mid_lightness", "clarity": "mid_chroma"}
МАРТА = {"колір": {"шкіра": ["#caa38d"], "волосся": ["#716051"], "очі": "#805b41", "колір_очей": "brown",
                   "колорит": {"поля": ПОЛЯ, "невідомо": {}, "слово": []}}, "драп": {}}
СИСТЕМНИЙ = ("You are the model behind a mobile styling app. The user message is the application prompt, verbatim. Do exactly "
             "what it asks and output only the answer it asks for: raw JSON with no code fence when it asks for JSON, plain "
             "prose when it asks for prose. No preamble, no commentary, no tools, no questions back.")
_ТЕКА, _ЯДРО = tempfile.mkdtemp(prefix="палітра-"), Lock()


def спитати(запит):
    """Відповідь живої моделі на запит ядра."""
    тіло = запит["модель"]
    текст = "\n\n".join(filter(None, (тіло.get("system"), *(м["content"] for м in тіло["messages"]))))
    for _ in range(3):
        р = subprocess.run(["claude", "-p", "--model", "sonnet", "--effort", "low", "--tools", "", "--strict-mcp-config",
                            "--no-session-persistence", "--output-format", "json", "--system-prompt", СИСТЕМНИЙ],
                           input=текст, capture_output=True, text=True, timeout=300, cwd=_ТЕКА,
                           env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
        if р.returncode == 0 and not json.loads(р.stdout).get("is_error"):
            return {"текст": json.loads(р.stdout)["result"]}
    raise RuntimeError((р.stderr or р.stdout)[:400])


def провести(крок):
    from ядро import протокол

    while not крок["кінець"]:
        з = крок["запити"][0]
        в = спитати(з)
        with _ЯДРО:
            крок = протокол.відповідь(крок["сесія"], з["ключ"], в)
    return крок


def один(завдання):
    from ядро import протокол

    запит, повтор = завдання
    репліки = [{"хто": "вона", "текст": запит["CHAT_TEXT"]}]
    with _ЯДРО:
        крок = протокол.розмова({"розмова": f"{запит['id']}-{повтор}", "репліки": репліки, "дата": ДАТА, "модель": МОДЕЛЬ})
    день = провести(крок)
    with _ЯДРО:
        крок = протокол.палітра({"профіль": МАРТА, "ситуація": день["ситуація"], "дата": ДАТА, "модель": МОДЕЛЬ})
    питання = json.loads(крок["запити"][0]["модель"]["messages"][-1]["content"])
    р = провести(крок)["палітра"]
    вибір = р["вибір"]
    колір = вибір["вибір_кольору"]
    return {"запит": запит["id"], "повтор": повтор, "подія": питання["day"].get("occasion"),
            "запропоновано": [г["id"] for г in питання["ready_palettes"]],
            "обрала": {"схема": вибір["схема"], "основа": колір["база"], "hex": колір["база_hex"], **(вибір.get("палітра") or {})},
            "далі": [(д.get("вибір") or д)["вибір_кольору"]["база"] for д in р.get("далі") or ()],
            "причини": вибір["причини"], "відхилено": р["відхилено"], "без_моделі": р["без_моделі"]}


def головна(лічба, куди, повторів=3):
    from ядро import кольори_каталогу

    наявність = {к: кольори_каталогу.Наявність(*в) for к, в in json.loads(Path(лічба).read_text("utf-8")).items()}
    запити = json.loads((ТУТ / "запити.json").read_text("utf-8"))["запити"]
    with patch.object(кольори_каталогу, "наявність", lambda: наявність), ThreadPoolExecutor(3) as пул:
        записи = list(пул.map(один, [(з, н + 1) for з in запити for н in range(повторів)]))
    Path(куди).write_text(json.dumps(записи, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for з in записи:
        print(з["запит"], з["повтор"], *з["обрала"].values(), "далі:", *з["далі"], з["відхилено"] or "", з["без_моделі"] or "")
    print("основи:", Counter(з["обрала"]["основа"] for з in записи).most_common())


if __name__ == "__main__":
    головна(*sys.argv[1:3], *map(int, sys.argv[3:4]))
