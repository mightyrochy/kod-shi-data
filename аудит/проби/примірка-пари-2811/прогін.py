#!/usr/bin/env python3
"""Записує пари «її фото — кадр примірки» через міст продукту (наряд Примірка-пари-через-міст).
Запит — той самий, що шле сайт (`джерела/показ/приміряння.js`, `міст.js`): messages=[user:[її фото base64, промпт]],
промпт — `джерела/приміряння.py` (режим «за описом»: речей з фото нема, речі йдуть словами). Токен підставляє проксі.
Запуск з кореня репозиторію: python3 -I аудит/проби/примірка-пари-2811/прогін.py [--сухо]
Без повторів: будь-яка відповідь, крім 200, записується й іде далі лише для 4xx/5xx, крім 401/403 — тоді стоп."""
import base64, json, subprocess, sys, time
from pathlib import Path
корінь = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(корінь / "джерела"))
import приміряння as П  # noqa: E402
ТЕКА = Path(__file__).resolve().parent
НАБІР = корінь / "аудит/проби/набір-фото-жінок"
МІСТ = "https://lyusterko-mist.mighty-rochy.workers.dev/"
G, O = "gemini-nano-banana-2.1", "gpt-image-2.6-sunburst"
def сукня(колір, hex_, крій, довж, **е):
    return dict({"слот": "сукня", "назва": "сукня", "код_кольору": колір, "hex": hex_, "крій": крій,
                 "довжина_рівень": довж, "матеріал": None, "деталі": None, "власна": False}, **е)
КОЛІР = {"ж1": сукня("burgundy", "#6d1a2e", "a-line", "коліно"), "ж2": сукня("navy", "#1f2a4d", "a-line", "коліно"),
         "ж3": сукня("mustard", "#c8a028", "a-line", "коліно"), "ж4": сукня("pine_green", "#1f4d3a", "a-line", "коліно"),
         "ж7": сукня("lilac", "#b9a2d1", "a-line", "коліно"), "ж8": сукня("coral", "#e8725c", "a-line", "коліно")}
КРІЙ = {"ж1": сукня("black", "#1a1a1a", "bodycon", "коліно"), "ж2": сукня("cream", "#efe6d2", "wrap", "литка"),
        "ж3": сукня("graphite", "#3b3f46", "sheath", "коліно"), "ж4": сукня("camel", "#b48a5a", "oversized", "литка"),
        "ж7": сукня("beige", "#d8c3a5", "shift", "коліно"), "ж8": сукня("grey", "#8a8d91", "pleated", "максі")}
МАКІЯЖ = {"рівень": "помітний", "губи": "#a8324a"}
# (жінка, вид, макіяж, модель)
ПЛАН = [("ж1", "колір", None, G), ("ж1", "крій", МАКІЯЖ, O), ("ж2", "колір", МАКІЯЖ, O), ("ж2", "крій", None, G),
        ("ж3", "колір", None, O), ("ж3", "крій", МАКІЯЖ, G), ("ж4", "колір", МАКІЯЖ, G), ("ж4", "крій", None, O),
        ("ж7", "колір", МАКІЯЖ, G), ("ж8", "крій", None, O)]
def головні(текст):
    р = {}
    for л in текст.splitlines()[1:]:
        if ":" in л:
            к, в = л.split(":", 1); к = к.strip().lower()
            if к.startswith("x-") or к in ("retry-after", "content-type"): р[к] = в.strip()
    return р
def виклик(тіло):
    п = subprocess.run(["curl", "-s", "-m", "600", "-D", "-", "-X", "POST", "-H", "Origin: https://mightyrochy.github.io",
                        "-H", "Content-Type: application/json", "--data-binary", "@-", МІСТ],
                       input=json.dumps(тіло).encode(), capture_output=True)
    сиро = п.stdout
    розд = сиро.rfind(b"\r\n\r\n")
    гол, тіло_в = сиро[:розд].decode("utf-8", "replace"), сиро[розд + 4:].decode("utf-8", "replace")
    return int(гол.split()[1]), головні(гол), тіло_в
def головна():
    сухо = "--сухо" in sys.argv
    межа = int(__import__("os").environ.get("LIMIT", "99"))
    for н, (ж, вид, мк, мод) in enumerate(ПЛАН[:межа], 1):
        ід = f"{н:02d}_{ж}_{вид}_{'мк' if мк else 'безмк'}_{'gemini' if мод == G else 'gpt'}"
        там = ТЕКА / ід
        if (там / "метадані.json").exists(): continue
        річ = (КОЛІР if вид == "колір" else КРІЙ)[ж]
        промпт = json.loads(П.приміряння({"з_фото": [], "без_фото": [річ], "макіяж": мк, "як_носити": None}))["промпт"]
        її = (НАБІР / f"{ж}-повний-зріст.jpg").read_bytes()
        тіло = {"model": мод, "max_tokens": 4000, "messages": [{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(її).decode()}},
            {"type": "text", "text": промпт}]}]}
        print(ід, "сухо" if сухо else "виклик", flush=True)
        if сухо: continue
        там.mkdir(exist_ok=True); (там / "її.jpg").write_bytes(її)
        т0 = time.time(); код, гол, текст = виклик(тіло)
        мета = {"номер": н, "модель": мод, "жінка": ж, "вид_примірки": вид, "макіяж": мк, "режим": "за описом",
                "річ": річ, "промпт": промпт, "її_фото": f"аудит/проби/набір-фото-жінок/{ж}-повний-зріст.jpg",
                "статус": код, "секунд": round(time.time() - т0, 1), "заголовки": гол}
        try:
            д = json.loads(текст)
            for б in (д.get("content") or []):
                if isinstance(б, dict) and б.get("type") == "image":
                    джерело = б["source"]; ext = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}.get(джерело.get("media_type"), "bin")
                    (там / f"кадр.{ext}").write_bytes(base64.b64decode(джерело["data"]))
                    мета["кадр"] = f"кадр.{ext}"; мета["кадр_тип"] = джерело.get("media_type")
                    джерело["data"] = f"<{len(джерело['data'])} символів base64 — у файлі {мета['кадр']}>"
            мета["відповідь_сира"] = д
        except Exception as е:
            мета["відповідь_сира_текст"] = текст[:3000]; мета["розбір"] = str(е)
        (там / "метадані.json").write_text(json.dumps(мета, ensure_ascii=False, indent=1))
        print(ід, код, мета["секунд"], "кадр" in мета, flush=True)
        if код in (401, 403): print("СТОП: ", код); sys.exit(2)
головна()
