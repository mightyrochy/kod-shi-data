# -*- coding: utf-8 -*-
"""Клас «документ без коду» і рішення CI про самозлиття документа й коду (ядро, «Документ без коду»).

python3 джерела/прилади/документ_без_коду.py --файли ФАЙЛ   # JSON файлів PR з API чи рядки `git diff --name-status`
python3 джерела/прилади/документ_без_коду.py --коміт SHA    # дифф коміту проти першого батька (історія злитих PR)
python3 джерела/прилади/документ_без_коду.py --самоперевірка
python3 джерела/прилади/документ_без_коду.py --рішення      # CI: відкриті PR → кандидати в $GITHUB_OUTPUT
python3 джерела/прилади/документ_без_коду.py --злити        # CI: кандидати з $KANDYDATY → squash з sha голови

Клас (правило — ядро; точний перелік — тут, і лише тут). PR — «документ», коли КОЖЕН змінений шлях (у
перейменуванні — обидва імені, у видаленні — старе) лежить у дозволеному місці:
  стан      — `аудит/СТАН.md`;
  план      — `аудит/ПЛАН.md`, картина — `аудит/КАРТИНА.md`;
  паспорти  — `аудит/корені/<файл>.md` (паспорти коренів і їхні переліки місць; рішення менеджера 12.11 18:42) і
              `аудит/корені/<корінь>.d/**/*.md` (файли гілок кроку, їх згортає CI; менеджер 15.11) і
              `аудит/корені/історія/<корінь>.md` (кроки, згорнуті з паспорта; наряд «Паспорт-шапка-й-історія»);
  дошка     — `аудит/БЕКЛОГ.md`, `аудит/дошка/**.md`;
  журнал    — `аудит/РІШЕННЯ_ВЛАСНИКА.md` (журнал власника; ядро, «Пам'ять»);
  наряди    — `аудит/наряди/<файл>.md`, крім нарядів, які читає код (`ІМЕНА_КОДУ`);
  передачі  — `аудит/передачі/<файл>.md|.txt`;
  звіт      — `аудит/<тека звітів>/<звіт>/**` (теки звітів — `ТЕКИ_ЗВІТІВ`): дані й скрипти проби — лише в теці
              звіту; файл просто в теці звітів — лише не скрипт, а в `аудит/проби/` — жоден (там скрипти CI, стенди
              обгортки, `живі_сцени.txt`, `живі_порядок.md`); тека чи файл, які код називає явно (`ІМЕНА_КОДУ`), — «ні».
              Теки звітів — ще `айдентика` (тексти й взірці айдентики, скрипт збирання альбому) і
              `дослідження_research` (тексти досліджень; наряд диспетчера 16.11).
Підхоплюване — «ні» в будь-якому класі (`_підхоплюване`): документ не може стати модулем, пакетом чи залежністю, яку
підхопить скрипт, що його CI, хук чи обгортка виконує з `аудит/**` (Python шукає в теці скрипта чи cwd, Node — у
`node_modules` теки модуля й предків). Механіки й що з кожною: частина `node_modules` (Node, будь-яка глибина) і
`__pycache__` (байткод unchecked-hash підміняє джерело сусіда); `__init__.*`, `__main__.*` (пакет, точка входу);
`package.json` («type», «imports», «main» пакета Node); `.pyc .pyo .so .pyd .node .pth` (імпорт без джерела);
простір імен Python — тека з іменем-ідентифікатором одразу під текою запуску (`ТЕКИ_ЗАПУСКУ`; звіряє тест з
`.github/`, `.claude/`, обгорткою й кодом) і `.py`/`.pyw` у ній на будь-якій глибині: `from yaml import x`
виконує `yaml/x.py`, коли пакета `yaml` нема. Регістр і крапки чи пробіли в кінці частини не рятують (Windows
обгортки). `sitecustomize`/`.pth` у теці скрипта Python не читає (вимір 19.11, Python 3.13), а вбудовані модулі Node
(`fs`, `path`, …) `node_modules` не перекриває.
Файл правил — «ні» навіть у дозволеному місці: `ФАЙЛИ_ПЕРЕЛІКУ` (файли правил ролей і адаптерів) і додатки, на які
правила посилаються (`ДОДАТКИ_ПРАВИЛ`: `ПРОДУКТ.md`, `КОД.md`, `МОДЕЛІ.md`, `проби/живі_порядок.md`; звіряє тест).
Паспорт кореня — документ.
Усе інше — «ні», зокрема: решта `аудит/*.md` верхнього рівня, не `.md` у `аудит/корені/`, обгортка й
адаптери `аудит/адаптери/`, усе, що виконують продукт, CI чи хук (`джерела/`, `.github/`, `.claude/`, `index.html`,
`build.txt`, каталог, `zhnyvarka/`, …), будь-яка прихована частина шляху (`.x/`), `AGENTS.md`/`CLAUDE.md`/`GEMINI.md`
на будь-якій глибині (їх підхоплюють сесії), невідомий шлях. `ІМЕНА_КОДУ` звіряє тест з кодом репозиторію
(`тест_документ_без_коду.py`): нове ім'я в коді — тест червоний, доки його не внесено сюди.

Рішення CI: відкритий PR від `mightyrochy` з цього репозиторію в його `main`, не чернетка й не `copilot/…`.
Спільний гейт голови: обов'язкові процеси є, останні запуски кожного процесу `pull_request` і check runs
(`filter=latest`, без витіснених запусків і job-ів самозлиття) завершені з `success` чи `skipped`; останні коміт-статуси
мають `success`. За повним списком файлів (до межі API) документ зливається на зеленій голові (`рішення_pr`).
Для коду без мітки (`_файли_коду`, `_рецензії_коду`) обидва імені кожного файла мають бути поза закритими місцями:
CI, хуками, обгорткою, файлами правил, приладом самозлиття, його тестом і записами API. Достатньо поданої рецензії
Codex чи Copilot саме на SHA голови або 30 хвилин від пізнішої події: старт першого CI на цій голові чи останній вихід
із чернетки. У всіх тредах, початих цими ботами, потрібне GitHub `isResolved` або останній коментар від `mightyrochy`.
Job злиття повторно читає файли, рецензії, треди й останній вихід із чернетки. Час першого CI прив'язано до SHA.

Мітка «злити» зберігає шлях диспетчера (`рішення_мітка`): останню чинну мітку поставив `mightyrochy`, журнал змін
гілки GitHub підтвердив, що тоді на гілці вже був поточний SHA, голова зелена. Новий пуш, відновлення гілки або зміна
бази після мітки робить її застарілою, її знімаємо. Злиття — squash з очікуваним SHA голови, заголовок
«<заголовок PR> (#N)», для коду також тіло PR. Зміна голови (409) чи конфлікт (405) лишають причину в підсумку job.

Код виходу: `--файли`/`--коміт` — 0 «документ», 1 «ні»; 2 — помилка приладу.
"""
import argparse
import datetime
import fnmatch
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

РЕПОЗИТОРІЙ = "mightyrochy/kod-shi-data"
АВТОР = "mightyrochy"
БАЗА = "main"

ПРАВИЛА_БУДЬ_ДЕ = {"AGENTS.md", "CLAUDE.md", "CLAUDE.local.md", "GEMINI.md"}
# Додатки правил: файли, на які правила посилаються як на частину правила.
ДОДАТКИ_ПРАВИЛ = {"аудит/ПРОДУКТ.md", "аудит/КОД.md", "аудит/МОДЕЛІ.md", "аудит/проби/живі_порядок.md"}
ФАЙЛИ_ПЕРЕЛІКУ = {"AGENTS.md": "AGENTS.md", "CLAUDE.md": "CLAUDE.md",
                  "CLAUDE_КЕРУВАННЯ.md": "аудит/адаптери/CLAUDE_КЕРУВАННЯ.md",
                  "ДИСПЕТЧЕР.md": "аудит/ДИСПЕТЧЕР.md", "МЕНЕДЖЕР.md": "аудит/МЕНЕДЖЕР.md",
                  "ВИКОНАВЕЦЬ.md": "аудит/ВИКОНАВЕЦЬ.md", "ПЕРЕВІРКА.md": "аудит/ПЕРЕВІРКА.md",
                  "НОУТБУК.md": "аудит/НОУТБУК.md", "CHATGPT.md": "аудит/CHATGPT.md", "GEMINI.md": "GEMINI.md",
                  "ЧЕРГА.md": "аудит/адаптери/gemini/ЧЕРГА.md"}
ФАЙЛИ_ПРАВИЛ = set(ФАЙЛИ_ПЕРЕЛІКУ.values()) | ДОДАТКИ_ПРАВИЛ
ОКРЕМІ = {
    "аудит/СТАН.md": "стан",
    "аудит/ПЛАН.md": "план",
    "аудит/КАРТИНА.md": "картина",
    "аудит/БЕКЛОГ.md": "дошка",
    "аудит/РІШЕННЯ_ВЛАСНИКА.md": "журнал",
}
# Теки звітів: тека звіту — під ними; у `проби` файли верхнього рівня — код і додатки, тож лише теки.
ТЕКИ_ЗВІТІВ = ("проби", "перевірка", "перевірки", "виміри", "звіти", "витрати", "айдентика", "дослідження_research")
СКРИПТИ = (".py", ".pyw", ".js", ".mjs", ".cjs", ".ts", ".sh", ".bash", ".ps1", ".psm1", ".bat", ".cmd", ".rb",
           ".pl", ".php", ".lua", ".exe", ".dll", ".so", ".jar", ".wasm")
# Теки, з яких CI, хук чи обгортка виконують скрипти (тека скрипта чи `working-directory`): тека-ідентифікатор одразу
# під ними — простір імен Python. Звіряє тест (`ТекиЗапуску`): нова тека запуску з документами — червоний.
ТЕКИ_ЗАПУСКУ = ("аудит/проби",)
# Підхоплюване без джерела: байткод, розширення Python і Node, файли шляхів site.
БЕЗ_ДЖЕРЕЛА = (".pyc", ".pyo", ".so", ".pyd", ".node", ".pth")
ГІЛКИ_НЕ_САМІ = ("copilot/",)
# Імена під дозволеними теками, які код (джерела/, .github/, .claude/, zhnyvarka/, обгортка, скрипти аудит/проби/)
# називає явно поза рядком коментаря — вхід продукту, CI, обгортки чи проби (коментар, що цитує звіт як доказ, —
# не читання). Звіряє тест; глоб — fnmatch.
ІМЕНА_КОДУ = {
    "проби": {
        "Е1-нічний-живий-20261107", "Е2-ремонт-шар", "автоживий-4411f70673afbfb20e780bd4f3764e830c51a582",
        "автоживий-bd628bb29a90637ae18833c92eceb8230bd9b995", "автоживий-проба", "архів", "б1", "жінки", "живий-gemini-підписка-1", "знімки",
        "знімок_входи", "лічба-вхід-суду-з-її-слів", "нічні", "поверхня_212", "пс5_кадри", "фото_сцен",
        "річ-ознаки-прилад-поріг-0711",
        "річ_запис_каталог_2026_10_30",
        # записаний прохід с5 — заглушка моделі тестів нового ядра (`ядро/тести/обвязка.py`, `pyodide_нитка.js`)
        "Живий-через-міст",
        # Фікстури записаного шляху, потрібні прийманню CI.
        "нова_база_відтворення",
    },
    "перевірка": {
        "2.1-Б", "4920", "5293", "935", "доробка_2028_2", "кольори_9858",
        "похибка_вимірів_тіла", "річ_колір_межі_крок26", "річ_колір_межі_крок27", "річ_колір_межі_сім_ї_20261105",
        "хук_фонові_завдання.md",
    },
    "перевірки": {
        "fokus_2", "per_492", "rozbir_0210", "typove_1", "vyb1", "vyrva_968", "доробка-1886", "доробка-53Б-журнал",
        "доробка-53Б-обрив",
    },
    "витрати": {"аналіз_1518.md", "аналіз_2910.md", "токени_ноутбука_1211"},
    "передачі": {"2026-10-29_ранок_уроки.md"},
    "дослідження_research": {"каталог_партнерів_рівні.json", "каталог_партнерів_р*.xml",
                             "жниварка_логіка_2026-10-15.md"},
    "наряди": {
        "CI-храповик-кореня.md", "Приховані-розвідка.md", "автоживий.md", "автоперевірка.md", "код-у-хмарі.md",
        "крок.md", "стенд.md", "х.md",
    },
}
# Робочі процеси на `pull_request` без фільтра шляхів: їхній запуск на голові обов'язковий (тест звіряє з .github/).
ОБОВЯЗКОВІ = (".github/workflows/zbirka.yml", ".github/workflows/zhyvyi-ryadok.yml")
ДОБРІ = {"success", "skipped"}
# Job-и самозлиття (`samozlyttia.yml`, включно зі старим job «мітка»): їхні check runs — крок
# злиття, а не CI голови; скасований чергою job «злиття» інакше навіки блокував би злиття за міткою (наряд
# CI-самозлиття-скасоване-злиття, дошка 17230–17231). Звіряє тест із файлом процесу.
JOB_САМОЗЛИТТЯ = ("мітка", "рішення", "злиття", "збірка показу після злиття")
ЗАКРИТІ_ТЕКИ = (".github/", ".claude/", "аудит/адаптери/gemini/")
ЗАКРИТІ_ФАЙЛИ = ФАЙЛИ_ПРАВИЛ | {
    "джерела/прилади/документ_без_коду.py", "джерела/прилади/тест_документ_без_коду.py",
}
БОТИ_РЕЦЕНЗІЇ = {"copilot-pull-request-reviewer": "Copilot", "chatgpt-codex-connector": "Codex"}
БОТИ_РЕЦЕНЗІЇ_REST = {f"{логін}[bot]": назва for логін, назва in БОТИ_РЕЦЕНЗІЇ.items()}
ХВИЛИН_ДЛЯ_РЕЦЕНЗІЇ = 30
МАКС_ФАЙЛІВ = 3000
МІТКА = "злити"


def _ім_я_коду(тека, ім_я):
    return any(fnmatch.fnmatchcase(ім_я, з) for з in ІМЕНА_КОДУ.get(тека, ()))


def _підхоплюване(ч):
    """Причина, з якої шлях (частини `ч`) підхопить імпорт Python чи Node скрипта з `аудит/**`, чи None."""
    н = [к.rstrip(". ").casefold() for к in ч]  # Windows: регістр і крапки чи пробіли в кінці імені не важать
    if "node_modules" in н:
        return "node_modules: залежність Node, яку require шукає в теці скрипта й предках"
    if "__pycache__" in н:
        return "__pycache__: байткод Python, що підміняє джерело сусіда"
    if н[-1].split(".", 1)[0] in ("__init__", "__main__"):
        return "__init__/__main__: пакет чи точка входу Python"
    if н[-1] == "package.json":
        return "package.json: опис пакета Node"
    if н[-1].endswith(БЕЗ_ДЖЕРЕЛА):
        return "скомпільоване чи бінарне, що імпортується без джерела"
    for тека in ТЕКИ_ЗАПУСКУ:
        т = тека.split("/")
        if (len(н) > len(т) + 1 and н[:len(т)] == т and ч[len(т)].rstrip(". ").isidentifier()
                and н[-1].endswith((".py", ".pyw"))):
            return f"простір імен Python: тека-ідентифікатор «{ч[len(т)]}» під текою запуску {тека}"
    return None


def шлях(п):
    """(True, клас) чи (False, причина) для одного шляху від кореня репозиторію."""
    if not п or п.startswith("/") or "\\" in п or "\0" in п:
        return False, "невідомий шлях"
    ч = п.split("/")
    if any(not к or к in (".", "..") or к.startswith(".") for к in ч):
        return False, "прихована чи порожня частина шляху"
    підхоплюване = _підхоплюване(ч)
    if підхоплюване:
        return False, підхоплюване
    if ч[-1] in ПРАВИЛА_БУДЬ_ДЕ:
        return False, "файл правил сесій"
    if п in ФАЙЛИ_ПРАВИЛ:
        return False, "файл правил"
    if п in ОКРЕМІ:
        return True, ОКРЕМІ[п]
    if ч[0] != "аудит" or len(ч) < 3:
        return False, "код, файл правил чи невідомий шлях"
    тека, ім_я = ч[1], ч[2]
    if тека == "корені":
        if len(ч) >= 4 and ім_я.endswith(".d") and п.endswith(".md"):
            return True, "запис кроку в паспорт (файл гілки)"
        if len(ч) == 4 and ч[2] == "історія" and п.endswith(".md"):
            return True, "історія кореня (кроки, згорнуті з паспорта)"
        return (True, "паспорт кореня") if len(ч) == 3 and п.endswith(".md") else (False, "не паспорт .md у корені")
    if тека == "дошка":
        return (True, "дошка") if п.endswith(".md") else (False, "не .md у дошці")
    if тека == "наряди":
        if len(ч) != 3 or not п.endswith(".md"):
            return False, "не наряд .md"
        return (False, "наряд, який читає код") if _ім_я_коду(тека, ім_я) else (True, "наряд")
    if тека == "передачі":
        if len(ч) != 3 or not п.endswith((".md", ".txt")):
            return False, "не передача .md чи .txt"
        return (False, "передача, яку читає код") if _ім_я_коду(тека, ім_я) else (True, "передачі")
    if тека in ТЕКИ_ЗВІТІВ:
        if _ім_я_коду(тека, ім_я):
            return False, "тека чи файл, які читає код"
        if len(ч) == 3:
            if тека == "проби":
                return False, "файл верхнього рівня аудит/проби (скрипти CI, стенди, додатки)"
            if п.lower().endswith(СКРИПТИ):
                return False, "скрипт поза текою звіту"
        return True, "звіт"
    return False, "тека аудит/ поза класом (адаптери, історія, …)"


def вердикт(зміни):
    """зміни — [(статус, шлях, старий_шлях | None)] → (документ?, перший шлях-причина, причина)."""
    if not зміни:
        return False, "", "порожній список змін"
    for статус, п, старий in зміни:
        for к in (п, старий):
            if к is None:
                continue
            так, чому = шлях(к)
            if not так:
                return False, к, f"{чому} ({статус})"
    return True, "", "документ"


def з_api(файли):
    """Файли PR з `GET /pulls/N/files` → зміни."""
    return [(ф.get("status", "?"), ф["filename"], ф.get("previous_filename")) for ф in файли]


def з_name_status(текст):
    """Рядки `git diff --name-status` (R100\\tстарий\\tновий) → зміни."""
    зміни = []
    for р in текст.splitlines():
        if not р.strip():
            continue
        ч = р.split("\t")
        if ч[0][:1] in "RC" and len(ч) == 3:
            зміни.append((ч[0], ч[2], ч[1]))
        else:
            зміни.append((ч[0], ч[1], None))
    return зміни


def зміни_коміту(sha, корінь="."):
    вивід = subprocess.run(["git", "-c", "core.quotepath=off", "diff", "--name-status", "-M", f"{sha}^1", sha],
                           cwd=корінь, capture_output=True, text=True, check=True).stdout
    return з_name_status(вивід)


# ---------- рішення CI ----------

def _останні(запуски):
    """Останній запуск на кожен робочий процес (за id; скасовані старші конкурентністю не рахуються)."""
    за_шляхом = {}
    for з in запуски:
        шл = (з.get("path") or "").split("@")[0]
        if шл not in за_шляхом or з["id"] > за_шляхом[шл]["id"]:
            за_шляхом[шл] = з
    return за_шляхом


def _запуск_check_run(к):
    """id запуску Actions, якому належить check run (з `details_url` …/actions/runs/<id>/job/…), чи None."""
    шматки = (к.get("details_url") or "").split("/actions/runs/", 1)
    if len(шматки) == 2 and шматки[1].split("/", 1)[0].isdigit():
        return int(шматки[1].split("/", 1)[0])
    return None


def перевірки_голови(голова, запуски, check_runs, статуси, свій_запуск=""):
    """(усе зелене?, причина) для голови PR; check runs власного запуску кроку (`свій_запуск`) не рахуються.

    Кожен запуск процесу — свій check suite, а `filter=latest` лишає останні check runs кожного suite, тож check runs
    витісненого запуску (новіший запуск того самого процесу на тій самій голові) лишаються в списку: їх не рахуємо.
    Check run, чий запуск не серед запусків голови від PR (чи без запуску), рахується, як і раніше, крім job-ів процесу
    самозлиття (`JOB_САМОЗЛИТТЯ`): їхні check runs, зокрема скасований чергою «злиття», не рахуються."""
    запуски = [з for з in запуски if з.get("head_sha") == голова and з.get("event") == "pull_request"]
    запуски_pr = {з["id"] for з in запуски}
    за_шляхом = _останні(запуски)
    витіснені = {з["id"] for з in запуски} - {з["id"] for з in за_шляхом.values()}
    for шл in ОБОВЯЗКОВІ:
        if шл not in за_шляхом:
            return False, f"нема запуску {шл} на голові"
    for шл, з in sorted(за_шляхом.items()):
        if з.get("status") != "completed":
            return False, f"запуск {шл} ще йде ({з.get('status')})"
        if з.get("conclusion") not in ДОБРІ:
            return False, f"запуск {шл}: {з.get('conclusion')}"
    for к in check_runs:
        if свій_запуск and f"/actions/runs/{свій_запуск}/" in (к.get("details_url") or ""):
            continue
        if _запуск_check_run(к) in витіснені:
            continue
        # job процесу самозлиття (запуск не від `pull_request`: `workflow_run`/`pull_request_target`) — не CI голови
        if (к.get("name") or "").startswith(JOB_САМОЗЛИТТЯ) and _запуск_check_run(к) not in запуски_pr:
            continue
        if к.get("status") != "completed":
            return False, f"перевірка «{к.get('name')}» ще йде"
        if к.get("conclusion") not in ДОБРІ:
            return False, f"перевірка «{к.get('name')}»: {к.get('conclusion')}"
    останні_статуси = {}
    for с in статуси:  # API віддає новіші першими
        останні_статуси.setdefault(с.get("context"), с)
    for контекст, с in sorted(останні_статуси.items()):
        if с.get("state") != "success":
            return False, f"статус «{контекст}»: {с.get('state')}"
    return True, "перевірки голови зелені"


def _умови_pr(pr):
    """Причина відмови за станом PR (без файлів і перевірок) чи None; спільне для документа й мітки."""
    if pr.get("state") != "open":
        return "PR не відкритий"
    if pr.get("draft"):
        return "чернетка"
    if (pr.get("user") or {}).get("login") != АВТОР:
        return f"автор {(pr.get('user') or {}).get('login')}, не {АВТОР}"
    голова, база = pr.get("head") or {}, pr.get("base") or {}
    if ((голова.get("repo") or {}).get("full_name") != РЕПОЗИТОРІЙ
            or (база.get("repo") or {}).get("full_name") != РЕПОЗИТОРІЙ):
        return "голова чи база не з цього репозиторію (форк)"
    if база.get("ref") != БАЗА:
        return f"база {база.get('ref')}, не {БАЗА}"
    if (голова.get("ref") or "").casefold().startswith(ГІЛКИ_НЕ_САМІ):
        return f"гілка голови {голова.get('ref')}: PR агента Copilot зливає диспетчер, не самозлиття"
    return None


def _повний_список_файлів(pr, файли):
    return len(файли) == pr.get("changed_files") and len(файли) < МАКС_ФАЙЛІВ


def рішення_pr(pr, файли, запуски, check_runs, статуси, свій_запуск=""):
    """(злити?, причина) для одного PR за записаними відповідями API."""
    відмова = _умови_pr(pr)
    if відмова:
        return False, відмова
    голова = pr.get("head") or {}
    if not _повний_список_файлів(pr, файли):
        return False, f"список файлів неповний ({len(файли)} з {pr.get('changed_files')})"
    так, перший, чому = вердикт(з_api(файли))
    if not так:
        return False, f"прилад: ні — {перший}: {чому}"
    return перевірки_голови(голова.get("sha"), запуски, check_runs, статуси, свій_запуск)


def _файли_коду(pr, файли):
    """Причина відмови самозлиттю коду; перевіряємо обидва імені, які повертає GitHub для перейменування."""
    if not _повний_список_файлів(pr, файли):
        return f"список файлів неповний ({len(файли)} з {pr.get('changed_files')})"
    if not файли:
        return "порожній список змін"
    for _, новий, старий in з_api(файли):
        for п in (новий, старий):
            if п and (п.startswith(ЗАКРИТІ_ТЕКИ) or п in ЗАКРИТІ_ФАЙЛИ or п.rsplit("/", 1)[-1] in ПРАВИЛА_БУДЬ_ДЕ
                      or fnmatch.fnmatchcase(п, "джерела/прилади/документ_без_коду_*.json")):
                ім_я = п.replace("\n", r"\n").replace("\r", r"\r")
                return f"закрите місце: {ім_я}"
    return None


def _час(текст):
    return datetime.datetime.strptime(текст, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def _зараз():
    return datetime.datetime.now(datetime.timezone.utc)


def _початок_першого_ci(api, голова, запуски):
    """Перший старт CI на цьому SHA, включно з першою спробою повторно запущених workflow."""
    початки = []
    for запуск in запуски:
        if запуск.get("event") != "pull_request" or запуск.get("head_sha") != голова:
            continue
        if (запуск.get("run_attempt") or 1) > 1:
            try:
                код, запуск, _ = api.запит("GET", f"/repos/{api.р}/actions/runs/{запуск['id']}/attempts/1")
            except (OSError, ValueError):
                continue
            if код != 200 or not запуск or запуск.get("head_sha") != голова:
                continue
        початок = запуск.get("run_started_at")
        if початок:
            початки.append(початок)
    return min(початки, default=None)


def _є_мітка(pr):
    return any((м or {}).get("name") == МІТКА for м in pr.get("labels") or [])


def _мітка_стан(pr, події, зміна):
    """(діє?, причина, стара?) за хронологією PR й останньою активністю точної гілки з API GitHub.

    `committed` містить дату Git-коміту, а не час появи його на гілці. `activity` дає серверний час і SHA після
    зміни (звичайний push, force-push, створення чи видалення гілки). Вимагаємо збіг SHA й зміну строго до мітки.
    Події зміни голови й бази в хронології окремо захищають від повернення попереднього SHA чи бази. За однакових
    секунд різні журнали не визначають порядок; неповні дані теж не дають зливати чи автоматично знімати мітку.
    """
    записи_мітки = [п for п in події if п.get("event") in {"labeled", "unlabeled"}
                    and (п.get("label") or {}).get("name") == МІТКА]
    if not записи_мітки:
        return False, f"мітка «{МІТКА}» є, а події її постановки нема", False
    остання = max(записи_мітки, key=lambda п: (_час(п["created_at"]), п["id"]))
    if остання["event"] == "unlabeled":
        return False, f"останньою подією мітку «{МІТКА}» знято", False
    хто = (остання.get("actor") or {}).get("login")
    if хто != АВТОР:
        return False, f"мітку поставив {хто}, не {АВТОР}", False
    час_мітки = _час(остання["created_at"])
    межі = {"head_ref_force_pushed", "head_ref_restored", "head_ref_deleted", "base_ref_changed"}
    подія = max((п for п in події if п.get("event") in межі), key=lambda п: _час(п["created_at"]), default=None)
    if подія:
        час = _час(подія["created_at"])
        if час > час_мітки:
            return False, f"після мітки була подія {подія['event']} о {подія['created_at']}", True
        if час == час_мітки:
            return False, "зміна PR та мітка мають однаковий час", False
    голова = pr["head"]
    if not зміна or зміна.get("ref") != f"refs/heads/{голова['ref']}" or зміна.get("after") != голова["sha"]:
        return False, "журнал гілки не підтвердив поточний SHA голови", False
    час_зміни = _час(зміна["timestamp"])
    вид_зміни = зміна["activity_type"]
    if час_зміни > час_мітки:
        return False, f"після мітки гілка змінилася ({вид_зміни} о {зміна['timestamp']})", True
    if час_зміни == час_мітки:
        return False, "зміна гілки та мітка мають однаковий час", False
    return True, f"мітка від {АВТОР} о {остання['created_at']} на SHA {голова['sha'][:12]}", False


def _мітка_з_api(api, н, pr):
    if відмова := _умови_pr(pr):
        return False, відмова, False
    if not _є_мітка(pr):
        return False, f"мітки «{МІТКА}» нема", False
    р = f"/repos/{api.р}"
    запит = urllib.parse.urlencode({"ref": f"refs/heads/{pr['head'].get('ref', '')}", "direction": "desc", "per_page": 1})
    try:
        події = api.усі(f"{р}/issues/{н}/timeline", повністю=True)
        код, зміни, _ = api.запит("GET", f"{р}/activity?{запит}")
        if код != 200:
            return False, f"не вдалося прочитати журнал гілки (HTTP {код})", False
        return _мітка_стан(pr, події, зміни[0] if зміни else None)
    except (RuntimeError, OSError, ValueError, KeyError, TypeError, AttributeError):
        return False, "не вдалося повністю прочитати хронологію мітки та гілки", False


def рішення_мітка(api, н, pr, запуски, check_runs, статуси, свій_запуск=""):
    """(злити?, причина, стара?) за міткою на поточній голові та перевірками CI цієї голови."""
    діє, чому, стара = _мітка_з_api(api, н, pr)
    if not діє:
        return False, чому, стара
    зелене, чому_ci = перевірки_голови(pr["head"]["sha"], запуски, check_runs, статуси, свій_запуск)
    return зелене, f"{чому}; {чому_ci}", False


class API:
    def __init__(self, токен, репозиторій, адреса="https://api.github.com"):
        self.токен, self.р, self.адреса = токен, репозиторій, адреса.rstrip("/")

    def запит(self, метод, шлях, тіло=None):
        дані = None if тіло is None else json.dumps(тіло).encode()
        з = urllib.request.Request(self.адреса + шлях, data=дані, method=метод, headers={
            "Authorization": f"Bearer {self.токен}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json", "User-Agent": "samozlyttia"})
        try:
            with urllib.request.urlopen(з, timeout=60) as в:
                return в.status, json.loads(в.read() or b"null"), в.headers.get("Link", "")
        except urllib.error.HTTPError as п:
            try:
                return п.code, json.loads(п.read() or b"null"), ""
            except ValueError:
                return п.code, None, ""

    def усі(self, шлях, ключ=None, межа=30, *, повністю=False):
        """GET зі сторінками (per_page=100) до `межа` сторінок. `повністю` вимагає прочитати весь список."""
        роздільник = "&" if "?" in шлях else "?"
        усе, сторінка = [], 1
        while сторінка <= межа:
            код, дані, link = self.запит("GET", f"{шлях}{роздільник}per_page=100&page={сторінка}")
            if код != 200:
                raise RuntimeError(f"GET {шлях}: {код} {дані}")
            частина = дані[ключ] if ключ else дані
            усе.extend(частина)
            if 'rel="next"' not in link:
                break
            сторінка += 1
        else:
            if повністю:
                raise RuntimeError(f"GET {шлях}: лишилися сторінки")
        return усе


ЗАПИТ_ТРЕДІВ = """
query ($owner: String!, $repo: String!, $number: Int!, $cursor: String) {
  repository(owner: $owner, name: $repo) {
    pullRequest(number: $number) {
      headRefOid
      readyForReview: timelineItems(last: 1, itemTypes: [READY_FOR_REVIEW_EVENT]) {
        nodes { ... on ReadyForReviewEvent { createdAt } }
      }
      reviewThreads(first: 100, after: $cursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          isResolved
          firstComment: comments(first: 1) { nodes { author { __typename login } url } }
          lastComment: comments(last: 1) { nodes { author { __typename login } } }
        }
      }
    }
  }
}
"""


def _рецензії_коду(api, н, голова, початок_ci=None):
    """REST підтверджує рецензію, GraphQL дає останній вихід із чернетки й стан кожного треда."""
    try:
        рецензент = None
        for р in api.усі(f"/repos/{api.р}/pulls/{н}/reviews"):
            if р.get("commit_id") == голова and р.get("state") in {"APPROVED", "COMMENTED", "CHANGES_REQUESTED"}:
                рецензент = БОТИ_РЕЦЕНЗІЇ_REST.get((р.get("user") or {}).get("login"))
                if рецензент:
                    break
    except (RuntimeError, OSError, ValueError, TypeError, AttributeError):
        return False, "не вдалося прочитати рецензії"
    if not рецензент and not початок_ci:
        return False, "рецензії на голові нема, бракує часу першого CI на голові"

    власник, репозиторій = api.р.split("/", 1)
    змінні = {"owner": власник, "repo": репозиторій, "number": н, "cursor": None}
    try:
        for _ in range(30):
            код, дані, _ = api.запит("POST", "/graphql", {"query": ЗАПИТ_ТРЕДІВ, "variables": змінні})
            if код != 200 or not дані or дані.get("errors"):
                return False, f"не вдалося прочитати треди рецензії (GraphQL, HTTP {код})"
            pr = дані["data"]["repository"]["pullRequest"]
            if pr["headRefOid"] != голова:
                return False, "голова змінилась під час читання тредів"
            if рецензент:
                причина = f"рецензія {рецензент} на голові"
            else:
                події = pr["readyForReview"]["nodes"]
                початок_очікування = max([_час(початок_ci)] + [_час(п["createdAt"]) for п in події])
                хвилин = max(0, (_зараз() - початок_очікування) // datetime.timedelta(minutes=1))
                причина = f"рецензії на голові нема, голові {хвилин} хв"
                if хвилин < ХВИЛИН_ДЛЯ_РЕЦЕНЗІЇ:
                    return False, причина
            треди = pr["reviewThreads"]
            for тред in треди["nodes"]:
                перший, = тред["firstComment"]["nodes"]
                бот = перший["author"] or {}
                # REST додає [bot], GraphQL віддає логін без суфікса й окремий тип Bot.
                назва = БОТИ_РЕЦЕНЗІЇ.get(бот.get("login")) if бот.get("__typename") == "Bot" else None
                if назва is None or тред["isResolved"] is True:
                    continue
                останній, = тред["lastComment"]["nodes"]
                автор = останній["author"] or {}
                if автор.get("login") != АВТОР or автор.get("__typename") != "User":
                    return False, f"тред {назва} без відповіді: {перший['url']}"
            сторінка = треди["pageInfo"]
            if сторінка["hasNextPage"] is False:
                return True, f"{причина}, треди ботів розібрані"
            курсор = сторінка["endCursor"]
            if not курсор or курсор == змінні["cursor"]:
                break
            змінні["cursor"] = курсор
    except (KeyError, TypeError, OSError, ValueError, AttributeError):
        return False, "не вдалося прочитати треди рецензії (неповна відповідь GraphQL)"
    return False, "не вдалося прочитати всі сторінки тредів рецензії"


def обійти(api, свій_запуск="", старі=None, початки_ci=None):
    """Відкриті PR → [(номер, голова, злити?, причина, спосіб)]; спосіб — «документ», «мітка» чи «код».

    `старі` поповнюється PR із застарілою міткою, `початки_ci` — часом першого CI на головах кандидатів коду."""
    р = f"/repos/{api.р}"
    підсумок = []
    for коротко in api.усі(f"{р}/pulls?state=open&base={БАЗА}"):
        н = коротко["number"]
        г = коротко.get("head") or {}
        if коротко.get("draft"):
            підсумок.append((н, г.get("sha", ""), False, "чернетка", "код"))
            continue
        if (коротко.get("user") or {}).get("login") != АВТОР or (г.get("repo") or {}).get("full_name") != РЕПОЗИТОРІЙ:
            підсумок.append((н, г.get("sha", ""), False, "чужий автор або форк", "код"))
            continue
        код, pr, _ = api.запит("GET", f"{р}/pulls/{н}")
        if код != 200:
            підсумок.append((н, "", False, f"GET PR: {код}", "код"))
            continue
        голова = pr["head"]["sha"]
        відмова = _умови_pr(pr)
        if відмова:
            підсумок.append((н, голова, False, відмова, "код"))
            continue
        файли = api.усі(f"{р}/pulls/{н}/files")
        з_міткою = _є_мітка(pr)
        документ = вердикт(з_api(файли))[0] and len(файли) == pr.get("changed_files")
        закрите = None if документ else _файли_коду(pr, файли)
        if закрите and not з_міткою:
            підсумок.append((н, голова, False, закрите, "код"))
            continue
        запуски = api.усі(f"{р}/actions/runs?head_sha={голова}&event=pull_request", "workflow_runs", 3)
        check_runs = api.усі(f"{р}/commits/{голова}/check-runs?filter=latest", "check_runs", 5)
        статуси = api.усі(f"{р}/commits/{голова}/statuses", None, 3)
        так, чому, спосіб = False, "", "код"
        if документ:
            так, чому = рішення_pr(pr, файли, запуски, check_runs, статуси, свій_запуск)
            спосіб = "документ"
        if not так and з_міткою:
            так, чому, стара = рішення_мітка(api, н, pr, запуски, check_runs, статуси, свій_запуск)
            спосіб = "мітка"
            if старі is not None and стара:
                старі.append({"номер": н, "голова": голова})
        if not так and not документ:
            причина_мітки = f" · {чому}" if з_міткою else ""
            так, чому = (False, закрите) if закрите else перевірки_голови(голова, запуски, check_runs, статуси, свій_запуск)
            if так:
                початок_ci = _початок_першого_ci(api, голова, запуски)
                так, рецензії = _рецензії_коду(api, н, голова, початок_ci)
                чому = f"{чому}; {рецензії}" if так else рецензії
                if так and початок_ci and початки_ci is not None:
                    початки_ci[н] = початок_ci
            if not так:
                чому += причина_мітки
            спосіб = "код"
        підсумок.append((н, голова, так, чому, спосіб))
    return підсумок


def зняти_мітку(api, н, пояснення):
    """Знімає мітку «злити» з PR і лишає в ньому коментар з причиною; (знято?, рядок підсумку). Нема мітки — нічого."""
    р = f"/repos/{api.р}"
    код, _, _ = api.запит("DELETE", f"{р}/issues/{н}/labels/{urllib.parse.quote(МІТКА)}")
    if код != 200:
        return False, f"#{н}: мітку «{МІТКА}» не знято ({код})"
    api.запит("POST", f"{р}/issues/{н}/comments", {"body": f"CI самозлиття: мітку «{МІТКА}» знято — {пояснення}."})
    return True, f"#{н}: мітку «{МІТКА}» знято — {пояснення}"


def прибрати_старі(api, старі):
    """Знімає мітку, якщо вона все ще застаріла на тій самій голові, і лишає пояснення в PR."""
    рядки = []
    for к in старі:
        н = int(к["номер"])
        код, pr, _ = api.запит("GET", f"/repos/{api.р}/pulls/{н}")
        if код != 200 or pr.get("state") != "open" or pr["head"]["sha"] != к["голова"]:
            рядки.append(f"#{н}: мітку не чіпаю — PR змінився після рішення")
            continue
        _, чому, стара = _мітка_з_api(api, н, pr)
        if стара:
            рядки.append(зняти_мітку(api, н, f"{чому}; постав мітку ще раз")[1])
    return рядки


def злити(api, кандидати):
    """Кандидати [{номер, голова, спосіб?}] → (злито [(номер, sha злиття, код?)], перед, рядки підсумку).

    `перед` — перший батько першого злиття (main до нього): база для робочих процесів `main` після злиття."""
    р = f"/repos/{api.р}"
    перед, злито, рядки = "", [], []
    for к in кандидати:
        н, голова = int(к["номер"]), к["голова"]
        код, pr, _ = api.запит("GET", f"{р}/pulls/{н}")
        if код != 200 or pr.get("state") != "open" or pr.get("draft") or pr["head"]["sha"] != голова:
            рядки.append(f"#{н}: не злито — PR змінився після рішення (стан, чернетка чи голова)")
            continue
        тіло = {"sha": голова, "merge_method": "squash", "commit_title": f"{pr['title']} (#{н})"}
        спосіб = к.get("спосіб", "документ")
        код_pr = спосіб in {"код", "мітка"}
        if спосіб == "мітка":
            діє, чому, _ = _мітка_з_api(api, н, pr)
            if not діє:
                рядки.append(f"#{н}: не злито — {чому}")
                continue
        if спосіб == "код":
            відмова = _умови_pr(pr)
            if not відмова:
                try:
                    відмова = _файли_коду(pr, api.усі(f"{р}/pulls/{н}/files"))
                except (RuntimeError, OSError, ValueError, KeyError, TypeError):
                    відмова = "не вдалося прочитати файли PR"
            if not відмова:
                так, чому = _рецензії_коду(api, н, голова, к.get("початок_ci"))
                if not так:
                    відмова = чому
            if відмова:
                рядки.append(f"#{н}: не злито — {відмова}")
                continue
        if код_pr:
            тіло["commit_message"] = pr.get("body") or ""
        код, відповідь, _ = api.запит("PUT", f"{р}/pulls/{н}/merge", тіло)
        if код == 200 and (відповідь or {}).get("merged"):
            злито.append((н, відповідь["sha"], код_pr))
            if _є_мітка(pr):
                api.запит("DELETE", f"{р}/issues/{н}/labels/{urllib.parse.quote(МІТКА)}")
            рядки.append(f"#{н}: злито squash з голови {голова} → {відповідь['sha']}" + (" (за міткою)" if спосіб == "мітка" else " (код)" if спосіб == "код" else ""))
        else:
            рядки.append(f"#{н}: не злито — {код} {(відповідь or {}).get('message', '')}")
    if злито:
        код, коміт, _ = api.запит("GET", f"{р}/commits/{злито[0][1]}")
        батьки = (коміт or {}).get("parents") or [] if код == 200 else []
        перед = батьки[0]["sha"] if батьки else ""
    return злито, перед, рядки


def _вихід(**пари):
    шлях_виходу = os.environ.get("GITHUB_OUTPUT")
    if шлях_виходу:
        with open(шлях_виходу, "a", encoding="utf-8") as ф:
            for к, з in пари.items():
                ф.write(f"{к}={з}\n")


def _підсумок(рядки):
    шлях_підсумку = os.environ.get("GITHUB_STEP_SUMMARY")
    текст = "\n".join(рядки) + "\n"
    print(текст, end="")
    if шлях_підсумку:
        with open(шлях_підсумку, "a", encoding="utf-8") as ф:
            ф.write(текст)


def _api_з_середовища():
    return API(os.environ["GH_TOKEN"], os.environ.get("GITHUB_REPOSITORY", РЕПОЗИТОРІЙ),
               os.environ.get("GITHUB_API_URL", "https://api.github.com"))


# ---------- самоперевірка ----------

САМО = [
    ("аудит/СТАН.md", True), ("аудит/БЕКЛОГ.md", True), ("аудит/РІШЕННЯ_ВЛАСНИКА.md", True),
    ("аудит/дошка/claude/x.md", True), ("аудит/дошка/x.txt", False), ("аудит/наряди/Е2-крок.md", True),
    ("аудит/наряди/автоживий.md", False), ("аудит/наряди/x/y.md", False), ("аудит/передачі/2026-11-12.md", True),
    ("аудит/проби/звіт-1211/ЗВІТ.md", True), ("аудит/проби/звіт-1211/проба.py", True),
    ("аудит/проби/живий_після_CI.js", False), ("аудит/проби/живі_сцени.txt", False),
    ("аудит/проби/живі_порядок.md", False), ("аудит/проби/нічні/x.json", False), ("аудит/проби/жінки/ж.json", False),
    ("аудит/перевірки/перевірка-1211-8.md", True), ("аудит/перевірки/проба.py", False),
    ("аудит/перевірка/звіт/a.py", True), ("аудит/виміри/x/y.json", True), ("аудит/корені/Е2.md", True),
    ("аудит/корені/x.json", False),
    ("аудит/корені/x/y.md", False), ("аудит/корені/історія/Е2.md", True), ("аудит/корені/історія/Е2.json", False),
    ("аудит/корені/історія/a/b.md", False), ("аудит/корені/Е2.d/claude/x.md", True),
    ("аудит/корені/Е2.d/claude/x.json", False), ("аудит/корені/Е2.d", False), ("аудит/ПЛАН.md", True), ("аудит/КАРТИНА.md", True), ("аудит/КОД.md", False),
    ("аудит/МОДЕЛІ.md", False), ("аудит/НОУТБУК.md", False), ("аудит/CHATGPT.md", False), ("GEMINI.md", False),
    ("аудит/адаптери/CLAUDE_КЕРУВАННЯ.md", False),
    ("аудит/адаптери/gemini/ЧЕРГА.md", False), ("аудит/ДИСПЕТЧЕР.md", False),
    ("аудит/ПРОДУКТ.md", False), ("аудит/дошка_звірка.py", False), ("AGENTS.md", False), ("CLAUDE.md", False),
    ("README.md", False), ("index.html", False), ("build.txt", False), ("джерела/x.py", False),
    (".github/workflows/x.yml", False), (".claude/settings.json", False), ("каталог_повний.xml.gz", False),
    ("аудит/айдентика/концепція_1.html", True), ("аудит/айдентика/взірці/джерела.md", True),
    ("аудит/айдентика/взірці/зібрати_альбом.py", True), ("аудит/айдентика/x.py", False),
    ("аудит/айдентика/CLAUDE.md", False),
    ("аудит/проби/звіт/CLAUDE.md", False), ("аудит/проби/звіт/.claude/settings.json", False),
    ("аудит/проби/звіт/../../джерела/x.py", False), ("аудит/живі_12/x.md", False), ("", False),
    # підхоплюване (наряд CI-самозлиття-не-пускає-виконуване): модуль, пакет чи залежність скрипта з аудит/**
    ("аудит/проби/json/__init__.py", False), ("аудит/проби/json/__init__.pyc", False),
    ("аудит/проби/звіт-1211/__init__.py", False), ("аудит/проби/звіт-1211/глибше/__main__.py", False),
    ("аудит/проби/node_modules/playwright/index.js", False), ("аудит/проби/node_modules/playwright/package.json", False),
    ("аудит/перевірка/звіт-1911/node_modules/sharp/index.js", False), ("аудит/проби/звіт-1211/package.json", False),
    ("аудит/проби/yaml/loader.py", False), ("аудит/проби/__pycache__/записати_план.cpython-311.pyc", False),
    ("аудит/проби/звіт-1211/Node_Modules./x/index.js", False), ("аудит/проби/звіт-1211/x.cpython-311-x86_64-linux-gnu.so", False),
    ("аудит/проби/звіт-1211/x.node", False), ("аудит/виміри/x/y.pth", False), ("аудит/дошка/node_modules/x.md", False),
    ("аудит/проби/звіт-1211/знімки/екран.html", True), ("аудит/проби/звіт-1211/звіт.md", True),
    ("аудит/проби/yaml/звіт.md", True), ("аудит/проби/звіт-1211/yaml/loader.py", True),
]


def _само_скасоване_злиття():
    """Скасований job «злиття» запуску самозлиття не заважає; той самий з запуску `pull_request` — заважає."""
    г = "a" * 40
    ур = "https://github.com/x/y/actions/runs/%d/job/1"
    з = [{"id": 1, "path": ш, "event": "pull_request", "status": "completed", "conclusion": "success", "head_sha": г}
         for ш in ОБОВЯЗКОВІ]
    def чек(ід): return [{"name": "злиття", "status": "completed", "conclusion": "cancelled", "details_url": ур % ід}]
    return (перевірки_голови(г, з, чек(99), [])[0]
            and not перевірки_голови(г, з + [{**з[0], "id": 99}], чек(99), [])[0])


def самоперевірка():
    вади = [(п, о) for п, о in САМО if шлях(п)[0] != о]
    вади += [("вердикт R", None)] if вердикт([("R100", "аудит/СТАН.md", "аудит/ПРОДУКТ.md")])[0] else []
    вади += [("вердикт D", None)] if вердикт([("D", "джерела/x.py", None)])[0] else []
    вади += [("вердикт A", None)] if not вердикт([("A", "аудит/наряди/x.md", None)])[0] else []
    ід = ("A", "аудит/айдентика/концепція_1.html", None)
    вади += [("вердикт айдентика", None)] if not вердикт([ід, ("A", "аудит/айдентика/взірці/дані/x.json", None)])[0] else []
    вади += [("вердикт айдентика+код", None)] if вердикт([ід, ("M", "джерела/x.py", None)])[0] else []
    вади += [("вердикт айдентика+правила", None)] if вердикт([ід, ("M", "аудит/ПРОДУКТ.md", None)])[0] else []
    вади += [("скасоване злиття самозлиття", None)] if not _само_скасоване_злиття() else []
    for п, о in вади:
        print(f"ВАДА самоперевірки: {п} — очікувано {о}")
    print(f"самоперевірка: випадків {len(САМО) + 7}, вад {len(вади)}")
    return 1 if вади else 0


def main(argv=None):
    а = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    г = а.add_mutually_exclusive_group(required=True)
    г.add_argument("--файли")
    г.add_argument("--коміт")
    г.add_argument("--самоперевірка", action="store_true")
    г.add_argument("--рішення", action="store_true")
    г.add_argument("--злити", action="store_true")
    п = а.parse_args(argv)
    if п.самоперевірка:
        return самоперевірка()
    if п.файли or п.коміт:
        if п.коміт:
            зміни = зміни_коміту(п.коміт)
        else:
            if п.файли == "-":
                текст = sys.stdin.read()
            else:
                with open(п.файли, encoding="utf-8") as файл:
                    текст = файл.read()
            зміни = з_api(json.loads(текст)) if текст.lstrip().startswith("[") else з_name_status(текст)
        так, перший, чому = вердикт(зміни)
        print("документ" if так else f"ні: {перший} — {чому}")
        return 0 if так else 1
    api = _api_з_середовища()
    if п.рішення:
        if самоперевірка():
            _вихід(kandydaty="[]", stari="[]")
            return 2
        старі = []
        початки_ci = {}
        підсумок = обійти(api, os.environ.get("GITHUB_RUN_ID", ""), старі, початки_ci)
        кандидати = [{"номер": н, "голова": г, "спосіб": с} for н, г, так, _, с in підсумок if так]
        for кандидат in кандидати:
            if (початок_ci := початки_ci.get(кандидат["номер"])) is not None:
                кандидат["початок_ci"] = початок_ci
        _підсумок(["### Самозлиття: рішення", ""] +
                  [f"- #{н} `{г[:8]}`: {'ЗЛИТИ' if так else 'не зливати'} ({с}) — {чому}" for н, г, так, чому, с in підсумок]
                  + ([] if підсумок else ["- відкритих PR-кандидатів нема"]))
        _вихід(kandydaty=json.dumps(кандидати, ensure_ascii=False), stari=json.dumps(старі, ensure_ascii=False))
        return 0
    кандидати = json.loads(os.environ.get("KANDYDATY") or "[]")
    старі = json.loads(os.environ.get("STARI") or "[]")
    злито, перед, рядки = злити(api, кандидати)
    рядки += прибрати_старі(api, старі)
    _підсумок(["### Самозлиття: злиття", ""] + [f"- {р}" for р in рядки])
    # Злиття токеном CI `push` не будить: збірку main після нього викликає крок сам. Лише документи — легкий шлях;
    # хоч одне злиття коду (`zlyto_kod`) — повний шлях (`kod`) на останньому коміті злиття.
    код = any(з[2] for з in злито)
    # `zlyti` — усі PR, злиті цим запуском (номер + коміт злиття): живий прогін звіряє погодження кожного
    # (`аудит/проби/живий_після_CI.js`), а не події, якої виклик збірки не має.
    _вихід(zlyto="true" if злито else "false", zlyto_kod="true" if код else "false",
           pered=перед, pislia=злито[-1][1] if злито else "",
           zlyti=json.dumps([{"номер": н, "коміт": с} for н, с, _ in злито], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
