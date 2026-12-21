"""Відповіді на ознаки тих самих способів (`../усі-кадри/`) для речей із речі.json; кадри беруться з крамниці в /tmp.

    python3 читати.py   # виклики за підпискою -> відповіді/<ід>.json; готові пропускає
"""
import hashlib, json, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ.parent / "усі-кадри"))
import усі_кадри as У  # noqa: E402

КЕШ = Path("/tmp/без-судді-фото")


def кадр(адреса):
    """Кадр крамниці, зменшений до 1000 px, як у кеші проби; None — не відкрився."""
    файл = КЕШ / (hashlib.md5(адреса.encode()).hexdigest() + ".jpg")
    if not файл.exists():
        сире = файл.with_suffix(".raw")
        subprocess.run(["curl", "-sfL", "--max-time", "40", "-o", str(сире), "--", адреса], check=False)
        try:
            знімок = У.П.Image.open(сире).convert("RGB")
        except OSError:
            return None
        знімок.thumbnail((1000, 1000))
        знімок.save(файл, "JPEG", quality=92)
    return файл


def готові():
    """Речі, у яких відкрився хоч один кадр; `кадри` — файли."""
    КЕШ.mkdir(exist_ok=True)
    речі = json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
    with ThreadPoolExecutor(12) as п:
        файли = list(п.map(lambda р: [ф for ф in map(кадр, р["кадри"]) if ф], речі))
    return [{**р, "кадри": ф, "архів": р["код"]} for р, ф in zip(речі, файли) if ф]


if __name__ == "__main__":
    т = time.time()
    речі = готові()
    print(len(речі), "речей із кадрами", round(time.time() - т), "с", flush=True)
    У.ТУТ, У.КОЛІР = ТУТ, Path("/")
    первинне = У.фото
    У.фото = lambda р: первинне({**р, "кадри": [str(ф) for ф in р["кадри"]]})
    with ThreadPoolExecutor(12) as п:
        list(п.map(У.один, речі))
    print(round(time.time() - т), "с")
