# -*- coding: utf-8 -*-
"""ВИКЛИК МОДЕЛІ ЗА ПІДПИСКОЮ (`claude -p`) для приладів каталогу: знімок крамниці, один запит, його відповідь.

Що означає вада:
  OSError, TimeoutError            кадр не відкрився, модель не відповіла: наступний запуск спитає ще раз;
  `прийом_запису.КрокСпинився`     вичерпано ліміт підписки чи відхилено вхід: далі питати нема сенсу.
"""
import base64
import io
import json
import os
import subprocess
import tempfile
import urllib.request

from ядро.прийом_запису import КрокСпинився

МОДЕЛЬ = "claude-haiku-5-5"  # власник 28.11: фото каталогу читає Haiku за підпискою
_АГЕНТ = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"


def кадр(адреса, сторона):
    """Знімок крамниці → блок запиту (JPEG, найдовший бік `сторона`). Не відкрився чи не є знімком — OSError."""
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
    дані = base64.b64encode(буфер.getvalue()).decode()
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": дані}}


def спитати(вміст):
    """Один виклик: блоки запиту (текст і знімки в порядку показу) → текст відповіді."""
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
    return відповідь(вихід.stdout, вихід.stderr)


def відповідь(потік, помилки=""):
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
        raise КрокСпинився(текст)
    raise OSError(f"модель не відповіла: {текст}")
