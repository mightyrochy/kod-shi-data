"""Проба повноти складання (ЗНАХІДКА 07.12 до вади 1 прогону пачки 07.12; «так» диспетчера 07.12 05:05 UTC).

Записаний запит складання руки 1 ж3_мороз_зміна_з_чату (прогін пачки 07.12, `seed3_06`) — чотири варіанти правил по
два виклики Sonnet через `claude -p` за підпискою, тим самим викликом і системним рядком, що стенд (`рв6_стенд.js`,
`клодомCLI`). Лічить у кожному образі речі, види й доповнення.
  (0) як є;
  (1) без «Keep the JSON compact.»;
  (2) образ — усе, що вона вдягає: одяг, взуття й аксесуари (як у руці 3), без «must be complete on its own» і
      «the complete catalogue items above»;
  (3) правила складання 05.12 з `kind_limits` — лише щоб розділити причину (правила й рядки пулу), у продукт не йде.
Запуск: python3 проба.py <записаний seed3_06> <тека виходу> [повторів]"""
import json, os, subprocess, sys, tempfile, time
from collections import Counter
from pathlib import Path

ЗАПИС, ВИХІД = Path(sys.argv[1]), Path(sys.argv[2])
ПОВТОРІВ = int(sys.argv[3]) if len(sys.argv) > 3 else 2
СИСТЕМНИЙ = ('You are the model behind a mobile styling app. The user message is the application prompt, verbatim. '
             'Do exactly what it asks and output only the answer it asks for: raw JSON with no code fence when it asks '
             'for JSON, plain prose when it asks for prose. No preamble, no commentary, no tools, no questions back.')
ПРАВИЛА_0512 = [
    "Use only admitted pool items by exact n. Pool admission says nothing about shop availability.",
    "Return outfits_wanted distinct outfits: one per named pole and the requested free ideas. Do not duplicate a missing pole. Use one of each allowed kind; base: dress, set, or top and bottom.",
    "If supported, add a layer, jewellery, belt, scarf or hat. Aim for 5–7 items, 4–6 with a dress. Use each catalogue item in at most two outfits; her own items are exempt.",
    "Check every item against her day; when a condition is unknown, prefer options that work either way. Fit requires a try-on, regardless of size or garment measurements.",
    "Report unavailable needed kinds in needed. For intentional palette or condition departures, give item n and why in deliberate.",
]
ЛІМІТИ_0512 = {в: 1 for в in ("top", "bottom", "dress", "set", "outerwear", "shoes", "bag", "belt", "headwear", "scarf",
                              "jewelry", "earrings", "beads", "necklace", "bracelet", "ring", "brooch", "hair")}


def замінити(правила, старе, нове):
    знайдено = [i for i, р in enumerate(правила) if старе in р]
    assert len(знайдено) == 1, старе
    правила[знайдено[0]] = правила[знайдено[0]].replace(старе, нове)


def варіанти(тіло):
    вих = {"0_як_є": тіло}
    т = json.loads(json.dumps(тіло)); замінити(т["task"]["rules"], "Keep the JSON compact. ", ""); вих["1_без_compact"] = т
    т = json.loads(json.dumps(тіло))
    замінити(т["task"]["rules"], "Each outfit must be complete on its own.",
             "Each outfit is everything she wears that day: garments, shoes and accessories.")
    замінити(т["task"]["rules"], ", in addition to the complete catalogue items above.", ".")
    вих["2_образ_увесь"] = т
    т = json.loads(json.dumps(тіло))
    т["task"]["rules"] = ПРАВИЛА_0512 + т["task"]["rules"][6:]
    т["kind_limits"] = ЛІМІТИ_0512
    вих["3_правила_0512"] = т
    return вих


def виклик(текст):
    рядок = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": текст}]}}) + "\n"
    with tempfile.TemporaryDirectory() as тека:
        почато = time.time()
        п = subprocess.run(["claude", "-p", "--model", "sonnet", "--tools", "", "--strict-mcp-config",
                            "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json",
                            "--verbose", "--system-prompt", СИСТЕМНИЙ], input=рядок, capture_output=True, text=True,
                           cwd=тека, timeout=600, env={**os.environ, "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"})
    підсумок = None
    for л in п.stdout.splitlines():
        try:
            о = json.loads(л)
        except ValueError:
            continue
        if о.get("type") == "result":
            підсумок = о
    return підсумок, round(time.time() - почато, 1), п.returncode, п.stderr[-400:]


def лічба(тіло, текст):
    ki = тіло["pool"]["cols"].index("kind")
    вид = {р[0]: р[ki] for р in тіло["pool"]["rows"]}
    k = текст.index("{")
    відп = json.JSONDecoder().raw_decode(текст[k:])[0]
    образи = []
    for о in відп["outfits"]:
        образи.append({"id": о.get("id"), "речей": len(о["items"]), "види": [вид.get(н, "?") for н in о["items"]],
                       "доповнення": [д.get("kind") for д in о.get("additions") or ()]})
    return образи


def main():
    t = ЗАПИС.read_text(encoding="utf-8")
    тіло = json.loads(t[t.index('{"version"'):t.index("── ВІДПОВІДЬ")].strip())
    ВИХІД.mkdir(parents=True, exist_ok=True)
    зведення = {}
    for назва, варіант in варіанти(тіло).items():
        (ВИХІД / f"правила_{назва}.json").write_text(
            json.dumps({"rules": варіант["task"]["rules"], **({"kind_limits": варіант["kind_limits"]} if "kind_limits" in варіант else {})},
                       ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        for повтор in range(1, ПОВТОРІВ + 1):
            підсумок, секунд, rc, помилки = виклик(json.dumps(варіант, ensure_ascii=False, separators=(",", ":")))
            текст = (підсумок or {}).get("result") or ""
            (ВИХІД / f"відповідь_{назва}_{повтор}.json").write_text(json.dumps(
                {"секунд": секунд, "rc": rc, "subtype": (підсумок or {}).get("subtype"), "usage": (підсумок or {}).get("usage"),
                 "stderr": помилки if not підсумок else "", "текст": текст}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            try:
                образи = лічба(тіло, текст)
            except Exception as е:
                образи = {"збій_розбору": repr(е)[:200]}
            зведення[f"{назва}_{повтор}"] = образи
            print(назва, повтор, секунд, "с", json.dumps(
                [(о["речей"], len(о["доповнення"])) for о in образи] if isinstance(образи, list) else образи, ensure_ascii=False), flush=True)
    (ВИХІД / "зведення.json").write_text(json.dumps(зведення, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
