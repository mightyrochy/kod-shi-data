"""Коло однієї крамниці: які адреси прочитано, які чекають. Живе поза репозиторієм і переходить між запусками.

Коло кінчається, коли кожна адреса прочитана або тричі не відкрилась; лише тоді складають новий перелік.
"""
import datetime
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import sqlite3
from urllib.parse import quote

# Сторінку прочитано й про неї є висновок; повторно в цьому колі її не відкривають.
ЗАВЕРШЕНІ = {"картка", "нижче_порогу", "неповна_розбірка", "російська_назва", "не_картка", "розділ", "зникла", "поза_переліком"}
СПРОБ_НА_АДРЕСУ = 3
СХЕМА = (
    "CREATE TABLE IF NOT EXISTS мета (ключ TEXT PRIMARY KEY, значення TEXT)",
    "CREATE TABLE IF NOT EXISTS черга (url TEXT PRIMARY KEY, стан TEXT, спроб INTEGER NOT NULL DEFAULT 0)",
    "CREATE TABLE IF NOT EXISTS бачено (url TEXT PRIMARY KEY, час TEXT)",
)


class ЖурналПроходу:
    """Черга адрес кола: адресу позначено до запиту, висновок — після запису картки."""

    def __init__(self, корінь, домен, рецепт, оновити=False):
        """Відкриває чергу крамниці; змінений рецепт чи `оновити` починають нове коло."""
        корінь = Path(корінь).expanduser().resolve()
        if корінь.is_relative_to(Path(__file__).resolve().parents[1]) or any(
                (предок / ".git").exists() for предок in (корінь, *корінь.parents)):
            raise ValueError("JOURNAL_INSIDE_REPOSITORY")
        if not re.fullmatch(r"[a-z0-9.-]+", домен):
            raise ValueError("INVALID_STORE")
        self.тека = корінь / "проходи" / домен
        self.картки = корінь / "сирі" / (домен + ".jsonl")
        self.тека.mkdir(parents=True, exist_ok=True)
        self.картки.parent.mkdir(parents=True, exist_ok=True)
        self.база = sqlite3.connect(self.тека / "черга.sqlite3")
        with self.база:
            self.база.execute("BEGIN")
            if "відповідь" in {р[1] for р in self.база.execute("PRAGMA table_info(черга)")}:
                self.база.execute("DROP TABLE черга")       # журнал до 12.2026: інша будова, коло починається наново
            for sql in СХЕМА:
                self.база.execute(sql)
            self.база.execute("UPDATE черга SET стан='PENDING' WHERE стан='INFLIGHT'")
        if оновити or self._мета("рецепт") != рецепт:
            self.почати_коло()
            self._мета("рецепт", рецепт)

    def _мета(self, ключ, значення=None):
        """Читає ознаку кола або пише її, коли значення задано."""
        if значення is not None:
            with self.база:
                self.база.execute("INSERT OR REPLACE INTO мета VALUES (?,?)", (ключ, значення))
            return значення
        рядок = self.база.execute("SELECT значення FROM мета WHERE ключ=?", (ключ,)).fetchone()
        return рядок[0] if рядок else ""

    def почати_коло(self):
        """Забирає чергу, картки й сторінки попереднього кола; коли адресу бачено востаннє, лишається."""
        with self.база:
            self.база.execute("DELETE FROM черга")
            self.база.execute("INSERT OR REPLACE INTO мета VALUES ('перелік',''), ('сторінками','')")
        self.картки.unlink(missing_ok=True)
        self.картки.with_suffix(".стан.json").unlink(missing_ok=True)
        for тека in ("сторінки", "json_сторінки"):
            shutil.rmtree(self.тека / тека, ignore_errors=True)

    def перелік(self, адреси, стан):
        """Додає адреси до кола: спершу небачені, далі ті, що не бачені найдовше.

        `стан`: «є» — крамницю перелічено; «уривок» — забракло часу, наступний запуск перелічує далі;
        «порожній» — крамниця переліку не дала, читаються лише відомі адреси.
        """
        бачено = dict(self.база.execute("SELECT url, час FROM бачено"))
        with self.база:
            for url in sorted(dict.fromkeys(адреси), key=lambda u: бачено.get(u, "")):
                self.база.execute("INSERT OR IGNORE INTO черга (url, стан) VALUES (?,'PENDING')", (url,))
            self.база.execute("INSERT OR REPLACE INTO мета VALUES ('перелік',?)", (стан,))

    def треба_перелік(self):
        """Чи є ще що перелічувати в цьому колі."""
        return self._мета("перелік") in ("", "уривок")

    def сторінками(self, увімкнути=False):
        """Чи коло JSON-крамниці йде її сторінками, бо JSON вона більше не віддає; `увімкнути` — до кінця кола."""
        return bool(self._мета("сторінками", "так" if увімкнути else None))

    def скінчено(self):
        """Чи нема чого читати далі: наступний запуск починає нове коло."""
        return not self.треба_перелік() and not self.очікують()

    def дочитано(self):
        """Чи прочитано всю крамницю: перелік дала вона сама, і кожна його адреса має висновок."""
        return self._мета("перелік") == "є" and not self.очікують()

    def очікують(self):
        """Адреси без висновку; ті, що вже не відкрились, — останніми."""
        return [р[0] for р in self.база.execute(
            "SELECT url FROM черга WHERE стан IN ('PENDING','INFLIGHT') ORDER BY спроб, rowid")]

    def почати(self, url):
        """Фіксує адресу до мережевого запиту."""
        with self.база:
            self.база.execute("UPDATE черга SET стан='INFLIGHT' WHERE url=?", (url,))

    def завершити(self, запис):
        """Висновок закриває адресу; збій чи заслон — ще спроба, доки їх менше за `СПРОБ_НА_АДРЕСУ`."""
        with self.база:
            if запис.get("стан") in ЗАВЕРШЕНІ:
                self.база.execute("UPDATE черга SET стан='DONE' WHERE url=?", (запис["url"],))
                self.база.execute("INSERT OR REPLACE INTO бачено VALUES (?,?)", (
                    запис["url"], datetime.datetime.now(datetime.timezone.utc).isoformat()))
            else:
                self.база.execute("UPDATE черга SET спроб=спроб+1, стан=CASE WHEN спроб+1>=? THEN 'FAILED' "
                                  "ELSE 'PENDING' END WHERE url=?", (СПРОБ_НА_АДРЕСУ, запис["url"]))

    def зберегти_сторінку(self, url, html):
        """Лишає сторінку, що не дала готової картки: за нею видно, чому."""
        файл = self.тека / "сторінки" / (hashlib.sha256(url.encode()).hexdigest()[:24] + ".html.gz")
        файл.parent.mkdir(exist_ok=True)
        файл.write_bytes(gzip.compress(html.encode("utf-8", "replace"), mtime=0))
        return файл.name

    def звіт(self):
        """Лічба кола за станами адрес."""
        лічба = dict(self.база.execute("SELECT стан, count(*) FROM черга GROUP BY стан"))
        return {"адрес": sum(лічба.values()), "прочитано": лічба.get("DONE", 0), "не_відкрились": лічба.get("FAILED", 0),
                "чекають": лічба.get("PENDING", 0) + лічба.get("INFLIGHT", 0),
                "перелік": self._мета("перелік"), "дочитано": self.дочитано()}

    def закрити(self):
        """Закриває базу після крамниці."""
        self.база.close()


def відбиток_рецепта(рецепт):
    """Змінений рецепт — інші адреси чи інше читання сторінок, тож коло починають наново; зміна коду кола не чіпає."""
    return hashlib.sha256(json.dumps(рецепт, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def коло_дочитано(корінь, домен):
    """`ЖурналПроходу.дочитано` готового журналу: лише читання, кола не чіпає."""
    база = sqlite3.connect("file:%s?mode=ro" % quote(str(Path(корінь) / "проходи" / домен / "черга.sqlite3")), uri=True)
    try:
        перелік = база.execute("SELECT значення FROM мета WHERE ключ='перелік'").fetchone()
        чекають = база.execute("SELECT count(*) FROM черга WHERE стан IN ('PENDING','INFLIGHT')").fetchone()[0]
    finally:
        база.close()
    return перелік == ("є",) and not чекають
