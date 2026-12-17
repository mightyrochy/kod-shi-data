"""Слова запису → код для `stride_room` і `hold_security` (#6058, запит #5652; паспорт `Річ-запис-речі`, п.7). Ці поля
були вільними реченнями, тепер мають перелік. Мала модель (Haiku, `claude -p` за підпискою) читає лише речення й
перелік поля, без фото й опису, двічі. Пишеться <тека>/читання.json {поле: {речення: [перше, друге]}}.

З `джерела/`: python3 ../аудит/проби/запис-речі-з-описів/крок-і-фіксація/прочитати.py <тека>"""
import gzip
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, os.getcwd())
from ядро import запис  # noqa: E402
from ядро.записи_речей import записи  # noqa: E402

ПОЛЯ = ("stride_room", "hold_security")
ПАЧКА = 80


def речення(поле):
    """Речення поля з верхнього коду, його слів і з кожної частини комплекту (`код.parts`)."""
    вихід = set()
    for р in записи().values():
        частини = р["код"].get("parts") if isinstance(р["код"].get("parts"), list) else []
        слово = ((р.get("слова") or {}).get("code") or {}).get(поле)
        for x in (р["код"].get(поле), слово, *(ч.get(поле) for ч in частини if isinstance(ч, dict))):
            if isinstance(x, str) and x not in ("невідомо", "none", *запис.ПОЛЯ[поле]["значення"]["коди"]):
                вихід.add(x)
    return sorted(вихід)


def системний(поле):
    сп = запис.ПОЛЯ[поле]["значення"]
    return ("You assign a code to short notes about clothing items. Field: " + запис.ПОЛЯ[поле]["означення"]
            + " Codes: " + json.dumps(сп["межі"]) + ' When the note names what holds or frees the item, give that code '
            'even if the item is of another kind. Use "none" only when the note says nothing can hold or limit it, '
            '"unknown" when the note does not let you tell. Return only JSON {<number>: <code>}.')


def виклик(завдання):
    поле, пачка = завдання
    текст = json.dumps({str(н): р for н, р in enumerate(пачка)}, ensure_ascii=False)
    вхід = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": текст}]}},
                      ensure_ascii=False) + "\n"
    п = subprocess.run(["/opt/node22/bin/claude", "-p", "--model", "haiku", "--effort", "low", "--tools", "",
                        "--strict-mcp-config", "--no-session-persistence", "--input-format", "stream-json",
                        "--output-format", "stream-json", "--verbose", "--system-prompt", системний(поле)],
                       input=вхід, capture_output=True, text=True, timeout=600, cwd="/tmp",
                       env=dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1"))
    for л in п.stdout.splitlines():
        try:
            о = json.loads(л)
        except ValueError:
            continue
        if о.get("type") == "result":
            текст = о.get("result") or ""
            try:
                відповідь = json.loads(текст[текст.index("{"):текст.rindex("}") + 1])
            except ValueError:
                return поле, пачка, {}
            return поле, пачка, відповідь
    return поле, пачка, {}


def main(тека, лише_незгодні=None, *прочитані):
    """`лише_незгодні` — файл попереднього читання: наново читаються лише речення, де два читання розійшлись.
    `прочитані` — файли готових читань: речення, що вже є в них, не читаються (частини комплектів дочитано так)."""
    тека = Path(тека)
    тека.mkdir(parents=True, exist_ok=True)
    було = json.loads(Path(лише_незгодні).read_text(encoding="utf-8")) if лише_незгодні else None
    вже = [json.loads(gzip.open(ф, "rt", encoding="utf-8").read() if ф.endswith(".gz") else Path(ф).read_text(
        encoding="utf-8")) for ф in прочитані]
    def треба(поле):
        return [р for р in речення(поле) if (було is None or len(set(map(str, було[поле].get(р, [None, 1])))) > 1)
                and not any(р in в.get(поле, {}) for в in вже)]
    завдання = [(поле, р[н:н + ПАЧКА]) for поле in ПОЛЯ for р in [треба(поле)] for н in range(0, len(р), ПАЧКА)]
    вихід = {поле: {} for поле in ПОЛЯ}
    for _ in range(2):
        with ThreadPoolExecutor(8) as пул:
            for поле, пачка, відповідь in пул.map(виклик, завдання):
                for н, р in enumerate(пачка):
                    вихід[поле].setdefault(р, []).append(відповідь.get(str(н)))
    (тека / "читання.json").write_text(json.dumps(вихід, ensure_ascii=False), encoding="utf-8")
    print({поле: len(в) for поле, в in вихід.items()}, len(завдання), "пачок двічі")


if __name__ == "__main__":
    main(*sys.argv[1:])
