# Інструменти керування Claude

Довідка під дію менеджера чи диспетчера, не стартовий пакет інших ролей; хто діє й коли — договір ролі.

## Створення й продовження

- Хмара: `create_session(source_url="https://github.com/mightyrochy/kod-shi-data", model=<модель>, effort=<рівень>,
  title=<назва>, append_system_prompt=<роль, номер issue наряду, адресати й номери рядків дошки>)`, потім «Почни» —
  листом (`CLAUDE.md`, «Лист»). Рівень дає параметр `effort`; `prompt` — лише словами: на `prompt="/effort …"` платформа
  відмовляє.
- Наряд і розширення повноважень (дозвіл, зняття кроку) — у системному дорученні нової сесії, не листом: Sonnet не
  виконує нового наряду з листа, класифікатор відхиляє розширення. Листом — лише доповнення до того самого PR.
- Наряд і стан — issue (`gh api`, шлях `repos/mightyrochy/kod-shi-data/issues`): створити — `-f title=<назва> -F
  body=@<файл> -f 'labels[]=наряд'`; змінити тіло — `-X PATCH …/issues/<N> -F body=@<файл>`; коментар —
  `…/issues/<N>/comments -F body=@<файл>`; мітка — `…/issues/<N>/labels -f 'labels[]=<мітка>'`; закрити — `-X PATCH
  …/issues/<N> -f state=closed`. Тіло — до 65 536 знаків; «@codex» у тексті не пишуть (ядро, «Нікому»).
- Диспетчер: модель і рівень — `аудит/МОДЕЛІ.md`, «Claude» (ідентифікатори — там само), системне —
  `аудит/ДИСПЕТЧЕР.md` і гілка передачі.
- Пульс диспетчера: `create_trigger(persistent_session_id=<id>, cron_expression="0 * * * *",
  prompt="ПУЛЬС: такт за аудит/ДИСПЕТЧЕР.md")`; старий — вимкнути, не `delete_trigger`: той видаляє й сесії своїх
  прогонів, а прогони пульсу записані на сесію диспетчера. Перевірка — `get_trigger`, `last_run`; вимкнути чи
  ввімкнути — `update_trigger(trigger_id=<id>, enabled=<false|true>)`.
- Глибина родоводу: на 8 `create_trigger` відмовляє (менеджер → диспетчер +1 → сесії +2). Наступника менеджера до
  глибини 4 включно створює менеджер; з 5 — власник вручну в claude.ai/code, середовище `lyusterko`; модель і рівень
  обох — вступ `аудит/МЕНЕДЖЕР.md`. Новий менеджер: свій id — `get_session` без id; старому менеджерові
  `send_message("Новий менеджер: <id>")`; чекати «Почни» з № PR передачі.

## Події й стан

- Стан сесії — `get_session(<id>)` того самого ходу, час UTC. `list_*` — з фільтрами й `limit` ≤ 10, `list_events` — з
  `kinds`; весь список у контекст не тягти.
- Свої сесії на такті диспетчер бере `list_sessions(children=true)` сторінками, доки сторінка не вийде вся з архіву:
  рядок не в архіві — сесія працює (`status_bucket` — working) або скінчила й чекає дії чи архіву (менеджер 15.11 за
  словом власника 15.11). `children=true` показує лише створені самим: дочірніх попередника новий диспетчер бере з
  «Що йде» й `list_sessions` без `children` за назвою наряду.
- Недоставлені листи: `list_triggers(recurring=false, include_completed=true, limit=6)`, звірити `last_run`.
- Архів і повернення — `archive_session` / `unarchive_session`: повернену для доробки сесію будить лист, контейнер у неї
  новий — незапушеного в ній нема.
- Нагляд PR — такт пульсу; `subscribe_pr_activity` закрито в `.claude/settings.json` (власник 29.10). Останній
  коментар — `get_comments(perPage=1, page=<кількість>)`.
- Голова PR: `git fetch origin pull/N/head`; відмовлено — `pull_request_read(method="get_status")`. Перед міткою —
  `update_pull_request(draft=false)`: чернеток CI не зливає. Мітка — `issue_write(method="update", issue_number=<N>,
  labels=[<чинні мітки PR>, "злити"])`: виклик замінює весь перелік міток. Ручне злиття (винятки «Злиття (п.18)»
  `аудит/ДИСПЕТЧЕР.md`) — з `expectedHeadSha`, чернетка дає 405. Застарілий прогін — `cancel_workflow_run`.
- Спільні файли двох голів — `git merge-tree --write-tree --name-only <голова> <інша голова>`; злиття `main` не змінило
  власного диффу PR, коли на старій і новій голові H однаковий
  `git diff $(git merge-base H origin/main) H | git patch-id --stable`.

## Ноутбук

- Картка довіри «комп'ютери й інші сесії» (`confirm_repository_trust`) відкриває хмарній сесії ноутбук, але глушить її
  саму: тригери (пульс, нагадування, листи) — `ROUTINE_RUN_FAILURE_REASON_ACCESS_DENIED`, `send_message` інших сесій —
  `elevated_session_untrusted_device`; доходять лише чат власника й події PR за підпискою. Тому її не беруть
  (`CLAUDE.md`, «Лист»).
- Міст — Remote Control у застосунку власника: `create_session` на міст з хмари без картки — відмова
  `elevated_session_untrusted_device`; не повторюють.
