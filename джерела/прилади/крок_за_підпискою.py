# -*- coding: utf-8 -*-
"""КРОК «ЗАПИС» ЗА ПІДПИСКОЮ: виклики моделі для черги каталогу через `claude -p` (корінь `Річ-запис-речі`).

Що питати й як читати відповідь, знає ядро (`прийом_запису.крок_картки` і `крок_товару`, `картка_речі.py`). Тут лише
виклики — з фото, з пронумерованими фото й без фото — і те, що кожна вада означає для черги:
  кадр не відкрився, модель не відповіла      збій цієї речі без спроби, наступний запуск бере її знову;
  вичерпано ліміт підписки, вхід відхилено    черга спиняється, записане лишається.

ЗАПУСК (з `джерела/`), лише з дозволу власника на прохід:
  python3 прилади/черга_запису.py --крок крок_за_підпискою [--ліміт 20] [--паралельно 8]
"""
import base64
import io
import json
import os
import subprocess
import tempfile
import urllib.request

from ядро import прийом_запису

МОДЕЛЬ = "claude-haiku-5-5"  # власник 28.11: описує й заповнює картку Haiku за підпискою
СТОРОНА = 1500               # найдовший бік кадру: більший модель однаково зменшує
СТОРОНА_В_ГАЛЕРЕЇ = 1000    # у галереї кадрів багато; на цій стороні спосіб і перевірено
_АГЕНТ = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"


def кадр(адреса, сторона=СТОРОНА):
    """Знімок крамниці → JPEG у base64. Не відкрився чи не є знімком — OSError."""
    from PIL import Image, ImageOps

    запит = urllib.request.Request(адреса, headers={"User-Agent": _АГЕНТ})
    with urllib.request.urlopen(запит, timeout=60) as відповідь:
        знімок = Image.open(io.BytesIO(відповідь.read()))
    знімок = ImageOps.exif_transpose(знімок)
    if "A" in знімок.getbands() or "transparency" in знімок.info:  # прозоре тло крамниця показує білим, а не чорним
        знімок = знімок.convert("RGBA")
        знімок = Image.alpha_composite(Image.new("RGBA", знімок.size, "white"), знімок)
    знімок = знімок.convert("RGB")
    знімок.thumbnail((сторона, сторона))
    буфер = io.BytesIO()
    знімок.save(буфер, "JPEG", quality=90)
    return base64.b64encode(буфер.getvalue()).decode()


def _спитати(вміст):
    """Один виклик `claude -p` → текст відповіді."""
    репліка = json.dumps({"type": "user", "message": {"role": "user", "content": вміст}}) + "\n"
    try:
        # Порожня тека: інакше модель дістала б ще й правила репозиторію.
        with tempfile.TemporaryDirectory() as тека:
            вихід = subprocess.run(
                ["claude", "-p", "--model", МОДЕЛЬ, "--tools", "", "--strict-mcp-config", "--no-session-persistence",
                 "--system-prompt", "", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"],
                input=репліка, capture_output=True, text=True, timeout=600, cwd=тека, check=False,
                env={**os.environ, "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"})
    except subprocess.TimeoutExpired as збій:
        raise TimeoutError("модель не відповіла за 10 хвилин") from збій
    return відповідь_моделі(вихід.stdout, вихід.stderr)


def відповідь_моделі(потік, помилки=""):
    """Рядки `stream-json` → текст відповіді. Ліміт чи відмова входу — `КрокСпинився`, інший збій — OSError."""
    підсумок, ліміт = None, False
    for рядок in потік.splitlines():
        if not рядок.startswith("{"):
            continue
        подія = json.loads(рядок)
        if подія.get("type") == "rate_limit_event":
            ліміт = (подія.get("rate_limit_info") or {}).get("status") == "rejected"
        elif подія.get("type") == "result":
            підсумок = подія
    if підсумок is not None and not підсумок.get("is_error"):
        return підсумок["result"]
    текст = str((підсумок or {}).get("result") or помилки or потік)[-300:]
    if ліміт or (підсумок or {}).get("api_error_status") in (401, 403, 429):
        raise прийом_запису.КрокСпинився(текст)
    raise OSError(f"модель не відповіла: {текст}")


def _знімок(адреса, сторона):
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": кадр(адреса, сторона)}}


def подивитись(запит, кадри):
    """Виклик із фото: кадри йдуть у порядку крамниці, запит — після них."""
    return _спитати([*(_знімок(а, СТОРОНА) for а in кадри), {"type": "text", "text": запит}])


def подивитись_галерею(запит, кадри):
    """Те саме, а перед кожним кадром — його номер: за ним модель каже, котрий кадр якого кольору."""
    вміст = [блок for н, а in enumerate(кадри, 1)
             for блок in ({"type": "text", "text": f"Photo {н}:"}, _знімок(а, СТОРОНА_В_ГАЛЕРЕЇ))]
    return _спитати([*вміст, {"type": "text", "text": запит}])


def запитати(запит):
    """Виклик без фото."""
    return _спитати([{"type": "text", "text": запит}])


крок = прийом_запису.крок_картки(подивитись, запитати)
крок_товару = прийом_запису.крок_товару(подивитись_галерею, подивитись, запитати)
