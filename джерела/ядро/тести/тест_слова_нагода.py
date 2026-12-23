"""Слова нагоди й стилю (`слова_правил/нагода.py`) приходять того дня й до тих речей, яких стосуються."""
import json
import unittest
from dataclasses import replace

from ядро import записи_речей, запит, картка, під_день, розбір, слова_правил, суд
from ядро.поняття import Етап, Запит, Образ, Пул, Факт, Ситуація
from ядро.річ import читати
from ядро.слова_правил import нагода
from ядро.тести.тест_н2 import _запис

СПІЛЬНІ = {"K-COMP-02", "K-VAR-01"}
НА_ПУЛІ = {*СПІЛЬНІ, "K-REG-01", "K-INT-04"}  # у `ПУЛ` чужі стилі й жодного джерела інтересу


def _річ(слот, вид, *реєстри, **код):
    стилі = {"register": [{"style": с, "confidence": "high"} for с in реєстри]} if реєстри else {}
    return читати(_запис(f"{слот}-{вид}", слот, мітки_речі={"місце": слот, "повний_запис": True,
                                                          "код": {"kind": вид, **стилі, **код}}))


МІНІМАЛІЗМ = "ж-04516@stolyarchuk.com.ua"
ПУЛ = (_річ("верх", "shirt", "classic"), _річ("низ", "skirt", "boho"), _річ("взуття", "sneakers", "streetwear"))


def _день(стиль=None, етапи=(), виведено=None, **сказала):
    поля = {п: в if isinstance(в, tuple) else Факт(в, "форма") for п, в in сказала.items()}
    день = під_день.день(Ситуація(1, {**поля, **({"етапи": етапи} if етапи else {})}, виведено or {}))
    return replace(день, бажання=({"source": "wishes", "her_wish": {"register": (стиль,)}},)) if стиль else день


def _коди(день, *речі, вид="складання"):
    свої = {с.код for с in нагода.СЛОВА}
    return {п["id"] for п in слова_правил.для(вид, день, речі or ПУЛ) if п["id"] in свої}


def _з_каталогу(ід):
    """Річ каталогу за її справжнім записом."""
    запис = записи_речей.записи()[ід]
    return читати({"id": ід, "слот": запис["місце"], "назва": ід, "мітки_речі": запис})


def _норма(*щаблі, **поля):
    """День, чиї етапи мають ці щаблі ошатності."""
    етапи = tuple(Етап(уривок=щ, частина_дня="day") for щ in щаблі)
    смуги = tuple((н, *_смуга(щ)) for н, щ in enumerate(щаблі))
    return _день(виведено={"смуги_етапів": Факт(смуги, "код", з_чого=("етапи.ошатність",))}, етапи=етапи, **поля)


ВЕЧІР = Етап(уривок="ввечері", частина_дня="evening")


class СловаНагоди(unittest.TestCase):
    def test_звичайний_день_лише_спільні_речення_й_вони_короткі(self):
        день = _день(подія="everyday")
        self.assertEqual(_коди(день), НА_ПУЛІ)
        self.assertEqual(_коди(день, _річ("сукня", "dress", "classic", details=[{"what": "lace"}])), СПІЛЬНІ)
        знаків = sum(len(json.dumps({"id": с.код, "rule": с.мовити(день)})) for с in нагода.СЛОВА if с.код in НА_ПУЛІ)
        self.assertLessEqual(знаків, 850)

    def test_формула_лише_початок_у_кожному_дні(self):
        """K-COMP-07 і K-SYS-09: і тихий день дістає те саме застереження."""
        for день in (_день(), _день(мета="conceal")):
            речення, = [п["rule"] for п in слова_правил.для("складання", день, ПУЛ) if п["id"] == "K-VAR-01"]
            self.assertIn("fit any formula to her words", речення)

    def test_провідний_стиль_лише_коли_стилі_чужі(self):
        """K-REG-01: класику з мінімалізмом корпус змішує вільно, а кросівки athleisure під класичними штанами — цитата."""
        штани, топ, кросівки = map(_з_каталогу, ("ж-00866@maxa.ua", "ж-03586@feelyou.com.ua", "ж-08688@kasandra.ua"))
        мінімалізм = _з_каталогу(МІНІМАЛІЗМ)
        for речі, чужі in (((штани, мінімалізм), False), ((штани, топ), False), ((штани, кросівки), True)):
            коди = _коди(_день(), *речі, вид="ремонт")
            self.assertEqual("K-REG-01" in коди, чужі)
            self.assertIn("K-COMP-02", коди, "K-CRA-02: один фокус — у кожному образі")

    def test_нейтральному_й_гладкому_просить_джерело_інтересу_але_не_тихому_дню(self):
        def слово(день):
            return [п["rule"] for вид in ("складання", "ремонт") for п in слова_правил.для(вид, день, ПУЛ)
                    if п["id"] == "K-INT-04"]

        складання, ремонт = слово(_день())
        self.assertEqual(складання, ремонт)
        self.assertIn("one thing worth looking at", складання)
        сміливе, _ = слово(_день(намір=(Факт("fashion_forward", "форма"),)))
        self.assertIn("two sources of interest, one of them shape or register", сміливе)
        self.assertEqual(слово(_день(мета="conceal")), [])

    def test_образ_із_джерелом_інтересу_про_нього_не_чує(self):
        """K-INT-04 — мінімум: рисунок, рельєф, барва чи оздоба в одязі вже є ним; сміливому наміру треба двох."""
        верх, низ = (_річ(с, в, print="none", surface_prominence="none") for с, в in (("верх", "shirt"), ("низ", "trousers")))
        рубчик = _річ("низ", "skirt", surface_prominence="distinct")
        мереживо = _річ("верх", "blouse", details=[{"what": "lace"}])
        for речі, є in (((верх, низ), True), ((верх, рубчик), False), ((мереживо, низ), False),
                        ((верх, низ, мереживо), True), ((_річ("взуття", "boots"),), False)):
            with self.subTest([р.ід for р in речі]):
                self.assertEqual("K-INT-04" in _коди(_день(), *речі, вид="ремонт"), є)
        сміливий = _день(намір=(Факт("fashion_forward", "форма"),))
        self.assertIn("K-INT-04", _коди(сміливий, верх, рубчик, вид="ремонт"))

    def test_фактура_першою_в_тихій_схемі(self):
        """K-COMP-06: в одноколірному чи стриманому дні гладке поруч із рельєфним; самого лише гладкого мало."""
        гладке = _річ("верх", "blouse", surface="smooth", surface_prominence="none")
        рельєфне = _річ("низ", "skirt", surface="ribbed", surface_prominence="distinct")

        def день(схема=None, **сказала):
            д = _день(**сказала)
            object.__setattr__(д.ситуація, "план_палітри", {"дані": {"scheme": схема}})
            return д

        def слово(д, *речі):
            return [п["rule"] for п in слова_правил.для("складання", д, речі) if п["id"] == "T6-3.5"]
        for назва, д in (("одноколірна", день("тональна")), ("робота", день(подія="work"))):
            with self.subTest(назва):
                речення, = слово(д, гладке, рельєфне)
                self.assertIn("texture first, smooth against raised", речення)
                self.assertIn("before colour or print", речення)
        self.assertEqual(слово(день("нейтрали+акцент"), гладке, рельєфне), [])
        self.assertEqual(слово(день("тональна"), гладке), [], "контрасту фактур нема з чого взяти")

    def test_масштаб_деталей_і_акцент_у_слові_про_фокус(self):
        """K-SIL-06 і K-COMP-05 — частина одного фокусу."""
        фокус, = [п["rule"] for п in слова_правил.для("складання", _день(), ПУЛ) if п["id"] == "K-COMP-02"]
        self.assertIn("keep one scale", фокус)
        self.assertIn("comes twice", фокус)

    def test_подія(self):
        for код, день in (("K-KOH-08", _день(подія="wedding_guest")),
                          ("K-KOH-08", _день(подія="celebration", роль="guest")),
                          ("K-OCC-01", _день(подія="mourning")), ("T5-1", _день(подія="church")),
                          ("T5-5", _день(письмовий_код="festive")), ("K-KOH-05", _день(письмовий_код="cocktail")),
                          ("K-KOH-08", _день(подія="celebration")), ("R-PC-05", _день(подія="job_interview"))):
            with self.subTest(код=код):
                self.assertIn(код, _коди(день))
                self.assertNotIn(код, _коди(_день(подія="work")))
        self.assertIn("K-KOH-08B", _коди(_день(подія="wedding_guest")))
        self.assertNotIn("K-KOH-08B", _коди(_день(подія="celebration")), "біле заборонене лише на весіллі")
        for роль in ("host", "main_person"):
            self.assertNotIn("K-KOH-08", _коди(_день(подія="celebration", роль=роль)))

    def test_заборона_білого_не_для_нареченої_а_без_ролі_умовна(self):
        """K-KOH-08: гостею слово зве лише ту, чию роль гості знає; головна героїня й господиня заборон гості не чують."""
        def слова(**поля):
            return {п["id"]: п["rule"] for п in слова_правил.для("складання", _день(**поля), ПУЛ)
                    if п["id"] in ("K-KOH-08", "K-KOH-08B")}

        for роль in ("main_person", "host"):
            for подія in ("wedding_guest", "celebration"):
                with self.subTest(подія=подія, роль=роль):
                    self.assertEqual(слова(подія=подія, роль=роль), {})
        for роль in ("guest", "close_family"):
            with self.subTest(роль=роль):
                гостя = слова(подія="wedding_guest", роль=роль)
                self.assertTrue(гостя["K-KOH-08"].startswith("As a guest:"))
                self.assertIn("no white or ivory", гостя["K-KOH-08B"])
                self.assertNotIn("If she is a guest", " ".join(гостя.values()))
        без_ролі = слова(подія="wedding_guest")
        self.assertEqual(set(без_ролі), {"K-KOH-08", "K-KOH-08B"})
        for код, речення in без_ролі.items():
            with self.subTest("ролі не названо", код=код):
                self.assertTrue(речення.startswith("If she is a guest"), речення)
        self.assertTrue(слова(подія="celebration")["K-KOH-08"].startswith("If she is a guest"))

    def test_олівець_від_плям_лише_в_картці_світлого_вбрання_з_сумкою(self):
        """т6 §3.7c на записах каталогу: біла чи світла сукня й сумка ввечері або там, де їдять."""
        біла, світла, темна, сумка = map(_з_каталогу, (
            "ж-15359@wearme.ua", "ж-14028@wearme.ua", "ж-11906@theoriginals.com.ua",
            "ж53-5ce1e3f6e11550bb76a6@theoriginals.com.ua"))
        гостя = _день(подія="wedding_guest")
        вечеря = _день(етапи=(replace(ВЕЧІР, місце="restaurant_upscale"),))
        театр = _день(подія="theatre", етапи=(ВЕЧІР,))
        for назва, день, речі, має in (("біла, весілля", гостя, (біла, сумка), True), ("світла, вечеря", вечеря, (світла, сумка), True),
                                       ("театр увечері", театр, (біла, сумка), True), ("без сумки", гостя, (біла,), False),
                                       ("темна", гостя, (темна, сумка), False),
                                       ("колір невідомий", гостя, (_річ("сукня", "dress"), сумка), False),
                                       ("робота", _день(подія="work"), (біла, сумка), False)):
            with self.subTest(назва):
                self.assertEqual("T6-3.7C" in _коди(день, *речі, вид="опис"), має)
                for вид in ("складання", "ремонт", "вибір"):
                    self.assertNotIn("T6-3.7C", _коди(день, *речі, вид=вид))
        слово, = [п["rule"] for п in слова_правил.для("опис", гостя, (біла, сумка)) if п["id"] == "T6-3.7C"]
        self.assertIn("stain-remover pen", слово)
        self.assertLessEqual(len(слово), 160)

    def test_запит_тексту_картки_несе_олівець_а_її_перевірка_пораду_приймає(self):
        сукня, сумка = map(_з_каталогу, ("ж-15359@wearme.ua", "ж53-5ce1e3f6e11550bb76a6@theoriginals.com.ua"))
        день = Ситуація(1, {"подія": Факт("wedding_guest", "форма")})
        рядки = tuple({"н": f"#{н}", "ід": р.ід, "за": None} for н, р in enumerate((сукня, сумка), 1))
        кандидати = Пул(1, 1, день.версія, речі=рядки, записи={"#1": сукня, "#2": сумка})
        образ = Образ("о1", 1, "модель", день.версія, речі=рядки, номер="o1")
        вирок = суд.судити(образ, день, кандидати, {})
        готова = картка.зібрати(образ, вирок, None, кандидати, (), ситуація=день)
        межа = запит.межа_картки(готова, день, записи=кандидати.записи)
        опис = запит.запит("опис", кандидати, день, {}, образи=(образ,), вироки={образ.ід: вирок}, без_фото=True,
                           текстова_межа=межа, модель={"мова_картки": "uk"})
        self.assertIsInstance(опис, Запит)
        тіло = json.loads(опис.модель["messages"][0]["content"])
        self.assertIn("T6-3.7C", {п["id"] for п in тіло["style_rules"]})
        номер, = [н for н, ф in тіло["facts"].items() if ф["state"] == "item" and ф.get("slot") == "bag"]
        порада = "Поклади олівець від плям у {%s:чорну сумку}." % номер
        суджене = межа.судити({"text": [], "advice": [{"about": {номер: "item"}, "says": порада}], "unknown": []})
        self.assertIn("олівець від плям", " ".join(р["says"] for р in розбір._поради(межа, суджене["advice"])))

    def test_вечір_і_чорний_костюм_окремого_слова_не_мають(self):
        """K-KOH-06: щабель вечора дає драбина, а весілля надбавки не має зовсім. K-MEN-13 — чоловіче правило."""
        костюм = _з_каталогу("ж-05570@feelyou.com.ua")
        for день in (_день(подія="date", етапи=(ВЕЧІР,)), _день(подія="wedding_guest", етапи=(ВЕЧІР,)), _день(подія="work")):
            правила = " ".join(п["rule"] for п in слова_правил.для("складання", день, (костюм, *ПУЛ)))
            self.assertNotIn("dressier than by day", правила)
            self.assertNotIn("full black suit", правила)

    def test_похорон_без_жесту_злама_й_вишиванки(self):
        """Записаний похорон (ж2_похорон_срібло): у зрізі було намисто з етномотивом, і слово веліло зробити вишиту річ фокусом."""
        намисто, блуза = _з_каталогу("ж-13345@nyni.shop"), _річ("верх", "blouse", "classic")
        день = _норма("neat", подія="mourning", намір=(Факт("statement", "форма"),))
        худі = _з_каталогу("ж53-2f24b22a1508037cfe8a@tm-beart.com")
        for вид in ("складання", "ремонт", "вибір", "опис"):
            коди = _коди(день, намисто, блуза, худі, вид=вид)
            self.assertIn("K-OCC-01-CARD" if вид == "опис" else "K-OCC-01", коди)
            self.assertFalse(коди & {"K-CRA-03", "K-REG-22", "K-MEN-24", "K-KOH-03", "T3-22"}, коди)

    def test_жест_носіння_один_у_кожному_дні_крім_строгого_й_спорту(self):
        """K-CRA-03 і K-CRA-05: невідомий щабель і ошатний вечір слово дістають; спорт, строга норма, жалоба й храм — ні."""
        слово, = [с for с in нагода.СЛОВА if с.код == "K-CRA-03"]
        self.assertIn("at most one", слово.текст)
        йога, вечеря = Етап(уривок="йога", місце="sport"), Етап(уривок="вечеря", місце="restaurant_casual")
        for назва, день, є in (("neat", _норма("neat"), True), ("побачення", _норма("smart", подія="date"), True),
                               ("різні етапи", _норма("neat", "formal"), True), ("щабель невідомий", _день(), True),
                               ("йога й вечеря", _день(етапи=(йога, вечеря)), True), ("йога", _день(етапи=(йога,)), False),
                               ("спорт", _день(подія="sport"), False), ("formal", _норма("formal"), False),
                               ("very_smart", _норма("very_smart"), False), ("храм", _норма("neat", подія="church"), False),
                               ("жалоба", _день(подія="mourning"), False)):
            with self.subTest(назва):
                self.assertEqual("K-CRA-03" in _коди(день, вид="ремонт"), є)
        for назва, день, є in (("formal", _норма("formal"), True), ("very_smart", _норма("very_smart"), True),
                               ("співбесіда", _норма("formal", подія="job_interview"), True), ("neat", _норма("neat"), False),
                               ("різні етапи", _норма("neat", "formal"), False), ("щабель невідомий", _день(), False),
                               ("жалоба", _норма("formal", подія="mourning"), False),
                               ("храм", _норма("formal", подія="church"), False)):
            with self.subTest("строго: " + назва):
                self.assertEqual("K-CRA-03B" in _коди(день, вид="ремонт"), є)
                self.assertEqual("K-CRA-03B" in _коди(день, _річ("сукня", "dress"), вид="ремонт"), False)

    def test_танці_лише_там_де_запис_мовчить(self):
        день = _день(рух="dance")
        self.assertIn("K-PUR-03", _коди(день, _річ("сукня", "dress")))
        self.assertNotIn("K-PUR-03", _коди(день, _річ("сукня", "dress", length="above_knee")))
        self.assertNotIn("K-PUR-03", _коди(_день(), _річ("сукня", "dress")))

    def test_стиль_який_вона_назвала(self):
        слова = {"classic": {"K-REG-10", "R-SYN-02"}, "minimalism": {"K-REG-11", "R-SYN-02"}, "preppy": {"K-REG-12"},
                 "streetwear": {"K-REG-13"}, "workwear": {"K-REG-14"}, "athleisure": {"K-REG-15"},
                 "romantic": {"K-REG-16"}, "boho": {"K-REG-17"}, "rock_grunge": {"K-REG-18"},
                 "quiet_luxury": {"K-REG-19", "R-SYN-02"}, "gorpcore": {"K-REG-20"},
                 "dramatic": {"K-REG-21"}, "ukrainian_ethno": {"K-REG-22"}}
        for стиль, коди in слова.items():
            with self.subTest(стиль=стиль):
                є = _коди(_день(стиль))
                self.assertEqual(є - НА_ПУЛІ, коди)
                self.assertNotIn("K-REG-01", є, "веде названий нею")
                self.assertFalse(_коди(_день(стиль, подія="mourning")) & коди, "барви жалоби дає K-OCC-01")

    def test_вишита_річ_у_складеному_образі(self):
        """K-REG-22: без її слова пул з вишиванкою нічого не велить, а складений образ із нею — тримає один фокус."""
        вишиванка = _з_каталогу("ж-01706@ricamare.com.ua")
        self.assertFalse(_коди(_день(), вишиванка, *ПУЛ) & {"K-REG-22", "K-MEN-24"})
        self.assertIn("K-MEN-24", _коди(_день(), вишиванка, *ПУЛ, вид="ремонт"))
        self.assertNotIn("K-MEN-24", _коди(_день(), *ПУЛ, вид="ремонт"))
        лосини = _з_каталогу("ж53-7b24c2863eff2d09ac4f@pitaya.ua")
        for вид in ("ремонт", "опис"):
            self.assertNotIn("K-MEN-24", _коди(_день(), лосини, вид=вид), "етностиль без вишивки")

    def test_сміливий_намір_і_дрес_код(self):
        намір = (Факт("fashion_forward", "форма"),)
        self.assertTrue({"K-KOH-03", "K-CRA-08"} <= _коди(_день(намір=намір)))
        self.assertNotIn("K-KOH-03", _коди(_день(намір=намір, письмовий_код="black_tie")))
        self.assertFalse({"K-KOH-03", "K-CRA-08"} & _коди(_день(намір=(Факт("comfort_first", "форма"),))))

    def test_скасований_намір_слів_не_дає(self):
        """Новіше слово зняло сміливий намір (`намір.чинні`): слова про нього мовчать у всіх частинах."""
        сміливі = {"K-KOH-03", "K-CRA-08", "T3-22", "K-ACC-13"}
        for був, став in (("statement", "conventional"), ("fashion_forward", "context_optimal")):
            день = _день(намір=(Факт(був, "форма"), Факт(став, "форма")))
            self.assertFalse(сміливі & {п["id"] for п in слова_правил.для("складання", день, ПУЛ)}, (був, став))
        знов = _день(намір=(Факт("conventional", "форма"), Факт("fashion_forward", "форма")))
        self.assertTrue(сміливі - {"K-ACC-13"} <= {п["id"] for п in слова_правил.для("складання", знов, ПУЛ)})

    def test_слово_господаря_за_кожного_письмового_коду(self):
        """K-KOH-05: складники — лише кодів, які має корпус; слово господаря веде всюди."""
        for код, складники in (("cocktail", True), ("smart_casual", True), ("black_tie_optional", False), ("festive", False),
                               ("semi_formal", False), ("casual", False), ("creative_black_tie", False)):
            with self.subTest(код=код):
                коди = _коди(_день(письмовий_код=код))
                self.assertIn("K-KOH-05B", коди)
                self.assertEqual("K-KOH-05" in коди, складники)
        self.assertNotIn("K-KOH-05B", _коди(_день()))

    def test_довжина_рукавички_до_рукава_лише_у_вечірньому_коді(self):
        рукавички = _річ("рукавички", "gloves")
        self.assertIn("K-GLV-02", _коди(_день(письмовий_код="black_tie"), рукавички))
        self.assertNotIn("K-GLV-02", _коди(_день(письмовий_код="cocktail"), рукавички))
        self.assertNotIn("K-GLV-02", _коди(_день(письмовий_код="black_tie")))

    def test_кілька_цілей(self):
        self.assertIn("T8-E.3", _коди(_день(мета="express", мета_зони=Факт(("hips",), "форма"))))
        self.assertNotIn("T8-E.3", _коди(_день(мета="express")))
        сміливо = (Факт("statement", "форма"),)
        self.assertIn("T8-E.3", _коди(_день(намір=сміливо, мета_важливо=Факт(("comfort",), "форма"))))
        self.assertNotIn("T8-E.3", _коди(_день(намір=сміливо, мета="express")), "помітність — одна ціль")

    def test_багато_ходить_і_кросівки(self):
        self.assertIn("T6-3.3", _коди(_день(рух="walk_a_lot")))
        for стиль in ("athleisure", "streetwear", "gorpcore"):
            self.assertNotIn("T6-3.3", _коди(_день(стиль, рух="walk_a_lot")), "кросівки там свої")
        self.assertNotIn("T6-3.3", _коди(_день(рух="walk_a_lot"), _річ("взуття", "loafers")))
        кросівки = _з_каталогу("ж-08688@kasandra.ua")
        self.assertNotIn("T6-3.3", _коди(_день(подія="work"), кросівки))
        self.assertIn("T6-3.3", _коди(_день(подія="work"), replace(кросівки, чия="її")), "її власна пара")

    def test_взуття_іншого_стилю_не_вада(self):
        """T6-3.2B: кросівки під класичними штанами можуть бути задумом; за дрес-коду — ні."""
        штани, кросівки = _з_каталогу("ж-00866@maxa.ua"), _з_каталогу("ж-08688@kasandra.ua")
        self.assertIn("T6-3.2B", _коди(_день(), штани, кросівки, вид="ремонт"))
        self.assertNotIn("T6-3.2B", _коди(_день(письмовий_код="cocktail"), штани, кросівки, вид="ремонт"))
        self.assertNotIn("T6-3.2B", _коди(_день(), штани, _річ("взуття", "loafers", "minimalism"), вид="ремонт"))
        for стиль, взуття, низ in (("athleisure", "ж-09475@favoriteshoes.com.ua", "athleisure"),
                                   ("streetwear", "ж-09947@emmeliedelage.com", "streetwear"),
                                   ("romantic", "ж53-7c7a050d70fae341d2d2@theoriginals.com.ua", "romantic")):
            речі = _річ("низ", "trousers", низ), _з_каталогу(взуття)
            self.assertIn("T6-3.2B", _коди(_день(), *речі, вид="ремонт"))
            self.assertNotIn("T6-3.2B", _коди(_день(стиль), *речі, вид="ремонт"), "її стиль це взуття забороняє")

    def test_сукня_ошатніша_за_день_лише_у_складеному(self):
        """T6-3.4C: сукня, чий проміжок починається зі щабля дня, якраз доречна, і опускати її не треба."""
        сукня = _з_каталогу("ж-00656@alot.com.ua")
        self.assertIn("T6-3.4C", _коди(_норма("neat"), сукня, вид="ремонт"))
        self.assertNotIn("T6-3.4C", _коди(_норма("smart"), сукня, вид="ремонт"))
        self.assertNotIn("T6-3.4C", _коди(_норма("neat"), сукня))

    def test_спокійна_зовнішність(self):
        """T6-3.5: контраст обличчя невисокий — цікаве може нести одяг; яскравий макіяж, тихий чи сміливий намір — ні.
        Певно високий — веде вона, а одяг простіший; на межі з середнім чи без портрета про це мовчимо."""
        from ядро.тести.тест_її_барви import _день as з_портретом, _профіль

        def день(волосся, шкіра="light", **сказала):
            д = _день(**сказала)
            риси, _ = з_портретом(_профіль(skin_depth=шкіра, hair_depth=волосся))
            object.__setattr__(д.ситуація, "риси_портрета", риси)
            return д

        цікаві = (_річ("верх", "blouse", details=[{"what": "lace"}]),)
        self.assertIn("T6-3.5", _коди(день("light"), *цікаві))
        self.assertFalse({"T6-3.5", "K-INT-04"} <= _коди(день("light")), "те саме речення двічі не йде")
        self.assertNotIn("T6-3.5", _коди(_день(), *цікаві), "портрета нема")
        for назва, д in (("контраст", день("very_deep")), ("тихо", день("light", мета="conceal")),
                         ("сміливо", день("light", намір=(Факт("statement", "форма"),))),
                         ("губи", день("light", макіяж={"рівень": "bold"})),
                         ("траур", день("light", подія="mourning"))):
            with self.subTest(назва):
                self.assertNotIn("T6-3.5", _коди(д, *цікаві))
        self.assertIn("T6-3.5B", _коди(день("very_deep", "very_light")))
        for назва, д in (("низький", день("light")), ("на межі", день("very_deep")), ("портрета нема", _день()),
                         ("сміливо", день("very_deep", "very_light", намір=(Факт("statement", "форма"),))),
                         ("траур", день("very_deep", "very_light", подія="mourning"))):
            with self.subTest(назва):
                self.assertNotIn("T6-3.5B", _коди(д))

    def test_позначка_блиску_лише_вдень(self):
        блиск = _річ("сукня", "dress", shine="sparkly")
        день, вечір = (_день(виведено={"світло": Факт(с, "код", з_чого=("етапи",))}) for с in ("daylight", "evening"))
        for д, річ, є in ((день, блиск, True), (вечір, блиск, False), (_день(), блиск, False),
                          (день, _річ("сукня", "dress", shine="matte"), False), (день, _річ("сукня", "dress"), False),
                          (день, _річ("взуття", "shoes", shine="mirror"), False)):
            with self.subTest(річ=річ.ід, є=є):
                self.assertEqual("evening shine by day" in слова_правил.позначки(д, річ), є)


def _смуга(щабель):
    from ядро.драбина import смуга_щабля

    return смуга_щабля(щабель)


if __name__ == "__main__":
    unittest.main()
