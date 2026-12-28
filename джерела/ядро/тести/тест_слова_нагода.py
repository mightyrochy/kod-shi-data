"""Слова нагоди й стилю (`слова_правил/нагода.py`) приходять того дня й до тих речей, яких стосуються."""
import json
import unittest
from dataclasses import replace
from pathlib import Path

from ядро import запит, картка, під_день, пул, розбір, слова_правил, суд
from ядро.поняття import Етап, Запит, Образ, Пул, Факт, Ситуація
from ядро.слова_правил import нагода
from ядро.стать import ЖІНКА, ЧОЛОВІК
from ядро.тести.записи_проб import барва, місце_слота, речі_проб, річ_запису

СПІЛЬНІ = {"K-COMP-02", "K-VAR-01"}
НА_ПУЛІ = {*СПІЛЬНІ, "K-REG-01", "K-INT-04"}  # у `ПУЛ` чужі стилі й жодного джерела інтересу


def _річ(рядки):
    """Річ за записом; ід — самі рядки після «place»."""
    return річ_запису(f"place {рядки}", рядки, поля={"колір": Факт()})


КРОСІВКИ = "ж53-5f5cdfc228b84e4c013a@welfare.ua"
ШТАНИ = _річ("bottom | kind trousers | style classic clearly / minimalism slightly")
ВИШИВАНКА = _річ("top | kind shirt | style ukrainian ethno clearly\nd embroidery at bust, main: червоні ромби на грудях")
ПУЛ = (_річ("top | kind shirt | style classic clearly"), _річ("bottom | kind skirt | style boho clearly"),
       _річ("shoes | kind sneakers | style streetwear clearly"))


def _день(стиль=None, етапи=(), виведено=None, стать=None, **сказала):
    поля = {п: в if isinstance(в, (tuple, Факт)) else Факт(в, "форма") for п, в in сказала.items()}
    день = під_день.день(Ситуація(1, {**поля, **({"етапи": етапи} if етапи else {})}, виведено or {}), стать=стать)
    return replace(день, бажання=({"source": "wishes", "her_wish": {"style": (стиль,)}},)) if стиль else день


def _коди(день, *речі, вид="складання"):
    свої = {с.код for с in нагода.СЛОВА}
    return {п["id"] for п in слова_правил.для(вид, день, речі or ПУЛ) if п["id"] in свої}


def _з_каталогу(ід):
    """Річ каталогу за її справжнім записом (так її кличуть і тести величин)."""
    return речі_проб()[ід]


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
        self.assertEqual(_коди(день, _річ("dress | kind dress | style classic clearly\nd lace at collar, at once: мереживний комір")),
                         СПІЛЬНІ)
        знаків = sum(len(json.dumps({"id": с.код, "rule": с.мовити(день)})) for с in нагода.СЛОВА if с.код in НА_ПУЛІ)
        self.assertLessEqual(знаків, 850)

    def test_формула_лише_початок_у_кожному_дні(self):
        """K-COMP-07 і K-SYS-09: і тихий день дістає те саме застереження."""
        for день in (_день(), _день(мета="conceal")):
            речення, = [п["rule"] for п in слова_правил.для("складання", день, ПУЛ) if п["id"] == "K-VAR-01"]
            self.assertIn("fit any formula to her words", речення)

    def test_провідний_стиль_лише_коли_стилі_чужі(self):
        """K-REG-01: класику з мінімалізмом корпус змішує вільно, а спортивні кросівки під класичними штанами — цитата."""
        мінімалізм, слід, вінтаж = (_річ(f"top | kind cami or bandeau | style {с}") for с in (
            "minimalism clearly", "sporty slightly", "vintage clearly"))
        for друга, чужі in ((мінімалізм, False), (_річ("top | kind cami or bandeau"), False), (_з_каталогу(КРОСІВКИ), True),
                            (слід, False), (вінтаж, False)):
            коди = _коди(_день(), ШТАНИ, друга, вид="ремонт")
            self.assertEqual("K-REG-01" in коди, чужі, друга.ід)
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
        верх, низ = (_річ(f"{р} | relief flat") for р in ("top | kind shirt | pattern none", "bottom | kind trousers"))
        рубчик = _річ("bottom | kind skirt | relief visible")
        мереживо = _річ("top | kind blouse\nd lace at collar, at once: мереживна стійка")
        меланж, смуга = (_річ(f"bottom | kind skirt | pattern what {р}; where all over") for р in ("melange", "stripe"))
        люверси, шов = (_річ(f"bottom | kind skirt | relief flat\nd {що} at pocket, main: деталь")
                        for що in ("eyelets", "panel seam"))
        for речі, є in (((верх, низ), True), ((верх, рубчик), False), ((верх, люверси), False), ((верх, шов), True),
                        ((мереживо, низ), False), ((верх, меланж), True), ((верх, смуга), False), ((верх, низ, мереживо), True), ((_річ("shoes | kind flat ankle boots"),), False)):
            with self.subTest([р.ід for р in речі]):
                self.assertEqual("K-INT-04" in _коди(_день(), *речі, вид="ремонт"), є)
        сміливий = _день(намір=(Факт("fashion_forward", "форма"),))
        self.assertIn("K-INT-04", _коди(сміливий, верх, рубчик, вид="ремонт"))

    def test_блиск_ворс_і_незвична_зав_язка_теж_джерело_інтересу(self):
        """K-COMP-06, K-MAT-04: фактурою є й блиск та ворс. Пальтова вовна, пояс-мотузка й шнур капюшона — буденні."""
        низ = _річ("bottom | kind trousers | relief flat | shine amount matte")
        пальтове = "outer layer | kind coat | relief faint | shine amount matte | surface {} | material {}; where outside"
        верх = "top | kind blouse | relief flat | shine amount {} | surface {} | material {}; where outside"
        деталь = "top | kind blouse | relief flat | collar type {}\nd {} at {}, main: деталь"
        for рядок, є in (
                (верх.format("shiny", "smooth", "fine jersey"), False), (верх.format("mirror", "smooth", "other"), False),
                (верх.format("matte / shiny", "smooth", "fine jersey"), True),
                (верх.format("shiny; where small areas", "smooth", "fine jersey"), True),
                (верх.format("matte", "short pile", "suede"), False), (верх.format("matte", "fluffy", "sweater knit"), False),
                (верх.format("matte", "short pile / ribbed", "velvet"), False),
                (верх.format("matte", "smooth / short pile", "fine jersey"), True),
                (пальтове.format("short pile", "wool coating"), True), (пальтове.format("short pile", "flannel"), True),
                (пальтове.format("fluffy", "wool coating"), False), (пальтове.format("short pile", "suede"), False),
                (деталь.format("none", "shaping seam", "front"), False), (деталь.format("none", "turn-up", "bottom edge"), False),
                (деталь.format("none", "tie or cord", "back"), False), (деталь.format("none", "tie or cord", "collar"), False),
                (деталь.format("none", "tie or cord", "waist"), True), (деталь.format("hood", "tie or cord", "front"), True)):
            with self.subTest(рядок):
                self.assertEqual("K-INT-04" in _коди(_день(), _річ(рядок), низ, вид="ремонт"), є)

    def test_фактура_першою_в_тихій_схемі(self):
        """K-COMP-06: в одноколірному чи стриманому дні гладке поруч із рельєфним; самого лише гладкого мало."""
        гладке = _річ("top | kind blouse | relief flat")
        рельєфне = _річ("bottom | kind skirt | relief visible")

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
        """т6 §3.7c на записах проби: біла чи світла сукня й сумка ввечері або там, де їдять."""
        біла, світла, темна, рожева = map(_з_каталогу, (
            "ж-00629@alot.com.ua", "ж-00703@twice.com.ua", "ж-11117@skripka.com.ua", "ж-11841@theoriginals.com.ua"))
        сумка = _річ("bag | kind bag")
        виміряна = replace(біла, поля={"колір": Факт({"color": "gray", "lab": (45, 2, 3)}, "фото")})
        гостя = _день(подія="wedding_guest")
        вечеря = _день(етапи=(replace(ВЕЧІР, місце="restaurant_upscale"),))
        театр = _день(подія="theatre", етапи=(ВЕЧІР,))
        for назва, день, речі, має in (("біла, весілля", гостя, (біла, сумка), True),
                                       ("світла, вечеря", вечеря, (світла, сумка), True),
                                       ("театр увечері", театр, (біла, сумка), True), ("без сумки", гостя, (біла,), False),
                                       ("темна", гостя, (темна, сумка), False), ("насичена", гостя, (рожева, сумка), False),
                                       ("вимір поза словом «білий»", гостя, (виміряна, сумка), True),
                                       ("колір невідомий", гостя, (_річ("dress | kind dress"), сумка), False),
                                       ("робота", _день(подія="work"), (біла, сумка), False)):
            with self.subTest(назва):
                self.assertEqual("T6-3.7C" in _коди(день, *речі, вид="опис"), має)
                for вид in ("складання", "ремонт", "вибір"):
                    self.assertNotIn("T6-3.7C", _коди(день, *речі, вид=вид))
        слово, = [п["rule"] for п in слова_правил.для("опис", гостя, (біла, сумка)) if п["id"] == "T6-3.7C"]
        self.assertIn("stain-remover pen", слово)
        self.assertLessEqual(len(слово), 160)

    def test_запит_тексту_картки_несе_олівець_а_її_перевірка_пораду_приймає(self):
        сукня, сумка = (
            річ_запису(f"place {місце_слота(місце)} | kind {місце_слота(місце)}\nc base, main, {колір}, , neutral: ткана", ід, назва=місце)
            for ід, місце, колір in (("ід-1", "сукня", "white, white, very light"), ("ід-2", "сумка", "black, black, very dark")))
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
        костюм = _річ("set | kind trouser suit\nc base, main, black, black, very dark, , neutral: чорний")
        for день in (_день(подія="date", етапи=(ВЕЧІР,)), _день(подія="wedding_guest", етапи=(ВЕЧІР,)), _день(подія="work")):
            правила = " ".join(п["rule"] for п in слова_правил.для("складання", день, (костюм, *ПУЛ)))
            self.assertNotIn("dressier than by day", правила)
            self.assertNotIn("full black suit", правила)

    def test_похорон_без_жесту_злама_й_вишиванки(self):
        """Записаний похорон (ж2_похорон_срібло): слово веліло зробити вишиту річ фокусом."""
        день = _норма("neat", подія="mourning", намір=(Факт("statement", "форма"),))
        худі = _річ("top | kind hoodie")
        for вид in ("складання", "ремонт", "вибір", "опис"):
            коди = _коди(день, ВИШИВАНКА, худі, вид=вид)
            self.assertIn("K-OCC-01-CARD" if вид == "опис" else "K-OCC-01", коди)
            self.assertFalse(коди & {"K-CRA-03", "K-REG-22", "K-MEN-24", "K-KOH-03", "T3-22"}, коди)

    def test_жест_носіння_один_у_кожному_дні_крім_строгого_й_спорту(self):
        """K-CRA-03 і K-CRA-05: невідомий щабель і ошатний вечір слово дістають; спорт, строга норма, жалоба й храм — ні."""
        її, його = [с for с in нагода.СЛОВА if с.код == "K-CRA-03"]
        self.assertIn("at most one", її.текст)
        self.assertIn("at most two", його.текст)   # K-MEN-14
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
                self.assertEqual("K-CRA-03B" in _коди(день, _річ("dress | kind dress"), вид="ремонт"), False)

    def test_танці_лише_там_де_запис_мовчить(self):
        день = _день(рух="dance")
        костюм = "set | kind skirt suit\n+\nplace outer layer | kind blazer\n+\nplace bottom | kind skirt | stride "
        for рядки, є in (("dress | stride ?", True), ("dress | stride free", False), ("dress | stride restricted", False),
                         ("dress", False), ("dress | stride free / restricted", True), ("shoes | stays put ?", True),
                         ("shoes | stays put securely / may slip", True), ("shoes | stays put securely", False),
                         (костюм + "?", True), (костюм + "free", False)):
            with self.subTest(рядки):
                self.assertEqual("K-PUR-03" in _коди(день, _річ(рядки)), є)
        self.assertNotIn("K-PUR-03", _коди(_день(), _річ("dress | stride ?")))

    def test_стиль_який_вона_назвала(self):
        слова = {"classic": {"K-REG-10", "R-SYN-02"}, "minimalism": {"K-REG-11", "R-SYN-02"}, "preppy": {"K-REG-12"},
                 "streetwear": {"K-REG-13"}, "workwear": {"K-REG-14"}, "sporty": {"K-REG-15"},
                 "romantic": {"K-REG-16"}, "boho": {"K-REG-17"}, "rock": {"K-REG-18"},
                 "quiet luxury": {"K-REG-19", "R-SYN-02"}, "outdoor": {"K-REG-20"},
                 "dramatic": {"K-REG-21"}, "ukrainian ethno": {"K-REG-22"}}
        for стиль, коди in слова.items():
            with self.subTest(стиль=стиль):
                є = _коди(_день(стиль))
                self.assertEqual(є - НА_ПУЛІ, коди)
                self.assertNotIn("K-REG-01", є, "веде названий нею")
                self.assertFalse(_коди(_день(стиль, подія="mourning")) & коди, "барви жалоби дає K-OCC-01")

    def test_вишита_річ_у_складеному_образі(self):
        """K-REG-22: без її слова пул з вишиванкою нічого не велить, а складений образ із нею — тримає один фокус."""
        вишиванка = ВИШИВАНКА
        self.assertFalse(_коди(_день(), вишиванка, *ПУЛ) & {"K-REG-22", "K-MEN-24"})
        self.assertIn("K-MEN-24", _коди(_день(), вишиванка, *ПУЛ, вид="ремонт"))
        self.assertNotIn("K-MEN-24", _коди(_день(), *ПУЛ, вид="ремонт"))
        лосини = _річ("bottom | kind leggings | style ukrainian ethno clearly | pattern what folk ornament; where all over")
        for річ, чому in ((лосини, "етностиль без вишивки"), (_з_каталогу("ж-04048@morandi.ua"), "вишита літера — не етностиль")):
            for вид in ("ремонт", "опис"):
                self.assertNotIn("K-MEN-24", _коди(_день(), річ, вид=вид), чому)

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

    def test_вечірня_рукавичка_у_коді_чи_ошатному_вечорі(self):
        """K-GLV-02: довжина рукавички до рукава — для вечірньої пари; вуличні рукавиці її не чують."""
        рукавички, вуличні = (_річ(f"gloves | kind gloves | dressiness {щ}") for щ in ("evening", "everyday / neat"))
        ошатно = {"смуги_етапів": Факт(((0, *_смуга("formal")),), "код", з_чого=("етапи.ошатність",))}
        вечір = _день(етапи=(ВЕЧІР,), виведено=ошатно)
        self.assertIn("K-GLV-02", _коди(вечір, рукавички))
        self.assertNotIn("K-GLV-02", _коди(вечір, вуличні))
        self.assertNotIn("K-GLV-02", _коди(_норма("formal"), рукавички), "ошатний, але вдень")
        self.assertNotIn("K-GLV-02", _коди(_день(письмовий_код="black_tie"), вуличні))
        self.assertIn("K-GLV-02", _коди(_день(письмовий_код="black_tie"), рукавички))
        self.assertNotIn("K-GLV-02", _коди(_день(письмовий_код="cocktail"), рукавички))
        self.assertNotIn("K-GLV-02", _коди(_день(письмовий_код="black_tie")))
        self.assertIn("K-GLV-02", _коди(вечір, _річ("gloves | kind gloves | dressiness smart / formal")))
        self.assertNotIn("K-GLV-02", _коди(вечір, _річ("gloves | kind gloves")), "ошатності запис не каже")

    def test_вечірні_рукавички_на_ошатний_вечір_не_сміливі(self):
        """K-GLV-02: доза сміливих лічить їх лише там, де вечора `formal` нема; решта речей — як була."""
        прикмети = "dressiness evening | style dramatic clearly"
        рукавички, сукня = _річ(f"gloves | kind gloves | {прикмети}"), _річ(f"dress | kind dress | {прикмети}")
        for день, р, сміливе in ((_день(письмовий_код="black_tie"), рукавички, False), (_день(), рукавички, True),
                                 (_день(письмовий_код="black_tie"), сукня, True)):
            with self.subTest(р.ід, сміливе=сміливе):
                self.assertIs(bool(пул._сміливе_дня(р, день)), сміливе)

    def test_дві_зони_коли_пори_дня_не_названо(self):
        """K-KOH-10: пори не вигадуємо — позначка речі й слово складеному кажуть умовою; названий вечір мовчить."""
        дві = _річ("dress | kind dress | hem mid-thigh | neckline shape V; lowest bust")
        ноги, виріз = _річ("bottom | kind skirt | hem mid-thigh"), _річ("top | kind blouse | neckline shape V; lowest bust")
        позначка = "two bare zones: for evening, not by day"
        без_пори, ввечері, вдень = _день(подія="walk"), _день(подія="date", етапи=(ВЕЧІР,)), _день(
            подія="walk", етапи=(Етап(уривок="удень", частина_дня="day"),))
        self.assertIn(позначка, слова_правил.позначки(без_пори, дві))
        self.assertNotIn(позначка, слова_правил.позначки(без_пори, ноги))
        for д in (ввечері, вдень):
            self.assertNotIn(позначка, слова_правил.позначки(д, дві), "ліміт дня відомий: каже його добір")
        for вид in ("ремонт", "вибір"):
            self.assertIn("K-KOH-10", _коди(без_пори, ноги, виріз, вид=вид))
            self.assertNotIn("K-KOH-10", _коди(без_пори, ноги, вид=вид))
            self.assertNotIn("K-KOH-10", _коди(ввечері, ноги, виріз, вид=вид))
        self.assertNotIn("K-KOH-10", _коди(без_пори, ноги, виріз), "у складанні образу ще нема")

    def test_слово_преппі_називає_речі_й_кольори(self):
        слово, = [п["rule"] for п in слова_правил.для("складання", _день("preppy"), ПУЛ) if п["id"] == "K-REG-12"]
        for частина in ("navy", "hunter green", "cable knit", "loafers", "No technical fabric"):
            self.assertIn(частина, слово)

    def test_колір_сигналить_там_де_є_враження(self):
        """R-PC-05: не лише співбесіда й побачення, а й свято, гостя, виступ, письмовий код і помітний намір."""
        виступ = Етап(уривок="доповідаю", місце="conference")
        for назва, день, є in (("гостя", _день(подія="wedding_guest"), True), ("свято", _день(подія="celebration"), True),
                               ("виступ", _день(етапи=(виступ,)), True), ("код", _день(письмовий_код="cocktail"), True),
                               ("намір", _день(намір=(Факт("statement", "форма"),)), True),
                               ("буденний", _день(подія="everyday"), False)):
            with self.subTest(назва):
                self.assertEqual("R-PC-05" in _коди(день), є)

    def test_прикраса_чи_взуття_вже_джерело_інтересу_складеного(self):
        """K-INT-04: у складеному образі гладкий одяг веде помітне кольє; у пулі самого його присутність не досить."""
        верх, низ = (_річ(f"{р} | relief flat") for р in ("top | kind shirt | pattern none", "bottom | kind trousers"))
        кольє, тихе = (_річ(f"necklace | presence strength {с}; eye goes to neck") for с in ("noticeable / lead", "background"))
        сумка = _річ("bag | relief visible")
        верх_два = _річ("top | kind blouse | relief flat")
        for речі, є in (((верх, низ, кольє), False), ((верх, низ, сумка), False), ((верх, низ, тихе), True),
                        ((верх, верх_два, низ, кольє), True)):
            with self.subTest([р.ід for р in речі]):
                self.assertEqual("K-INT-04" in _коди(_день(), *речі, вид="ремонт"), є)

    def test_кілька_цілей(self):
        """T8-E.3: увага, постать, зручність, доречність і довша лінія — окремі цілі; мета разом із її зоною — одна."""
        живіт = Факт(("belly",), "її_слова", ("хочу приховати живіт",))
        день = під_день.день(Ситуація(1, {"мета": Факт("conceal", "її_слова", "приховати живіт"), "мета_зони": живіт}))
        self.assertNotIn("T8-E.3", _коди(день), "сховати живіт — одне прохання")
        зручно = (Факт("comfort_first", "форма"),)
        self.assertNotIn("T8-E.3", _коди(_день(намір=зручно)))
        self.assertNotIn("T8-E.3", _коди(_день(намір=зручно, мета_важливо=Факт(("comfort",), "форма"))), "та сама ціль двічі")
        self.assertIn("T8-E.3", _коди(_день(намір=зручно, мета_важливо=Факт(("strict",), "форма"))))
        self.assertIn("T8-E.3", _коди(_день(мета="express", мета_зони=Факт(("hips",), "форма"))))
        self.assertNotIn("T8-E.3", _коди(_день(мета="express")))
        сміливо = (Факт("statement", "форма"),)
        self.assertIn("T8-E.3", _коди(_день(намір=сміливо, мета_важливо=Факт(("comfort",), "форма"))))
        self.assertNotIn("T8-E.3", _коди(_день(намір=сміливо, мета="express")), "помітність — одна ціль")

    def test_багато_ходить_і_кросівки(self):
        self.assertIn("T6-3.3", _коди(_день(рух="walk_a_lot")))
        for стиль in ("sporty", "streetwear", "outdoor"):
            self.assertNotIn("T6-3.3", _коди(_день(стиль, рух="walk_a_lot")), "кросівки там свої")
        self.assertNotIn("T6-3.3", _коди(_день(рух="walk_a_lot"), _річ("shoes | kind loafers")))
        кросівки = _з_каталогу(КРОСІВКИ)
        self.assertNotIn("T6-3.3", _коди(_день(подія="work"), кросівки))
        self.assertIn("T6-3.3", _коди(_день(подія="work"), replace(кросівки, чия="її")), "її власна пара")
        названі = replace(_день(подія="work"), бажання=({"source": "wishes", "her_wish": {"kind": ["plimsolls"]}},))
        self.assertIn("T6-3.3", _коди(названі, кросівки), "вона їх назвала")

    def test_взуття_іншого_стилю_не_вада(self):
        """T6-3.2B: кросівки під класичними штанами можуть бути задумом; за дрес-коду — ні."""
        штани, кросівки = ШТАНИ, _з_каталогу(КРОСІВКИ)
        self.assertIn("T6-3.2B", _коди(_день(), штани, кросівки, вид="ремонт"))
        self.assertNotIn("T6-3.2B", _коди(_день(письмовий_код="cocktail"), штани, кросівки, вид="ремонт"))
        self.assertNotIn("T6-3.2B", _коди(_день(), штани, _річ("shoes | kind loafers | style minimalism clearly"), вид="ремонт"))
        for стиль in ("sporty", "streetwear", "romantic"):
            речі = _річ(f"bottom | kind trousers | style {стиль} clearly"), _річ("shoes | kind pumps | style classic clearly")
            self.assertIn("T6-3.2B", _коди(_день(), *речі, вид="ремонт"))
            self.assertNotIn("T6-3.2B", _коди(_день(стиль), *речі, вид="ремонт"), "її стиль це взуття забороняє")

    def test_сукня_ошатніша_за_день_лише_у_складеному(self):
        """T6-3.4C: сукня, чий проміжок починається зі щабля дня, якраз доречна, і опускати її не треба."""
        сукня = _з_каталогу("ж-11821@theoriginals.com.ua")
        self.assertIn("T6-3.4C", _коди(_норма("neat"), сукня, вид="ремонт"))
        self.assertNotIn("T6-3.4C", _коди(_норма("smart"), сукня, вид="ремонт"))
        self.assertNotIn("T6-3.4C", _коди(_норма("neat"), сукня))
        буденний = _норма("everyday")
        self.assertNotIn("T6-3.4C", _коди(буденний, _річ("dress | dressiness neat"), вид="ремонт"), "охайна — не нарядна")
        self.assertIn("T6-3.4C", _коди(буденний, _річ("dress | dressiness smart"), вид="ремонт"))
        for рядки in ("dress | dressiness neat / smart", "dress | dressiness adapts", "dress | dressiness ?", "top | dressiness evening"):
            self.assertNotIn("T6-3.4C", _коди(_норма("neat"), _річ(рядки), вид="ремонт"), рядки)

    def test_спокійна_зовнішність(self):
        """T6-3.5: контраст обличчя невисокий — цікаве може нести одяг; яскравий макіяж, тихий чи сміливий намір — ні.
        Певно високий — веде вона, а одяг простіший; на межі з середнім чи без портрета про це мовчимо."""
        from ядро.тести.тест_її_барви import _день as з_портретом, _профіль

        def день(волосся, шкіра="light", **сказала):
            д = _день(**сказала)
            риси, _ = з_портретом(_профіль(skin_depth=шкіра, hair_depth=волосся))
            object.__setattr__(д.ситуація, "риси_портрета", риси)
            return д

        цікаві = (_річ("top | kind blouse\nd lace at collar, at once: мереживна стійка"),)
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
        # Акцент уже вона чи її губи: K-INT-04 не просить поруч ані прикраси, ані барви.
        for назва, д, з_прикрасою in (("звичайний", день("light"), True), ("контраст", день("very_deep", "very_light"), False),
                                      ("губи", день("light", макіяж={"рівень": "bold"}), False)):
            with self.subTest(назва):
                слово, = [п["rule"] for п in слова_правил.для("складання", д, ПУЛ) if п["id"] == "K-INT-04"]
                self.assertEqual("accessory" in слово, з_прикрасою)
                self.assertEqual("before colour or print" in слово, not з_прикрасою)
        for назва, д in (("низький", день("light")), ("на межі", день("very_deep")), ("портрета нема", _день()),
                         ("сміливо", день("very_deep", "very_light", намір=(Факт("statement", "форма"),))),
                         ("траур", день("very_deep", "very_light", подія="mourning"))):
            with self.subTest(назва):
                self.assertNotIn("T6-3.5B", _коди(д))

    def test_позначка_блиску_лише_вдень(self):
        блиск = _річ("dress | shine amount shiny; sparkles yes")
        день, вечір = (_день(виведено={"світло": Факт(с, "код", з_чого=("етапи",))}) for с in ("daylight", "evening"))
        for д, річ, є in ((день, блиск, True), (вечір, блиск, False), (_день(), блиск, False),
                          (день, _річ("dress | shine amount mirror"), True),
                          (день, _річ("set | kind matching set\n+\nplace top | shine amount shiny; sparkles yes"), True),
                          (день, _річ("dress | shine amount matte"), False), (день, _річ("dress | shine amount ?"), False),
                          (день, _річ("shoes | shine amount mirror"), False),
                          (день, _річ("shoes | shine amount shiny; sparkles yes"), True)):
            with self.subTest(річ=річ.ід, є=є):
                self.assertEqual("evening shine by day" in слова_правил.позначки(д, річ), є)
        умова = "evening shine if worn by day"
        self.assertIn(умова, слова_правил.позначки(_день(), блиск), "пори не названо — кажемо умовою")
        for д in (день, вечір):
            self.assertNotIn(умова, слова_правил.позначки(д, блиск))


def _смуга(щабель):
    from ядро.драбина import смуга_щабля

    return смуга_щабля(щабель)


def знання_коду():
    """Усі коди запрошення, які знає Ситуація."""
    файл = Path(__file__).resolve().parents[1] / "дані/ситуація_v1.json"
    return set(json.loads(файл.read_text("utf-8"))["факти"]["dress_code"]["значення"])


def _слово(код, день, *речі, вид="складання"):
    """Текст слова `код` цього дня або None."""
    return next((п["rule"] for п in слова_правил.для(вид, день, речі or ПУЛ) if п["id"] == код), None)


ОСНОВИ = {"K-MEN-54", "K-MEN-55", "K-MEN-58", "K-MEN-59", "K-MEN-68", "K-MEN-67", "K-KOH-08B"}
ЧОРНИЙ_ПІДЖАК = _річ("outer layer | kind blazer | style classic clearly\n" + барва("black"))


class СловаЧоловіка(unittest.TestCase):
    """#7493: те саме слово каже йому його речі; жінці — дослівно, що й казало."""

    def test_код_називає_частини_лише_свого_коду(self):
        """K-MEN-10: у запиті частини саме того коду, який стоїть у Ситуації; жінці — її таблиця."""
        коди = знання_коду()
        self.assertEqual(set(нагода._ЧОЛОВІЧИЙ_КОД), коди)
        for код in коди:
            слово = _слово("K-KOH-05", _день(письмовий_код=код, стать=ЧОЛОВІК))
            with self.subTest(код=код):
                self.assertTrue(слово.lower().replace("-", " ").startswith(код.replace("_", " ")), слово)
                self.assertLessEqual(len(слово), 260)
                self.assertEqual("not a dinner suit" in слово, код in ("black_tie", "creative_black_tie"))
        self.assertIsNone(_слово("K-KOH-05", _день(подія="work", стать=ЧОЛОВІК)))
        self.assertIn("floor length", _слово("K-KOH-05", _день(письмовий_код="black_tie")))

    def test_чого_бракує_вечірньому_коду_кажуть(self):
        """K-MEN-10 і K-MEN-23: стилістка називає брак у `additions`, картка — у пораді; на діловий код — мовчать."""
        for код, є in (("black_tie", True), ("white_tie", True), ("business_formal", False)):
            день = _день(письмовий_код=код, стать=ЧОЛОВІК)
            with self.subTest(код=код):
                self.assertEqual("K-MEN-23" in _коди(день), є)
                self.assertEqual("K-MEN-10" in _коди(день, вид="опис"), є)

    def test_основа_дня_одна_й_за_нагодою(self):
        """K-MEN-54…59, 67, 68: один день — одна основа; код чи названий стиль кажуть самі."""
        for поля, код in (({"подія": "everyday"}, "K-MEN-68"), ({"подія": "work"}, "K-MEN-54"), ({"подія": "date"}, "K-MEN-58"),
                          ({"подія": "theatre"}, "K-MEN-59"), ({"подія": "job_interview"}, "K-MEN-55"),
                          ({"подія": "wedding_guest", "роль": "guest"}, "K-KOH-08B"),
                          ({"подія": "everyday", "мета": "conceal"}, "K-MEN-67"),
                          ({"подія": "sport"}, None), ({"подія": "mourning"}, None),
                          ({"подія": "work", "письмовий_код": "business_formal"}, None),
                          ({"подія": "everyday", "стиль": "rock"}, None)):
            with self.subTest(поля=поля):
                self.assertEqual(_коди(_день(**поля, стать=ЧОЛОВІК)) & ОСНОВИ, {код} - {None})
                self.assertFalse(_коди(_день(**поля)) & (ОСНОВИ - {"K-KOH-08B"}), "жінці чоловічої основи нема")

    def test_пляж(self):
        """K-MEN-45: плавальні шорти — на пляж, а до міста й вечері він перевдягається."""
        пляж = {"етапи": (Етап(уривок="там", місце="beach"),)}
        self.assertIn("K-MEN-45", _коди(_день(**пляж, стать=ЧОЛОВІК)))
        self.assertNotIn("K-MEN-45", _коди(_день(**пляж)))
        self.assertNotIn("K-MEN-45", _коди(_день(подія="everyday", стать=ЧОЛОВІК)))

    def test_кілька_етапів_одна_основа(self):
        """Вбрання на день одне: основу дає найвимогливіший етап."""
        for подія, місця, код in (("date", ("office_corporate", "restaurant_casual"), "K-MEN-54"),
                                  ("date", ("office", "restaurant_casual"), "K-MEN-54"),
                                  ("date", ("opera_premiere",), "K-MEN-59"), ("work", ("office", "theatre"), "K-MEN-54"),
                                  ("work", ("office_corporate", "opera_premiere"), "K-MEN-59")):
            день = _день(подія=подія, етапи=tuple(Етап(уривок="там", місце=м) for м in місця), стать=ЧОЛОВІК)
            with self.subTest(подія=подія, місця=місця):
                self.assertEqual(_коди(день) & ОСНОВИ, {код})

    def test_місце_міняє_основу(self):
        """K-MEN-54 і K-MEN-59: корпоративний офіс — костюм із краваткою, прем'єра — костюм, решта — без них."""
        for подія, місце, є in (("work", "office_corporate", "suit, shirt, tie"), ("work", "office", "soft blazer"),
                                ("theatre", "opera_premiere", "a suit, or"), ("theatre", "theatre", "Dark jeans")):
            слово = _слово("K-MEN-54" if подія == "work" else "K-MEN-59",
                           _день(подія=подія, етапи=(Етап(уривок="там", місце=місце),), стать=ЧОЛОВІК))
            self.assertIn(є, слово)

    def test_весілля_білий_лише_костюм(self):
        """K-MEN-56: біла сорочка гостя — норма; наречений стоїть на щабель вище за гостей."""
        гість = _день(подія="wedding_guest", роль="guest", стать=ЧОЛОВІК)
        self.assertIn("a white suit only if the couple asks", _слово("K-KOH-08B", гість))
        за_кодом = _слово("K-KOH-08B", _день(подія="wedding_guest", роль="guest", письмовий_код="cocktail", стать=ЧОЛОВІК))
        self.assertIn("white shirt is right", за_кодом)
        self.assertNotIn("tie", за_кодом, "склад коду каже K-KOH-05")
        self.assertIn("K-MEN-56", _коди(_день(подія="wedding_guest", роль="main_person", стать=ЧОЛОВІК)))
        self.assertNotIn("K-MEN-56", _коди(гість))
        наречений = {"подія": "wedding_guest", "роль": "main_person", "стать": ЧОЛОВІК}
        self.assertIn("navy suit", _слово("K-MEN-56", _день(**наречений)))
        self.assertNotIn("suit", _слово("K-MEN-56", _день(**наречений, письмовий_код="white_tie")), "склад каже код")

    def test_чорний_костюм_удень(self):
        """K-MEN-13: лише коли він уже в образі, день світлий і ні коду, ні жалоби, ні чорного стилю нема. Окремий чорний
        піджак без костюмної тканини — не костюм."""
        костюмний = _річ("outer layer | kind blazer | material wool suiting; where outside\n" + барва("black"))
        синій = _річ("outer layer | kind blazer | style classic clearly\n" + барва("dark_blue"))
        пальто = _річ("outer layer | kind coat | style classic clearly\n" + барва("black"))
        for річ, поля, є in ((костюмний, {"подія": "work"}, True), (ЧОРНИЙ_ПІДЖАК, {"подія": "work"}, False), (синій, {"подія": "work"}, False),
                             (пальто, {"подія": "work"}, False), (костюмний, {"подія": "mourning"}, False),
                             (костюмний, {"подія": "work", "стиль": "rock"}, False),
                             (костюмний, {"подія": "work", "письмовий_код": "business_formal"}, False),
                             (костюмний, {"подія": "everyday"}, False)):
            with self.subTest(річ=річ.ід, поля=поля):
                self.assertEqual("K-MEN-13" in _коди(_день(**поля, стать=ЧОЛОВІК), річ, вид="ремонт"), є)
        self.assertNotIn("K-MEN-13", _коди(_день(подія="work"), костюмний, вид="ремонт"))

    def test_храм_і_прощання_без_шапки(self):
        self.assertIn("hat off", _слово("T5-1", _день(подія="church", стать=ЧОЛОВІК)))
        self.assertIn("covered head", _слово("T5-1", _день(подія="church")))
        self.assertIn("hat off", _слово("K-OCC-01-CARD", _день(подія="mourning", стать=ЧОЛОВІК), вид="опис"))

    def test_військове_лише_де_воно_може_бути(self):
        """K-MEN-60: робочий чи гірський стиль або камуфляж в образі — не щодня."""
        камуфляж = _річ("bottom | kind trousers | style streetwear clearly | pattern camouflage")
        for день, речі, є in ((_день(стать=ЧОЛОВІК), (ШТАНИ,), False), (_день("workwear", стать=ЧОЛОВІК), (ШТАНИ,), True),
                              (_день("outdoor", стать=ЧОЛОВІК), (ШТАНИ,), True), (_день("streetwear", стать=ЧОЛОВІК), (ШТАНИ,), False),
                              (_день(стать=ЧОЛОВІК), (камуфляж,), True), (_день("workwear"), (ШТАНИ,), False),
                              (_день(стать=ЧОЛОВІК), (камуфляж, ШТАНИ), False)):   # пул, а не образ
            with self.subTest(речі=[р.ід for р in речі]):
                self.assertEqual("K-MEN-60" in _коди(день, *речі, вид="ремонт"), є)

    def test_стиль_має_дві_версії_під_одним_кодом(self):
        """K-REG-10…22: він — «He wants», вона — «She wants», і кожен чує одну."""
        стилі = {"classic", "minimalism", "preppy", "streetwear", "workwear", "sporty", "romantic", "boho", "rock",
                 "quiet luxury", "outdoor", "dramatic", "ukrainian ethno"}
        for стиль in стилі:
            for стать, хто in ((ЧОЛОВІК, "He wants"), (ЖІНКА, "She wants")):
                свої = [п["rule"] for п in слова_правил.для("складання", _день(стиль, стать=стать), ПУЛ)
                        if п["rule"].startswith((хто, "He wants", "She wants"))]
                with self.subTest(стиль=стиль, стать=стать):
                    self.assertEqual([т.startswith(хто) for т in свої], [True])

    def test_дві_відкриті_зони_не_про_шорти(self):
        """K-KOH-10 і K-MEN-72: шорти з майкою — літо, а спідниця з відкритими плечима — те саме слово, що й жінці."""
        шорти = _річ("bottom | kind shorts | hem mid-thigh")
        майка = _річ("top | kind tank top | sleeve none | neckline lowest upper chest")
        сукня = _річ("dress | kind dress | hem mid-thigh | neckline shape off shoulder | neckline lowest bust | sleeve none")
        день = _день(подія="everyday", стать=ЧОЛОВІК)
        self.assertNotIn("K-KOH-10", _коди(день, шорти, майка, вид="ремонт"))
        self.assertEqual("K-KOH-10" in _коди(день, сукня, вид="ремонт"),
                         "K-KOH-10" in _коди(_день(подія="everyday"), сукня, вид="ремонт"))

    def test_довго_сидить(self):
        """K-MEN-36: лише коли рух дня — сидіти."""
        for рух, є in ((("sit",), True), (("sit", "walk"), False), (("walk",), False)):
            self.assertEqual("K-MEN-36" in _коди(_день(рух=Факт(рух, "форма"), стать=ЧОЛОВІК)), є, рух)

    def test_рівня_події_не_знаємо(self):
        """K-MEN-11: на щабель ошатніше — лише поки норми дня нема."""
        for виведено, є in (({}, True), ({"смуга_ошатності": Факт((5, 6), "код", з_чого=("ошатність",))}, False)):
            день = _день(подія="celebration", виведено=виведено, стать=ЧОЛОВІК)
            self.assertEqual("K-MEN-11" in _коди(день), є)


if __name__ == "__main__":
    unittest.main()
