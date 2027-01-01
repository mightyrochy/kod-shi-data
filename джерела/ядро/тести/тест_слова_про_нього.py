"""Запит про чоловіка — той самий запит іншим займенником (`слова_про_нього`, #7493). Без викликів моделі."""
import ast
import json
import re
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import внутрішня_мова
import міст_оцінка
import мовний_шар
import слова_про_нього as про_нього
import ядро
from ядро import протокол, слова_правил
from ядро.місце_речі import ЙОГО_СЛОТИ, НОВІ_СЛОТИ
from ядро.тести import обвязка, тест_котре_вбрання as вбрання
from ядро.тести.тест_н2 import _складений_каталог
from ядро.тести.тест_н3 import _складач

_ЖІНОЧЕ = re.compile(r"(?<![A-Za-z_])(?:she|hers?|herself|wom[ae]n)(?![A-Za-z_])", re.IGNORECASE)
_ЙОГО_МІСЦЯ = {НОВІ_СЛОТИ[с] for с in ЙОГО_СЛОТИ}
_КОД = re.compile(r"(?<![A-Za-z0-9_])[a-z0-9]*(?:_[a-z0-9]+)+(?![A-Za-z0-9_])")
# Де слова людини, моделі чи крамниці: там «she» лишається, бо може бути про іншу людину.
_ДАНІ = {"text", "record", "name", "description", "her_day_in_words", "his_day_in_words", "previous_answer", "words", "quote"}
# «her» після таких дієслів буває і «him», і «his»; перед такими словами — теж. Пара (слово до, слово після) тут — прочитане
# «his»; де має бути «him», вислів стоїть у `слова_про_нього._ВИСЛОВИ`.
_ДВОЗНАЧНІ_ДО = set("give gives let lets make makes keep keeps help helps ask asks tell tells show shows offer offers suit "
                    "suits flatter flatters serve serves leave leaves advise bring brings save saves put push warn remind "
                    "spare send sends answer answers lend teach allow".split())
_ДВОЗНАЧНІ_ПІСЛЯ = set("best better first last right warm warmer taller slimmer longer lower higher more less most all "
                       "one two".split())
_ПРОЧИТАНО = {
    ("advise", "belt"), ("answer", "latest"), ("answer", "question"), ("answers", "question"), ("give", "words"),
    ("keep", "comfort"), ("keep", "word"), ("serve", "day"), ("serve", "intent"), ("serves", "words"),
    ("shows", "exactly"), ("shows", "palette"), ("suit", "body"), ("suit", "day"), ("for", "longer"),
    ("suits", "hair"), ("suits", "face"), ("suit", "face"), ("suit", "contrast"), ("suits", "scale"), ("suit", "olive"),
    ("suits", "jewellery"), ("suits", "wrist"), ("answer", "new"), ("keeps", "name"), ("keeps", "word"), ("suit", "occasion"), ("keeps", "legs")}


def _сталі():
    """Кожен сталий рядок ядра й інструментів розмови з його місцем, без описів функцій."""
    корінь = Path(ядро.__file__).parent

    def рядки(значення):
        if isinstance(значення, str):
            yield значення
        elif isinstance(значення, (list, dict)):
            for в in значення.values() if isinstance(значення, dict) else значення:
                yield from рядки(в)

    for файл in ("запити", "ситуація_v1"):
        for текст in рядки(json.loads((корінь / "дані" / f"{файл}.json").read_text(encoding="utf-8"))):
            yield файл, текст
    файли = [ф for ф in корінь.rglob("*.py") if "тести" not in ф.parts]
    поза_ядром = ("внутрішня_мова", "conversation_tools", "мовний_шар", "людський_вихід", "річ_з_фото")
    for файл in (*файли, *(корінь.parent / f"{ім}.py" for ім in поза_ядром)):
        дерево = ast.parse(файл.read_text(encoding="utf-8"))
        описи = {id(в.value) for в in ast.walk(дерево) if isinstance(в, ast.Expr)}
        for в in ast.walk(дерево):
            if isinstance(в, ast.Constant) and isinstance(в.value, str) and id(в) not in описи:
                yield файл.name, в.value


def _указівки(значення, ключ=None):
    if isinstance(значення, dict):
        for к, в in значення.items():
            yield к
            yield from _указівки(в, к)
    elif isinstance(значення, list):
        for в in значення:
            yield from _указівки(в, ключ)
    elif isinstance(значення, str) and ключ not in _ДАНІ:
        yield значення


class Слова(TestCase):
    def test_займенники(self):
        for про_неї, очікую in (
                ("She sees her day herself; the choice is hers.", "He sees his day himself; the choice is his."),
                ("Pick what suits her and her body. Tell her that.", "Pick what suits him and his body. Tell him that."),
                ("a woman's note, talking with a woman", "a man's note, talking with a man"),
                ("A look that serves her better; suits her best.", "A look that serves him better; suits him best."),
                ("her_things are her own; she_means, rejected_by_her", "his_things are his own; he_means, rejected_by_his"),
                ("Її день — f1: що їй до речі. Вона назвала сама; чого вона не назвала.",
                 "Його день — f1: що йому до речі. Він назвав сам; чого він не назвав."),
                ("не переказуй їй («ти хотіла…»); скажи, що ти її почула", "не переказуй йому («ти хотів…»); скажи, що ти його почула"),
                ("річ із forms: ні її виду, на її місці; вона її має й показала; усе, що вона вдягла",
                 "річ із forms: ні її виду, на її місці; він її має й показав; усе, що він вдяг"),
                ("головної речі образу: що в ній таке; порада: скажи її просто", "головної речі образу: що в ній таке; порада: скажи її просто"),
                ("7 is not here; ids: її-ф1, її-с2", "7 is not here; ids: її-ф1, її-с2"),
                ("sheer, there, other, womenswear", "sheer, there, other, womenswear")):
            with self.subTest(про_неї=про_неї):
                self.assertEqual(про_нього.вказівка(про_неї), очікую)

    def test_речення_ядра_до_нього(self):
        for до_неї, очікую in (
                ("Ти просила перли, а тут прикрас немає.", "Ти просив перли, а тут прикрас немає."),
                ("відповідність нагоді: ти її не назвала", "відповідність нагоді: ти її не назвав"),
                ("те, від чого ти відмовилась", "те, від чого ти відмовився"),
                ("ти змогла, ти вдягла, ти йшла", "ти зміг, ти вдяг, ти йшов"),
                ("поєднання кольорів обрала ти або стилістка", "поєднання кольорів обрав ти або стилістка"),
                ("вона намокне; біла сукня", "вона намокне; біла сукня")):
            with self.subTest(до_неї=до_неї):
                self.assertEqual(про_нього.до_нього({"слова": [до_неї]}), {"слова": [очікую]})

    def test_чужі_слова_лишаються(self):
        """Дружина в його реченні — не він."""
        слова = "My wife said she wants her dress; вона просила, ти хотіла"
        тіло = {"task": {"rules": ["She wears it."]}, "conversation": [{"who": "her", "text": слова}],
                "her_things": [{"name": "Her Studio coat", "record": "for her"}], "her_day_in_words": слова,
                "facts": {"f1": {"why": слова}}, "retry": {"reason": "ask her", "previous_answer": {"her_wish": слова}},
                "pool": {"cols": ["name", "notes"], "rows": [["Her coat", ["warm for her"]]]}}
        self.assertEqual(про_нього.тіло(тіло), {
            "task": {"rules": ["He wears it."]}, "conversation": [{"who": "him", "text": слова}],
            "his_things": [{"name": "Her Studio coat", "record": "for her"}], "his_day_in_words": слова,
            "facts": {"f1": {"why": слова}}, "retry": {"reason": "ask him", "previous_answer": {"his_wish": слова}},
            "pool": {"cols": ["name", "notes"], "rows": [["Her coat", ["warm for him"]]]}})

    def test_інша_стать_це_інша_людина(self):
        """Чого в каталозі профілю нема: у її профілі — речей чоловікові, у його — жінці."""
        правило, = [т for ф, т in _сталі() if ф == "запити" and "Only two requests" in т]
        її, його = правило, про_нього.вказівка(правило)
        self.assertIn("any thing for a man, whoever he is to her (the shops here hold only women's things)", її)
        self.assertIn("any thing for a woman, whoever she is to him (the shops here hold only men's things)", його)
        self.assertIn("A single thing for another man is neither", його)

    def test_коди_вертаються(self):
        відповідь = json.dumps({"tool": "mark_her_thing", "hers": True, "who": "her", "her_wish": "she_means", "reply": "Ось"})
        про_нього_ = json.dumps(про_нього.тіло(json.loads(відповідь)))
        self.assertNotIn("her", про_нього_)
        self.assertEqual(про_нього.відповідь(про_нього_), відповідь)

    def test_жодна_назва_ядра_не_збігається_з_чоловічою(self):
        """Інакше відповідь повернула б ядру чужий код."""
        чужі = {код for _, текст in _сталі() for код in _КОД.findall(текст) if {"his", "him", "he", "man", "men"} & set(код.split("_"))}
        self.assertEqual(чужі, set())

    def test_двозначне_her_прочитано(self):
        """Нове місце, де «her» може бути і «him», і «his»: прочитай речення. «His» — додай пару до `_ПРОЧИТАНО`, «him» —
        вислів до `слова_про_нього._ВИСЛОВИ`."""
        непевні = set()
        for файл, текст in _сталі():
            текст = про_нього._ВИСЛІВ.sub(" ", текст)
            for м in re.finditer(r"([A-Za-z]+)[^A-Za-z]{1,2}[Hh]er +([A-Za-z]+)", текст):
                пара = (м[1].lower(), м[2].lower())
                if ((пара[0] in _ДВОЗНАЧНІ_ДО and пара[1] not in про_нього._НЕ_ІМЕННИК and пара[1] != "own"
                     or пара[1] in _ДВОЗНАЧНІ_ПІСЛЯ) and пара not in _ПРОЧИТАНО):
                    непевні.add((файл, *пара, текст[max(0, м.start() - 30):м.end() + 30]))
        self.assertEqual(непевні, set())


def без_свого(запити):
    """Запити без того, що чоловікові своє за змістом, а не займенником: шкали розмірів і слів, якими він називає річ (у
    формі відповіді розмови й правилах читання розміру), та місць образу й видів доповнень. Їх звіряють
    `тест_чоловічі_розміри`, `тест_чоловічі_види_в_розмові`, `тест_місця_чоловіка` і `тест_заміна_місця_чоловіка`."""
    вихід = json.loads(json.dumps(list(запити)))
    for вид, модель in вихід:
        if вид not in ("розмова", "розмір", "складання", "ремонт", "перелік"):
            continue
        з, = модель["messages"]
        тіло = json.loads(з["content"])
        if вид == "розмір":
            del тіло["task"]["rules"]
        elif вид == "перелік":
            річ, = тіло["task"]["answer_schema"]["items"]
            річ["slot"] = [м for м in річ["slot"].split("|") if м not in _ЙОГО_МІСЦЯ]
        elif вид == "розмова":
            for договір in (модель["response_format"]["json_schema"]["schema"], тіло["task"]["answer_schema"]):
                del договір["$defs"]["size"], договір["$defs"]["item_record"]
        else:
            тіло["kinds_missing"] = [м for м in тіло["kinds_missing"] if м not in _ЙОГО_МІСЦЯ]
        if вид == "складання":
            del тіло["addition_kinds"]
            for договір in (модель["response_format"]["json_schema"]["schema"], тіло["answer_schema"]):
                del договір["properties"]["outfits"]["items"]["properties"]["additions"]["items"]["properties"]["kind"]["enum"]
        з["content"] = json.dumps(тіло)
    return вихід


class Запити(TestCase):
    def _збір(self, хто):
        # `мова_картки` просить пояснення образу; самої відповіді на нього не даємо — досить запиту.
        вхід = обвязка.вхід_с5(розмова="про нього", каталог=_складений_каталог(), факти={"подія": "everyday"},
                              профіль={"sex": хто} if хто else {}, модель={"мова_картки": "uk"})
        _, журнал = обвязка.прогнати(
            протокол, вхід, lambda з: {"збій": {"вид": "timeout"}} if з["вид"] in ("текст_картки", "опис") else _складач(з))
        return [(з["вид"], з["модель"]) for з in журнал["запити"]]

    def _розмова(self, хто):
        голос, запис = (протокол.розмова({"репліки": [{"хто": "вона", "текст": "завтра йдемо з дружиною, вона буде в сукні"}],
                                         "дата": "2026-12-27", "ситуація": None, "сказано": сказано,
                                         "профіль": {"мірки": {"зріст": 170}, **({"sex": хто} if хто else {})}})["запити"][0]
                       for сказано in (None, "Гарний план."))
        return [("голос", голос["модель"]), (запис["вид"], запис["модель"])]

    def _розмір(self, хто):
        з, = протокол.розмір({"слова": "M, взуття 43", **({"sex": хто} if хто else {})})["запити"]
        return [(з["вид"], з["модель"])]

    def test_жінці_той_самий_а_чоловікові_про_нього(self):
        for запити in (self._збір, self._розмова, self._розмір):
            with self.subTest(запити=запити.__name__):
                жіночі, чоловічі = запити(None), запити("man")
                self.assertEqual(запити("woman"), жіночі)
                self.assertEqual([в for в, _ in чоловічі], [в for в, _ in жіночі])
                # Різне за позначкою `кому` каже `тест_стать`; тут — що спільне про нього те саме.
                with patch.multiple(слова_правил, **{назва: tuple(с for с in getattr(слова_правил, назва) if с.кому is None)
                                                     for назва in ("СЛОВА", "ПОЗНАЧКИ")}):
                    self.assertEqual(без_свого(запити("man")),
                                     без_свого((в, про_нього.запит("розмова" if в == "голос" else в, м)) for в, м in запити(None)))
                for вид, модель in чоловічі:
                    тіла = [json.loads(п["content"]) for п in модель["messages"]] + [модель.get("response_format")]
                    вказівки = (т.replace(про_нього.ВІН["en"], "") for т in _указівки(тіла))   # там і про саму стилістку
                    # Річ іншій жінці (дружині, мамі) — не про нього: лише цей вислів
                    лишилось = {т for т in вказівки if _ЖІНОЧЕ.search(т.replace(про_нього._ІНША_СТАТЬ[1], "")) or re.search("(?:^|_)(?:her|she)(?:_|$)", т)}
                    self.assertEqual((вид, лишилось), (вид, set()))

    def test_українською_до_нього_в_його_роді(self):
        for вид, модель in (*self._збір("man"), *self._розмова("man")):
            роль = json.loads(модель["messages"][0]["content"])["task"].get("role", "")
            with self.subTest(вид=вид):
                self.assertEqual("«готовий»" in роль, вид in ("голос", "розмова", "опис", "текст_картки"))

    def test_відповідь_про_нього_ядро_читає_як_свою(self):
        """Ті самі образи з тих самих відповідей: коди повернулись, склад не змінився."""
        вхід = обвязка.вхід_с5(розмова="про нього", каталог=_складений_каталог(), факти={"подія": "everyday"})

        def про_нього_складач(з):
            жіночий = {**з, "модель": json.loads(про_нього.відповідь(json.dumps(з["модель"], ensure_ascii=False)))}
            відп = _складач(жіночий)
            return {**відп, "текст": json.dumps(про_нього.тіло(json.loads(відп["текст"])), ensure_ascii=False)} if "текст" in відп else відп

        def склади(профіль, складач):
            вихід, _ = обвязка.прогнати(протокол, {**вхід, "профіль": профіль}, складач)
            return [[р.get("ід") or р.get("id") for р in к.get("речі", ())] for к in вихід["картки"]]

        жінці = склади({}, _складач)
        self.assertTrue(any(жінці))
        self.assertEqual(склади({"sex": "man"}, про_нього_складач), жінці)


class ПовзПротокол(TestCase):
    """Переклад і оцінка образу з фото складає міст, а не ядро."""

    @staticmethod
    def _міст(міст, **вхід):
        return json.loads(міст(json.dumps(вхід, ensure_ascii=False)))

    def _промпт(self, міст, хто, **вхід):
        return self._міст(міст, **вхід, **({"sex": хто} if хто else {}))["промпт"]

    def _запити(self, хто):
        """{назва: промпт}: кожен переклад, який кличе показ, і кожен вид питання про фото."""
        мова, оцінка = мовний_шар.мова, міст_оцінка.оцінка
        вид = sorted(внутрішня_мова.ВИДИ_ПОВІДОМЛЕНЬ)[0]
        суд = {"крок": "оцінка_промпт", "фото": [{"ід": "ф1"}, {"ід": "ф2"}]}
        перше, друге = вбрання._суд(вбрання.ПЕРШЕ), вбрання._суд(вбрання.ДРУГЕ)
        питання = {"free_text": "Котре вдаліше?", "lang": "uk"}
        return {назва: self._промпт(міст, хто, **вхід) for назва, міст, вхід in (
            ("тексти", мова, {"тексти": {"а": "The coat follows the waist."}}),
            ("повідомлення", мова, {"повідомлення": {
                str(н): {"kind": вид, "statements": [{"code": код, "choice": "her"}]} for н, код in enumerate(внутрішня_мова.ЗАЯВИ)}}),
            ("коментар", мова, {"вхід": "verdict_comment", "слова": "стара", "речі": [{"id": "a·1", "слот": "сукня", "назва": "сукня"}]}),
            ("перелік", мова, {"вхід": "review_items_fix", "слова": "це не сорочка", "контекст": {"items": []}}),
            ("питання", мова, {"вхід": "question", "слова": "пасує?"}),
            ("хід", мова, {"розмова": {"нове": "на побачення", "історія": []}, "сценарій": {}, "профіль": {}}),
            ("плитки", мова, {"розмова": {"історія": []}, "сценарій": {"нагода": "театр"}, "профіль": {}}),
            ("речі", оцінка, {"крок": "речі_промпт", "фото": [{"ід": "ф1", "ширина": 3, "висота": 4}]}),
            ("оцінка", оцінка, {**суд, "суд": перше, "питання": питання}),
            ("допит", оцінка, {**суд, "суд": перше, "питання": питання, "розмова": [{"question": "Гарно?", "answer": "Так."}]}),
            ("котре", оцінка, {**суд, "вбрання": [перше, друге], "питання": питання}))}

    def test_жінці_той_самий_а_чоловікові_про_нього(self):
        жіночі, чоловічі = self._запити(None), self._запити("man")
        self.assertEqual(self._запити("woman"), жіночі)
        for назва, промпт in чоловічі.items():
            with self.subTest(назва=назва):
                self.assertNotEqual(промпт, жіночі[назва])
                текст = re.sub("Говорить стилістка — одна жінка", "", промпт)
                self.assertEqual(sorted(set(_ЖІНОЧЕ.findall(текст))), [])
                self.assertEqual(re.findall("[Жж]інк[аиу]|жінці", текст), [])
                self.assertEqual("«готовий»" in промпт, назва in ("тексти", "повідомлення", "оцінка", "допит", "котре"))

    def test_заяви_й_їхні_визначення_звуться_однаково(self):
        указівки, дані = self._запити("man")["повідомлення"].split("ПОВІДОМЛЕННЯ:\n")
        for заява in json.loads(дані):
            self.assertIn(f"\n- {заява['code']} — ", указівки)
            self.assertEqual((заява["choice"], заява["recipient"] == "woman"), ("him", False))

    def test_його_тексти_на_переклад_дослівно(self):
        тексти = {"а": "She gave her coat to him", "б": "вона обрала"}
        промпт = self._промпт(мовний_шар.мова, "man", тексти=тексти)
        self.assertEqual(json.loads(промпт.split("ТЕКСТИ:\n")[1]), {"1": тексти["а"], "2": тексти["б"]})

    def test_відповідь_читається_кодами_ядра(self):
        вхід = {"вхід": "question", "слова": "пасує?"}
        відповідь = {"question": {"free_text": "пасує?", "lang": "uk"}, "question_about": "look"}
        self.assertEqual(self._міст(мовний_шар.мова, **вхід, sex="man", відповідь_моделі=json.dumps(відповідь)),
                         self._міст(мовний_шар.мова, **вхід, відповідь_моделі=json.dumps(відповідь)))
        for ключ, з in (("відповідь_моделі", '{"her_wish": 1}'), ("відповіді_шару", [{"відповідь_моделі": '{"her_wish": 1}'}])):
            його = {"sex": "man", ключ: json.loads(json.dumps(з).replace("her_wish", "his_wish"))}
            self.assertEqual(json.loads(про_нього.крок(його, json.dumps))[ключ], з)
