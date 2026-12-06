"""Аркуші вибірки для огляду очима (наряд `Суд-наново`, «Результат», п.1: вибірку — очима): на сцену — PNG,
рядок — образ: фото кожної речі (перший кадр запису, що віддався), під ним місце й те, що про річ каже запис,
праворуч — вади тем.

    python3 -I аудит/проби/образи-навмання/скрипти/показати.py <вибірка.json> <міряння.json> <тека> \
        [--скільки 8] [--тема <назва>]

З `--тема` на сцену — порівну образів із вадою цієї теми й без неї (так видно й хибну ваду, і пропущену); без неї —
перші за ід. Порядок — за жеребом ключа образу (`сцени_дня.ключі`), однаковим між запусками. Вибірка — і `скласти.py`,
і записані образи прогону (`аудит/проби/суд-наново-0612/образи.json`). Фото — curl, як `аудит/проби/огляд_крамниць.py`
(кеш /tmp/фото-навмання), PIL."""
import io
import json
import subprocess
import sys
from hashlib import blake2s
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import сцени_дня as сд  # noqa: E402

КЕШ = Path("/tmp/фото-навмання")
ШРИФТ = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
ФОТО = (170, 225)
РЯДКІВ = 9
ПІДПИС = РЯДКІВ * 13
ВАДИ = 560
ПОЛЯ = ("kind", "colour", "material", "fiber", "warmth", "dressiness", "length", "print", "metal_tone", "shine")


def _фото(url):
    """Кадр речі з кешу чи мережі; не вдалося — None."""
    КЕШ.mkdir(exist_ok=True)
    файл = КЕШ / blake2s(url.encode(), digest_size=10).hexdigest()
    if not файл.exists():
        вихід = subprocess.run(["curl", "-sfL", "--max-time", "20", "-o", str(файл), url], check=False)
        if вихід.returncode:
            print("фото не взято:", url, "curl", вихід.returncode, file=sys.stderr)
            return None
    try:
        return Image.open(io.BytesIO(файл.read_bytes())).convert("RGB")
    except OSError as помилка:
        print("фото не прочитано:", url, помилка, file=sys.stderr)
        return None


def _значення(річ, поле):
    """Значення поля запису коротко: відтінки кольору з частками, волокна — перше."""
    в = getattr(річ.код.get(поле), "значення", None)
    if поле == "colour" and isinstance(в, (list, tuple)):
        return "/".join(f"{д.get('shade')}{round(д.get('share', 0) * 100)}" for д in в[:2])
    if поле == "fiber" and isinstance(в, (list, tuple)) and в:
        return f"{в[0].get('fiber')}{в[0].get('share')}"
    if поле == "print" and isinstance(в, (list, tuple)):
        return "+".join(str(д.get("motif")) for д in в) or "none"
    return в if в not in (None, "none", "невідомо") else None


def _підпис(місце, річ, шрифт):
    """Рядки під фото: місце й ід, далі по полю запису на рядок, обрізані до ширини кадру."""
    рядки = [f"{місце} · {річ.ід}", *(f"{п}={в}" for п in ПОЛЯ if (в := _значення(річ, п)) is not None)]
    вих = []
    for рядок in рядки[:РЯДКІВ]:
        while шрифт.getlength(рядок) > ФОТО[0] and len(рядок) > 4:
            рядок = рядок[:-2] + "…"
        вих.append(рядок)
    return вих


def _перенос(текст, ширина):
    """Рядок → рядки не довші за `ширина` знаків, по словах."""
    рядки, рядок = [], ""
    for слово in текст.split():
        if len(рядок) + len(слово) + 1 > ширина:
            рядки.append(рядок)
            рядок = ""
        рядок = f"{рядок} {слово}".strip()
    return [*рядки, рядок]


def аркуш(назва, шапка, образи, судження, каталог, шлях):
    """PNG сцени: шапка дня й рядок на образ."""
    шрифт, малий = ImageFont.truetype(ШРИФТ, 15), ImageFont.truetype(ШРИФТ, 11)
    речей = max(len(о["речі"]) for о in образи)
    висота_рядка = ФОТО[1] + ПІДПИС + 34
    полотно = Image.new("RGB", (речей * (ФОТО[0] + 8) + ВАДИ + 24, 60 + висота_рядка * len(образи)), "white")
    м = ImageDraw.Draw(полотно)
    м.text((12, 10), f"{назва} · {json.dumps(шапка['день'], ensure_ascii=False)[:180]}", fill="black", font=шрифт)
    for к, о in enumerate(образи):
        у = 44 + к * висота_рядка
        м.text((12, у), f"{о['ключ']} · {о.get('основа') or о.get('вид', '')}", fill="#444", font=малий)
        for і, ід in enumerate(о["речі"]):
            річ, х = каталог[ід], 12 + і * (ФОТО[0] + 8)
            кадр = next((к for url in (річ.фото or ())[:3] if (к := _фото(url)) is not None), None)
            if кадр is not None:
                кадр.thumbnail(ФОТО)
                полотно.paste(кадр, (х, у + 16))
            else:
                м.rectangle((х, у + 16, х + ФОТО[0], у + 16 + ФОТО[1]), fill="#ddd")
                м.text((х + 8, у + 30), "нема фото", fill="black", font=малий)
            for р, текст in enumerate(_підпис((о.get("місця") or [None] * len(о["речі"]))[і] or річ.слот, річ, малий)):
                м.text((х, у + 20 + ФОТО[1] + р * 13), текст, fill="black", font=малий)
        х, р = 12 + речей * (ФОТО[0] + 8) + 8, 0
        for тема, вв in судження.get(о["ключ"], {}).items():
            for в in вв:
                for рядок in _перенос(f"{тема}: {в['правило']} ({в['сила']}) — {в['суть']}", 80):
                    м.text((х, у + 16 + р * 14), рядок, fill="#a00", font=малий)
                    р += 1
        if not р:
            м.text((х, у + 16), "вад не названо", fill="#070", font=малий)
    полотно.save(шлях)


def головна(аргументи):
    """Аркуш на кожну сцену вибірки в теку."""
    шлях_вибірки, шлях_міряння, тека, *решта = аргументи
    ключі = dict(zip(решта[::2], решта[1::2]))
    скільки, тема = int(ключі.get("--скільки", 8)), ключі.get("--тема")
    вибірка = json.loads(Path(шлях_вибірки).read_text(encoding="utf-8"))
    судження = json.loads(Path(шлях_міряння).read_text(encoding="utf-8"))["образи"]
    каталог = сд.речі_каталогу()
    вибірка["образи"] = [dict(о, ключ=к) for к, о in zip(сд.ключі(вибірка["образи"]), вибірка["образи"])]
    Path(тека).mkdir(parents=True, exist_ok=True)
    for назва in сд.СЦЕНИ:
        образи = sorted((о for о in вибірка["образи"] if о["сцена"] == назва and о["ключ"] in судження),
                        key=lambda о: blake2s(о["ключ"].encode(), digest_size=8).digest())
        if тема:
            з = [о for о in образи if судження[о["ключ"]].get(тема)]
            без = [о for о in образи if not судження[о["ключ"]].get(тема)]
            образи = з[:скільки // 2] + без[:скільки - min(len(з), скільки // 2)]
        образи = образи[:скільки]
        if образи:
            шапка = next(iter(вибірка.get("сцени", {}).get(назва, {}).values()), {"день": "записаний прогін"})
            аркуш(назва, шапка, образи, судження, каталог, Path(тека) / f"{назва}.png")
            print(Path(тека) / f"{назва}.png", len(образи), file=sys.stderr)


if __name__ == "__main__":
    головна(sys.argv[1:])
