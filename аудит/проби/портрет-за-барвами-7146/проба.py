"""Чи читає модель стилістки портрет, де барви видно, а обличчя мале (#7146). Запит — той самий рядок, який збірка кладе в
сторінку (`міст_вхід.промпт_кольору`); картинка перша, текст другий, як у `модельРукиП`. Моделі — `claude -p` за
підпискою, зусилля low; версію пишемо з `modelUsage`. Кадри складено з фото, що вже лежать у репозиторії.

  python3 проба.py <джерела «до»> <джерела «після»> <тека кадрів> [проходів]

КАДРИ=«ж7, далі;ж8, далі» — лише ці кадри, відповіді — в `повтори-<модель>.jsonl`.
"""
import base64
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageEnhance

ТУТ = Path(__file__).resolve().parent
НАБІР, СЦЕНА = ТУТ.parent / "набір-фото-жінок", ТУТ.parent / "Прохід-через-міст-2026-11-21" / "вхід"
СИСТЕМНИЙ = "Follow the task in the user message. Return only what it asks for."
МОДЕЛЬ = os.environ.get("МОДЕЛЬ", "sonnet")


def набір(імʼя):
    return Image.open(НАБІР / f"{імʼя}.jpg").convert("RGB")


def відступила(кадр, частка):
    """Та сама жінка далі від камери: кадр зменшено до частки сторони, навколо — її ж стіна."""
    ш, в = кадр.size
    тло = Image.new("RGB", (ш, в), кадр.getpixel((8, 8)))
    мала = кадр.resize((round(ш * частка), round(в * частка)))
    тло.paste(мала, ((ш - мала.width) // 2, в - мала.height))
    return тло


def неон(кадр):
    ч, з, с = кадр.split()
    return Image.merge("RGB", (ч.point(lambda x: min(255, int(x * 1.25 + 40))), з.point(lambda x: int(x * .3)),
                               с.point(lambda x: min(255, int(x * 1.3 + 50)))))


def кадри():
    сцена = Image.open(СЦЕНА / "portrait.jpg").convert("RGB")
    ж1, ж2, ж7 = набір("ж1-портрет"), набір("ж2-портрет"), набір("ж7-портрет")
    return {
        "портрет сцени": сцена,
        "він же, ближче": сцена.crop((60, 50, 260, 310)),
        "ж1, портрет": ж1, "ж1, далі": відступила(ж1, .5),
        "ж2, портрет": ж2, "ж2, далі": відступила(ж2, .5),
        "ж4, портрет": набір("ж4-портрет"), "ж4, далі": відступила(набір("ж4-портрет"), .5),
        "ж7, портрет": ж7, "ж7, далі": відступила(ж7, .5),
        "ж8, портрет": набір("ж8-портрет"), "ж8, далі": відступила(набір("ж8-портрет"), .5),
        "ж1, повний зріст": набір("ж1-повний-зріст"),
        "ж4, повний зріст": набір("ж4-повний-зріст"),
        "ж2, обличчя 20 пікселів": набір("ж2-повний-зріст").resize((190, 256)),
        "чорно-білий": ж1.convert("L").convert("RGB"),
        "темний": ImageEnhance.Brightness(ж2).enhance(.07),
        "неон": неон(ж1),
        "ж14: темні окуляри, чорно-білий": набір("ж14-портрет"),
        "без обличчя": Image.open(СЦЕНА / "item.jpg").convert("RGB").crop((60, 330, 560, 960)),
    }


def промпт(джерела):
    код = "import sys; sys.path.insert(0, '.'); import міст_вхід; print(міст_вхід.промпт_кольору())"
    return json.loads(subprocess.run([sys.executable, "-c", код], cwd=джерела, capture_output=True, text=True,
                                     check=True).stdout)


def спитати(запит, файл):
    вміст = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                          "data": base64.b64encode(файл.read_bytes()).decode()}},
             {"type": "text", "text": запит}]
    п = subprocess.run(["claude", "-p", "--model", МОДЕЛЬ, "--effort", "low", "--tools", "", "--strict-mcp-config",
                        "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json",
                        "--verbose", "--system-prompt", СИСТЕМНИЙ],
                       input=json.dumps({"type": "user", "message": {"role": "user", "content": вміст}}) + "\n",
                       capture_output=True, text=True, timeout=600, cwd=tempfile.gettempdir())
    ітог = next((json.loads(р) for р in п.stdout.splitlines() if '"type":"result"' in р), {})
    return {"версія": sorted(ітог.get("modelUsage") or {}), "текст": ітог.get("result") or (п.stderr or п.stdout)[-300:]}


def main():
    до, після, тека = sys.argv[1:4]
    проходів = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    тека = Path(тека)
    запити = {"до": промпт(до), "після": промпт(після)}
    запити = {к: в if isinstance(в, str) else json.dumps(в, ensure_ascii=False) for к, в in запити.items()}
    справи = []
    лише = [н for н in os.environ.get("КАДРИ", "").split(";") if н]
    for н, (назва, кадр) in enumerate(кадри().items()):
        if лише and назва not in лише:
            continue
        файл = тека / f"{н:02d}.jpg"
        if назва == "портрет сцени":
            файл.write_bytes((СЦЕНА / "portrait.jpg").read_bytes())
        else:
            кадр.save(файл, quality=92)
        справи += [(назва, умова, прохід, файл) for умова in запити for прохід in range(проходів)]
    with ThreadPoolExecutor(6) as пул:
        відповіді = list(пул.map(lambda с: спитати(запити[с[1]], с[3]), справи))
    with open(ТУТ / f"{'повтори' if лише else 'відповіді'}-{МОДЕЛЬ}.jsonl", "w", encoding="utf-8") as вихід:
        for (назва, умова, прохід, _), в in zip(справи, відповіді):
            вихід.write(json.dumps({"кадр": назва, "умова": умова, "прохід": прохід + 1, **в}, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
