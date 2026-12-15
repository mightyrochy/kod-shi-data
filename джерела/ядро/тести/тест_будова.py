"""Сторож будови ядра (`РЕЗУЛЬТАТ.md`, §4, «Ще в Н1»; мірило (ґ) наряду Н1): не лічильник місць, а заборона з нулем.

У `джерела/ядро/` (без `тести/`): нема `except: pass`; нема імпорту модулів, які ядро заміняє (`ОПИС.md`, розділ 3);
нема функцій над рядками її слів чи назв крамниць (п.12) — ні `re`, ні рядкових методів розбору тексту; кожне
поняття `поняття.py` складає лише його писач; кожну схему відповіді моделі читає один модуль.
"""
import ast
import inspect
import os
import re
import unittest
from pathlib import Path

from ядро import поняття

ЯДРО = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ЗАМІННІ = set("""мовний_шар паспорт_нагоди паспорт_поля паспорт_основи міст_вхід картка_запиту її_входи conversation_tools
language_contract пакет_моделі міст_пакет міст_запити композитор_збирання композитор_слоти композитор_полюси
композитор_оцінка композитор_реєстр композитор_річ композитор_придатні семплер різноманітність_пулу уважний_вибір
порядок_запиту brief знання_дріт дріт_моделі збирач_промптів спільні_вимоги фрази_формату кеш_входу розбір_відповідей
протокол схема_відповіді схеми_розбору міст_відповіді руки_без_коду міст_рука2 знахідка людський_вихід суд_від_моделі
вердикт_моделі перевірка_образу суд_огляд суд_чеклісти суд_образу повнота_образу selection_policy міст_опис
пропозиція_заміни заміна_речі причини_речі bridge покроковик""".split())
# Функції ядра, яким дозволено рядкові методи над її словами. Нема жодної: її слова модель називає номерами, уривок
# складає код (`договір_розмови.уривок`), звірки передруку нема (корінь `Е2-межі`, п.7; наряд Межа-один-читач).
РЯДКИ_МОЖНА = {}
РЯДКОВІ = {"lower", "upper", "casefold", "split", "rsplit", "splitlines", "startswith", "endswith", "replace", "find",
           "rfind", "index", "strip", "lstrip", "rstrip", "translate", "partition", "count", "title", "capitalize"}


def модулі():
    """Модулі ядра з підтеками (`правила_речі/погода.py` — `правила_речі.погода`), без тестів."""
    for корінь, теки, файли in os.walk(ЯДРО):
        теки[:] = sorted(т for т in теки if т not in ("тести", "__pycache__"))
        for ім in sorted(файли):
            if ім.endswith(".py"):
                відносний = os.path.relpath(os.path.join(корінь, ім[:-3]), ЯДРО)
                with open(os.path.join(корінь, ім), encoding="utf-8") as ф:
                    yield відносний.replace(os.sep, "."), ast.parse(ф.read(), ім)


def load_tests(loader, tests, _pattern):
    """Тест частини знань (`тест_правила_<частина>.py`, договір `ядро/правила_речі`) CI бере разом із цим файлом:
    перелік тестів ядра в `zbirka.yml` явний, а частину додають без правки CI."""
    for шлях in sorted(Path(__file__).parent.glob("тест_правила_*.py")):
        tests.addTests(loader.loadTestsFromName(f"{__package__}.{шлях.stem}"))
    return tests


class Будова(unittest.TestCase):
    def test_нема_except_pass(self):
        for ім, д in модулі():
            for в in ast.walk(д):
                if isinstance(в, ast.ExceptHandler):
                    with self.subTest(модуль=ім, рядок=в.lineno):
                        self.assertFalse(all(isinstance(т, ast.Pass) for т in в.body), "виняток ковтається мовчки")
                        self.assertIsNotNone(в.type, "голий except")

    def test_нема_імпорту_замінних(self):
        for ім, д in модулі():
            for в in ast.walk(д):
                імена = ([а.name for а in в.names] if isinstance(в, ast.Import)
                         else [в.module or ""] if isinstance(в, ast.ImportFrom) and not в.level else [])
                for і in імена:
                    корінь = і.split(".")[0]
                    with self.subTest(модуль=ім, імпорт=і):
                        self.assertNotIn(корінь, ЗАМІННІ | {"re"})

    def test_нема_функцій_над_рядками_слів(self):
        for ім, д in модулі():
            дозволені = {id(в) for ф in ast.walk(д) if isinstance(ф, ast.FunctionDef) and (ім, ф.name) in РЯДКИ_МОЖНА
                         for в in ast.walk(ф)}
            for в in ast.walk(д):
                if id(в) in дозволені:
                    continue
                if isinstance(в, ast.Call) and isinstance(в.func, ast.Attribute) and в.func.attr in РЯДКОВІ:
                    with self.subTest(модуль=ім, рядок=в.lineno):
                        self.fail(f"рядковий метод .{в.func.attr}() — слова тлумачить лише мовна модель (п.12)")

    def test_один_писач_поняття(self):
        писачі = {ім: кл.ПИСАЧ for ім, кл in vars(поняття).items()
                  if isinstance(кл, type) and issubclass(кл, поняття._Поняття) and кл.ПИСАЧ}
        self.assertTrue({"Ситуація", "Пул", "Запит", "Образ", "Вирок", "Вибір", "Картка", "Річ"} <= set(писачі))
        for ім, д in модулі():
            for в in ast.walk(д):
                ф = в.func if isinstance(в, ast.Call) else None
                кл = (ф.id if isinstance(ф, ast.Name) else ф.value.id
                      if isinstance(ф, ast.Attribute) and isinstance(ф.value, ast.Name) else None)
                if кл in писачі and ім != "поняття":
                    with self.subTest(модуль=ім, поняття=кл):
                        self.assertEqual(ім, писачі[кл], f"{кл} складає не його писач")

    def test_одна_схема_один_читач(self):
        читачі = {}
        for ім, д in модулі():
            for в in ast.walk(д):
                if isinstance(в, ast.Constant) and isinstance(в.value, str) and в.value.startswith("схема:"):
                    читачі.setdefault(в.value, set()).add(ім)
        for схема, мм in читачі.items():
            with self.subTest(схема=схема):
                self.assertEqual(len(мм), 1, f"{схема} читають {sorted(мм)}")



# Код правила корпусу — ID довідника (`джерела/аудит/ПРАВИЛА.md`, `аудит/звіти/суд-з-корпусу/РЕЄСТР.md`): K- чи R-,
# група з двох–чотирьох знаків (`K-IO-05`, `K-P0-01`, `R-HELM-07`), номер із літерою розщеплення (`R-PRN-09a`) чи
# слово (`K-COL-CONF`, `R-LNG-UA`).
_КОД_КОРПУСУ = re.compile(r"^[KR]-[A-Z0-9]{2,4}-(\d{2}[a-z]?|[A-Z]{2,4})$")


def _гілки_виразу(вираз):
    if isinstance(вираз, ast.IfExp):
        yield from _гілки_виразу(вираз.body)
        yield from _гілки_виразу(вираз.orelse)
    else:
        yield вираз


def _коди_повернень(функція, позиція, джерела):
    """Можливі коди у виході функції, включно з обома гілками умовного виразу."""
    дерево = ast.parse(inspect.getsource(функція))
    for повернення in (в for в in ast.walk(дерево) if isinstance(в, ast.Return)):
        for вихід in _гілки_виразу(повернення.value):
            вирази = _гілки_виразу(вихід.elts[позиція]) if isinstance(вихід, ast.Tuple) else (вихід,)
            for вираз in вирази:
                if вираз is None or (isinstance(вираз, ast.Constant) and вираз.value is None):
                    continue
                if isinstance(вираз, ast.Constant) and isinstance(вираз.value, str):
                    yield вираз.value
                elif isinstance(вираз, ast.Call) and isinstance(вираз.func, ast.Name):
                    допоміжна = функція.__globals__[вираз.func.id]
                    yield from _коди_повернень(допоміжна, позиція, джерела)
                elif isinstance(вираз, ast.Name) and (функція, вираз.id) in джерела:
                    yield from джерела[функція, вираз.id]
                else:
                    raise AssertionError(f"{функція.__name__}: невідоме джерело причини {ast.unparse(вираз)}")


class МісцеПравил(unittest.TestCase):
    """Місце правил про одну річ (`ядро/правила_речі`): частина знань — файл теки, і її правило діє в пулі й у суді
    однієї речі без правки `під_день`, пулу чи суду (наряд Суд-наново, частина А; Добір-наново, «Будова», п.1)."""

    def test_осі_дня_це_показ_її_відмови_й_правила_частин(self):
        from ядро import під_день, правила_речі

        self.assertEqual(під_день.ОСІ[:2], (("показ", під_день._показ), ("її_відмова", під_день._відмови)))
        self.assertEqual(під_день.ОСІ[2:], правила_речі.ПРАВИЛА)
        коди = [код for код, _ in правила_речі.ПРАВИЛА]
        self.assertEqual(len(коди), len(set(коди)), "код правила — в одній частині")
        self.assertEqual([к for к in коди if not _КОД_КОРПУСУ.match(к)], [])
        self.assertEqual(коди[-1], під_день.РОЗШИРНА, "розширна вісь ошатності — остання")

    def test_суд_однієї_речі_судить_правила_дня_тим_самим_місцем(self):
        from ядро import знання, правила_речі

        self.assertLessEqual(знання.ПРАВИЛА_ДНЯ, {к for к, _ in правила_речі.ПРАВИЛА})

    def test_причина_кожного_правила_має_речення_в_заявах(self):
        from внутрішня_мова import ЗАЯВИ
        from поломки import _тканина_пулу
        from ядро import придатність, правила_речі
        from ядро.правила_речі import погода, постать_і_силует

        # Погода делегує причини придатності запису та поломці K-MAT-03.
        джерела = {
            (постать_і_силует._край, "ВИРІЗ"): {постать_і_силует.ВИРІЗ},
            (постать_і_силует._край, "причина"): set(_коди_повернень(постать_і_силует.поділ, 1, {})),
            (погода._тип_і_тепло, "причина"): set(_коди_повернень(придатність.причина, None, {})),
            (погода._джерела_погоди, "код"): (set(придатність.ПРИЧИНИ_ПОГОДИ.values())
                                             | set(_коди_повернень(_тканина_пулу, None, {}))),
        }
        # Правило частини — під обгорткою комплекту (`правила_речі._частинами`): причини каже сама функція файлу.
        for правило, функція in правила_речі.ПРАВИЛА:
            for код in sorted(set(_коди_повернень(inspect.unwrap(функція), 1, джерела))):
                with self.subTest(правило=правило, причина=код):
                    речення = ЗАЯВИ.get(код)
                    self.assertIsInstance(речення, str)
                    self.assertTrue(речення.strip())

    def test_файл_частини_додає_правило_умову_й_факти_дня(self):
        """Нова частина — лише файл: читання теки бере її правила за `ЧЕРГА`, її умови й факти дня."""
        import sys
        import tempfile
        import textwrap
        from unittest import mock

        from ядро import правила_речі

        with tempfile.TemporaryDirectory() as тека:
            Path(тека, "проба_частини.py").write_text(textwrap.dedent('''
                from ядро.правила_речі.основа import НЕ, ТАК

                ЧЕРГА = 20
                УМОВИ = {"probe_condition": "probe_advice"}


                def факти_дня(ситуація, профіль, прогін):
                    return {"зріст": (профіль or {}).get("зріст")}


                def _сумка(річ, д):
                    if річ.слот != "сумка":
                        return None
                    return (НЕ, "probe_bag") if д.частини["проба_частини"]["зріст"] else (ТАК, "probe_condition")


                ПРАВИЛА = (("K-TST-01", _сумка),)
                '''), encoding="utf-8")
            with mock.patch.object(правила_речі, "__path__", [*правила_речі.__path__, тека]):
                try:
                    частини = правила_речі._частини()
                finally:
                    sys.modules.pop("ядро.правила_речі.проба_частини", None)
        # Частини теки, що вже лежать поруч, — свої: перевіряється порядок за `ЧЕРГА` і ошатність остання.
        self.assertEqual([н for н in частини if н in ("погода", "проба_частини", "ошатність")],
                         ["погода", "проба_частини", "ошатність"])
        self.assertEqual(list(частини)[-1], "ошатність")
        проба = частини["проба_частини"]
        self.assertEqual(проба.ПРАВИЛА[0][0], "K-TST-01")
        with mock.patch.dict(правила_речі.ЧАСТИНИ, {"проба_частини": проба}):
            факти = правила_речі.факти_дня(None, {"зріст": 170})
        self.assertEqual(факти["проба_частини"], {"зріст": 170})
        self.assertEqual(проба.УМОВИ, {"probe_condition": "probe_advice"})


if __name__ == "__main__":
    unittest.main()
