"""Код речі для доказу #6473: модель без фото читає опис і таблицю осей місця речі; кожна клітинка — значення і
дослівні слова опису, на яких воно стоїть. Чи є ці слова в описі, перевіряє код (`цитата_є`).

    python3 код.py <тека відповідей опису> <модель опису> <тека відповідей коду> <мітка> [модель перекладу]

Відповіді — `<тека відповідей коду>/<ід>_<модель опису>_<мітка>.json`; готові пропускає.
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path.insert(0, str(ТУТ))
from таблиця import таблиця  # noqa: E402

ЗАПИТ = ("You get a description of one clothing item, written by a model that looked at the shop's photos. "
         "Fill the table below from the description only. Return JSON {field: [value, quote]}: the quote is the "
         "exact words of the description that the value stands on, copied without change. Give one value from the "
         "field's list. If the description does not tell, the value is \"unknown\" and the quote is empty. If its "
         "words fall between two neighbouring values, or it names both, the value is a list of the two. What the "
         "description itself marks as a guess about something it could not see is \"unknown\".\n\nTable:\n")


def чистий(т):
    return re.sub(r"[\s*_]+", " ", т).strip().lower()


def цитата_є(цитата, опис):
    """Слова клітинки стоять в описі дослівно (пробіли, регістр і зірочки розмітки не важать)."""
    return bool(цитата) and чистий(цитата) in чистий(опис)


def виклик(з):
    річ, опис, вихід, модель = з
    if вихід.exists():
        return вихід
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": [
        {"type": "text", "text": "Description:\n" + опис}]}}, ensure_ascii=False) + "\n"
    r = subprocess.run(["claude", "-p", "--model", модель, "--effort", "high", "--tools", "", "--strict-mcp-config",
                        "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json",
                        "--verbose", "--system-prompt",
                        ЗАПИТ + json.dumps(таблиця(річ["місце"]), ensure_ascii=False, indent=0)],
                       input=вхід, capture_output=True, text=True, timeout=900, cwd=str(вихід.parent),
                       env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for рядок in r.stdout.splitlines():
        try:
            о = json.loads(рядок)
        except ValueError:
            continue
        if о.get("type") == "result" and not о.get("is_error"):
            м = re.search(r"\{.*\}", о["result"], re.S)
            try:
                код = json.loads(м.group(0))
            except (ValueError, AttributeError):
                код = {"_сире": о["result"]}
            вихід.write_text(json.dumps({"id": річ["id"], "код": код, "cost": о.get("total_cost_usd"),
                                         "modelUsage": о.get("modelUsage")}, ensure_ascii=False, indent=1),
                             encoding="utf-8")
            return вихід
    print("ЗБІЙ", річ["id"], r.stdout[-300:], r.stderr[-200:])


if __name__ == "__main__":
    описи, модель, коди, мітка = sys.argv[1:5]
    перекладач = sys.argv[5] if len(sys.argv) > 5 else "haiku"
    речі = json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))
    Path(коди).mkdir(parents=True, exist_ok=True)
    завдання = []
    for р in речі:
        ід = р["id"].split("@")[0]
        опис = json.loads((Path(описи) / f"{ід}_{модель}.json").read_text(encoding="utf-8"))["опис"]
        завдання.append((р, опис, Path(коди) / f"{ід}_{модель}_{мітка}.json", перекладач))
    with ThreadPoolExecutor(4) as п:
        for ш in п.map(виклик, завдання):
            print(ш)
