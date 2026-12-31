"""Виклики черги запису (`черга_таблиці.py`): фото крамниці й модель за підпискою, `claude -p`.

Фото — такі, на яких перевірено запис: сторона до 1000, без рівного порожнього тла довкола; річ на кадрі від цього не меншає.
Одного хоста питаємо не частіше двох разів на секунду; обірване фото беремо ще раз. Правила й питання йдуть системною
частиною: наступний запит читає їх із пам'яті моделі, а не платить удруге. `Лічильник` рахує витрачене й спиняє запис на межі запуску.
"""
import base64
import io
import json
import os
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import quote, urlsplit

МОДЕЛЬ, ЗУСИЛЛЯ = "sonnet", "low"  # ними зроблено проби таблиці (#6704, `ПРОБА.md`, кроки 12–14)
СТОРОНА = 1000
ПАУЗА = 0.5        # секунд між запитами до одного хоста
ДОПУСК = 10        # на скільки піксель тла може відійти від кольору краю
ЗАПАС = 0.015      # смужка тла, яку лишаємо довкола речі
_АГЕНТ = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"
_МЕЖА, _НАСТУПНИЙ = threading.Lock(), defaultdict(float)


class КрокСпинився(Exception):
    """Далі йти нема сенсу: вичерпано ліміт чи відхилено вхід. Записане лишається."""


class ФотоНеВідкрилось(Exception):
    """Крамниця цього фото більше не віддає: річ чекає нових адрес."""


@dataclass
class Лічильник:
    """Витрачене за відповідями самої моделі. Межі запуску: `хвилин` і `тиждень` — частка тижневого ліміту підписки, спільного з
    рештою сесій. На межі `КрокСпинився` настає перед наступним запитом, тож оплачене не губиться."""
    хвилин: float | None = None
    тиждень: float | None = None
    вікно: float | None = None                          # те саме для п'ятигодинного вікна
    межа_доларів: float | None = None                   # витрата самого запуску: тижнева частка спільна з рештою сесій
    запитів: int = 0
    доларів: float = 0.0
    частка: float | None = None
    частка_вікна: float | None = None
    за_гроші: bool = False
    _початок: float = field(default_factory=time.monotonic)
    _замок: object = field(default_factory=threading.Lock)

    def минуло(self):
        return (time.monotonic() - self._початок) / 60

    def додати(self, долари, частка, за_гроші, частка_вікна=None):
        with self._замок:
            self.запитів += 1
            self.доларів += долари
            self.частка = self.частка if частка is None else частка
            self.частка_вікна = self.частка_вікна if частка_вікна is None else частка_вікна
            self.за_гроші |= за_гроші

    def перевірити(self):
        if self.за_гроші:
            raise КрокСпинився("підписку вичерпано, далі запис коштував би грошей")
        if self.хвилин is not None and self.минуло() >= self.хвилин:
            raise КрокСпинився(f"минуло {self.хвилин:g} хв, відведених на запуск")
        if self.межа_доларів is not None and self.доларів >= self.межа_доларів:
            raise КрокСпинився(f"витрачено {self.доларів:.2f} $ за цінником, межа запуску — {self.межа_доларів:g} $")
        if None not in (self.тиждень, self.частка) and self.частка >= self.тиждень:
            raise КрокСпинився(f"тижневого ліміту використано {self.частка:.0%}, межа запуску — {self.тиждень:.0%}")
        if None not in (self.вікно, self.частка_вікна) and self.частка_вікна >= self.вікно:
            raise КрокСпинився(f"п'ятигодинного ліміту використано {self.частка_вікна:.0%}, межа запуску — {self.вікно:.0%}")

    def __str__(self):
        частка = "" if self.частка is None else f"; тижневого ліміту використано {self.частка:.0%}"
        частка += "" if self.частка_вікна is None else f", п'ятигодинного — {self.частка_вікна:.0%}"
        return f"запитів {self.запитів}, {self.доларів:.2f} $ за цінником, {self.минуло():.0f} хв{частка}"


ЛІЧИЛЬНИК = Лічильник()


def _почекати(хост):
    with _МЕЖА:
        коли = max(time.monotonic(), _НАСТУПНИЙ[хост])
        _НАСТУПНИЙ[хост] = коли + ПАУЗА
    time.sleep(max(0, коли - time.monotonic()))


def завантажити(адреса):
    """Знімок крамниці → блок зображення. Крамниця його більше не має — `ФотоНеВідкрилось`; інший збій, і вдруге теж, — OSError."""
    try:
        return _завантажити(адреса)
    except OSError:
        return _завантажити(адреса)


def _завантажити(адреса):
    from PIL import Image

    _почекати(urlsplit(адреса).hostname)
    # Буває кирилиця в назві файла: у запиті вона йде кодом, решта адреси — як є.
    запит = urllib.request.Request(quote(адреса, safe="%/:=&?~#+!$,;'@()*[]"), headers={"User-Agent": _АГЕНТ})
    try:
        with urllib.request.urlopen(запит, timeout=60) as відповідь:
            байти = відповідь.read()
    except urllib.error.HTTPError as збій:
        if збій.code in (404, 410):  # 403 і 429 крамниця дає й тоді, коли на час закрилась: це збій, а не зникле фото
            raise ФотоНеВідкрилось(адреса) from збій
        raise
    return блок(Image.open(io.BytesIO(байти)))


def блок(знімок):
    """Знімок → блок зображення запиту."""
    from PIL import Image, ImageOps

    знімок = ImageOps.exif_transpose(знімок)
    if "A" in знімок.getbands() or "transparency" in знімок.info:  # прозоре тло крамниця показує білим, а не чорним
        знімок = знімок.convert("RGBA")
        знімок = Image.alpha_composite(Image.new("RGBA", знімок.size, "white"), знімок)
    знімок = знімок.convert("RGB")
    знімок.thumbnail((СТОРОНА, СТОРОНА))
    буфер = io.BytesIO()
    без_тла(знімок).save(буфер, "JPEG", quality=90)
    дані = base64.b64encode(буфер.getvalue()).decode()
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": дані}}


def без_тла(знімок):
    """Зняти з країв рівне тло — рядки й стовпці, де нема нічого, крім його кольору. Кадр, рівний увесь, лишається."""
    import numpy as np

    точки = np.asarray(знімок, dtype=np.int16)
    висота, ширина = точки.shape[:2]
    верх, низ = _порожніх(точки), _порожніх(точки[::-1])
    if верх + низ >= висота:
        return знімок
    стовпці = точки[верх:висота - низ].swapaxes(0, 1)
    ліво, право = _порожніх(стовпці), _порожніх(стовпці[::-1])
    if ліво + право >= ширина:
        return знімок
    запас = round(ЗАПАС * max(висота, ширина))
    return знімок.crop((max(0, ліво - запас), max(0, верх - запас),
                        min(ширина, ширина - право + запас), min(висота, висота - низ + запас)))


def _порожніх(смуги):
    """Скільки перших смуг кадру — рівне тло; плавна тінь — теж тло."""
    import numpy as np

    перша = None
    for номер, смуга in enumerate(смуги):
        колір = np.median(смуга, axis=0)
        if перша is None:
            перша = колір
        if (np.abs(смуга - колір).max(axis=1) > ДОПУСК).mean() > 0.002 or np.abs(колір - перша).max() > 3 * ДОПУСК:
            return номер
    return len(смуги)


def спитати(стала, блоки):
    """Один виклик `claude -p` → текст відповіді."""
    ЛІЧИЛЬНИК.перевірити()
    репліка = json.dumps({"type": "user", "message": {"role": "user", "content": блоки}}) + "\n"
    # Порожня тека: інакше модель дістала б ще й правила репозиторію.
    with tempfile.TemporaryDirectory() as тека, tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt") as правила:
        правила.write(стала)
        правила.flush()
        try:
            вихід = subprocess.run(
                ["claude", "-p", "--model", МОДЕЛЬ, "--effort", ЗУСИЛЛЯ, "--tools", "", "--strict-mcp-config",
                 "--no-session-persistence", "--system-prompt-file", правила.name,
                 "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"],
                input=репліка, capture_output=True, text=True, timeout=900, cwd=тека, check=False,
                env={**os.environ, "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "FORCE_PROMPT_CACHING_5M": "1"})
        except subprocess.TimeoutExpired as збій:
            raise TimeoutError("модель не відповіла за 15 хвилин") from збій
    return відповідь_моделі(вихід.stdout, вихід.stderr)


def відповідь_моделі(потік, помилки=""):
    """Рядки `stream-json` → текст відповіді. Ліміт чи відмова входу — `КрокСпинився`, інший збій — OSError."""
    підсумок, ліміт, частка, вікно = None, {}, None, None
    for рядок in потік.splitlines():
        if not рядок.startswith("{"):
            continue
        подія = json.loads(рядок)
        if подія.get("type") == "rate_limit_event":
            ліміт = подія.get("rate_limit_info") or {}
            частка, вікно = (((ліміт.get("unifiedWindows") or {}).get(ім) or {}).get("utilization", було)
                             for ім, було in (("seven_day", частка), ("five_hour", вікно)))
        elif подія.get("type") == "result":
            підсумок = подія
    ЛІЧИЛЬНИК.додати((підсумок or {}).get("total_cost_usd") or 0, частка, bool(ліміт.get("isUsingOverage")), вікно)
    if підсумок is not None and not підсумок.get("is_error"):
        return підсумок["result"]
    текст = str((підсумок or {}).get("result") or помилки or потік)[-300:]
    if ліміт.get("status") == "rejected" or (підсумок or {}).get("api_error_status") in (401, 403, 429):
        знову = ліміт.get("resetsAt")
        коли = f"; ліміт відновиться {datetime.fromtimestamp(знову, timezone.utc):%d.%m %H:%M} UTC" if знову else ""
        raise КрокСпинився(текст + коли)
    raise OSError(f"модель не відповіла: {текст}")
