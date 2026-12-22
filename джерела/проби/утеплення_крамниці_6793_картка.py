"""Жива проба #6793: записаний запит картки (прогін 21.12, ж7_мороз, рука 2, VIDPOVIDI/обмін/00018.json) тричі без
факту про штани й тричі з ним — тією самою моделлю (`claude -p --model sonnet`, підписка) і тим самим транспортом, що
й стенд прогону (`аудит/проби/рв6_стенд.js`). Різниця між варіантами — лише `insulation` штанів (f4), той, що дає код
із слова крамниці (`тести/тест_факт_крамниці.py`).

    python3 проби/утеплення_крамниці_6793_картка.py
"""
import base64
import copy
import json
import subprocess
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

ДАНІ = Path(__file__).parent / "дані"
СИСТЕМНИЙ = ("You are the model behind a mobile styling app. The user message is the application prompt, verbatim. Do "
             "exactly what it asks and output only the answer it asks for: raw JSON with no code fence when it asks for "
             "JSON, plain prose when it asks for prose. No preamble, no commentary, no tools, no questions back.")


def кадр(url):
    адреса = urllib.parse.quote(url, safe=":/?=&%#")
    with urllib.request.urlopen(urllib.request.Request(адреса, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as в:
        тип, байти = в.headers.get_content_type(), в.read()
    return {"type": "image", "source": {"type": "base64", "media_type": тип, "data": base64.b64encode(байти).decode()}}


def виклик(блоки, тека):
    рядок = json.dumps({"type": "user", "message": {"role": "user", "content": блоки}}, ensure_ascii=False) + "\n"
    вивід = subprocess.run(
        ["claude", "-p", "--model", "sonnet", "--tools", "", "--strict-mcp-config", "--no-session-persistence",
         "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--system-prompt", СИСТЕМНИЙ],
        input=рядок, capture_output=True, text=True, cwd=тека, timeout=600, check=True).stdout
    події = [json.loads(л) for л in вивід.splitlines() if л.strip()]
    підсумок = next(п for п in події if п.get("type") == "result")
    if підсумок.get("is_error") or підсумок.get("subtype") != "success":
        raise RuntimeError(str(підсумок.get("result"))[:400])
    return підсумок["result"], sorted(підсумок.get("modelUsage") or ())


def main():
    запит = json.loads((ДАНІ / "утеплення_крамниці_6793_запит.json").read_text(encoding="utf-8"))["запит"]
    блоки = [кадр(б["source"]["url"]) if б["type"] == "image" else б for б in запит["messages"][0]["content"]]
    тіло = json.loads(блоки[-1]["text"])
    with tempfile.TemporaryDirectory() as тека, \
            open(ДАНІ / "утеплення_крамниці_6793_картка.jsonl", "w", encoding="utf-8") as файл:
        for номер in (1, 2, 3):
            for факт in (False, True):
                свіже = copy.deepcopy(тіло)
                if факт:
                    свіже["facts"]["f4"]["insulation"] = {"filling": "фліс"}
                відповідь, моделі = виклик([*блоки[:-1], {"type": "text", "text": json.dumps(свіже, ensure_ascii=False)}],
                                          тека)
                файл.write(json.dumps({"факт": факт, "номер": номер, "моделі": моделі, "відповідь": відповідь},
                                      ensure_ascii=False) + "\n")
                файл.flush()
                print(факт, номер, моделі, len(відповідь))


if __name__ == "__main__":
    main()
