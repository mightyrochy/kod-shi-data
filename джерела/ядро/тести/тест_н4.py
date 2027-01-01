"""Тести Н4 (РЕЗУЛЬТАТ ядра образу наново, §4): Ч1 — `Ситуація` з її слів.

Відповіді розмови — складені за `ситуація_v1` з її слів записаних сцен (`ядро/тести/ситуації.py`); записи старого
договору (`аудит/проби/Живий-через-міст/стенд/службове/<сцена>/обміни.jsonl`, рядок від нуля) — відповіді не за
схемою, на яких Ч1 мусить дати `Збій{схема}`, а не вигадати поле.
"""
import gzip
import json
import unittest
from pathlib import Path

from ядро import вимоги, знання, пул, протокол, розбір, річ, ситуація as ч1
from ядро.поняття import НЕВІДОМО
from ядро.тести import обвязка, ситуації
from ядро.тести.записи_проб import місце_слота
from ядро.тести.ситуації import прогнати
from ядро.річ_таблиці import Крамниця
from ядро.тести.записи_проб import збережений
from ядро.тести.номери_слів import за_номерами

ЗАПИСИ = Path(__file__).resolve().parents[3] / "аудит" / "проби" / "Живий-через-міст" / "стенд" / "службове"
СЦЕНИ_ЗАПИСІВ = {"с5": "с5_весілля_сестри", "с6": "с6_ювілей_свекрухи", "ж3": "ж3_кафе_20"}
# Дослівні відповіді з `автоживий-2b616664…/*/VIDPOVIDI/обмін/` і `стенд-розмова-0312/результати.json` (#5242).
# Рука — `ж3_театр_тріада/VIDPOVIDI/обмін/00019.json` того самого автоживого. У фікстурі лише входи тестів.
with gzip.open(Path(__file__).with_name("фікстури") / "відповіді_розмови-03-12.json.gz", "rt", encoding="utf-8") as _файл:
    ВІДПОВІДІ_РОЗМОВИ = json.load(_файл)


def запис(сцена, рядок):
    """Текст відповіді моделі з записаного обміну сцени."""
    рядки = (ЗАПИСИ / СЦЕНИ_ЗАПИСІВ[сцена] / "обміни.jsonl").read_text(encoding="utf-8").splitlines()
    відповідь = json.loads(json.loads(рядки[рядок])["відповідь"])
    return "".join(б.get("text", "") for б in відповідь["content"] if б.get("type") == "text")


def її(слова):
    return [{"хто": "вона", "текст": слова}]


# Пара, чий запис каже лише місце: інших відповідей дає тест.
def _пара(ід, *, висота_з_крамниці=None, **поля):
    пара = {"id": ід, "слот": "взуття", "назва": ід, "ціна": 1500, "тип": "черевики",
            "запис": збережений("place shoes"), **поля}
    if висота_з_крамниці is not None:
        from фід_мірки import мірки_крамниці

        офер = {"параметри": {"Висота підбора, см": висота_з_крамниці}}
        пара["мірки_крамниці"] = мірки_крамниці(офер, пара["слот"])
    return пара


def _протектор(код, **крамниця):
    """Запис взуття з підошвою — вхід K-WEA-06; дані крамниці (підбор) — вхід K-SHO-16."""
    return збережений(f"place shoes | shoe sole {код}", Крамниця(**крамниця))


def _каталог(*пари):
    return [{"id": "сукня", "слот": "сукня", "назва": "сукня", "ціна": 2000, "тип": "сукня", "формальність": 5,
             "запис": збережений("place dress")}, *пари]


def тіло_руки1(с, каталог=None, розмова="н4"):
    """Тіло запиту руки 1, який ядро будує з цієї `Ситуації`."""
    вхід = обвязка.вхід_с5(розмова=розмова, каталог=каталог or _каталог(_пара("пара", каблук_см=2)))
    вхід["ситуація"] = с.в_json()
    в = обвязка.почати(протокол, вхід)
    протокол._СЕСІЇ.pop(в.get("сесія"), None)
    з = next(з for з in в["запити"] if з["рука"] == 1)
    return json.loads(з["модель"]["messages"][0]["content"])


def без_уривків(с):
    """`Ситуація` у JSON без уривків — те, що код записав сам."""
    def чисто(в):
        if isinstance(в, dict):
            return {к: чисто(з) for к, з in в.items() if к != "уривок"}
        if isinstance(в, list):
            return [чисто(з) for з in в]
        return в
    return json.dumps(чисто(с.в_json()), ensure_ascii=False)


class Н4(unittest.TestCase):
    def test_доручення_схеми_з_розмови(self):
        """Репліки #5162 у чинному договорі: обрана схема → доручення → нічого нового → інша схема."""
        from ядро import палітра_дня

        репліки = []

        def хід(попередня, слова, код=None, уривок=None, **ще):
            репліки.extend(її(слова))
            факт = {"value": код, "quote": уривок or слова} if код else None
            відповідь = {"текст": ситуації._в({"palette": факт}, **ще)}
            return прогнати(репліки, [відповідь, відповідь], попередня)

        с, збій, _ = хід(None, "Хочу тріаду", "triad",
                         story=[{"text": "She wants a triad.", "about": "palette", "quote": "Хочу тріаду"}])
        self.assertIsNone(збій)
        self.assertEqual(с.сказала["схема"].значення, "triad")

        профіль = {"колір": {"шкіра": "#E1AF91", "волосся": "#493428", "очі": "#676B54"}}
        self.assertEqual(палітра_дня.вхід_вибору({"профіль": профіль}, с)["схема"], "тріада")

        с, збій, запити = хід(с, "Схему теж обери сама", "stylist_choice")
        self.assertEqual(с.сказала["схема"].значення, НЕВІДОМО)
        self.assertIsNone(збій)
        self.assertEqual(len(запити), 1)
        self.assertIsNone(палітра_дня.вхід_вибору({"профіль": профіль}, с)["схема"])
        self.assertEqual(с.сказала["опис_дня"].значення, НЕВІДОМО)

        с, збій, _ = хід(с, "Дякую")
        self.assertIsNone(збій)
        self.assertEqual(с.сказала["схема"].значення, НЕВІДОМО)

        с, збій, _ = хід(с, "Краще аналогова", "analogous")
        self.assertIsNone(збій)
        self.assertEqual(с.сказала["схема"].значення, "analogous")

        с, збій, _ = хід(с, "Зрозуміла", "stylist_choice", "Схему теж обери сама")
        self.assertEqual(с.сказала["схема"].значення, "analogous")
        self.assertEqual(збій.поле, "facts.palette.words")

    def test_одна_схема_для_запиту_декодера_й_читача(self):
        from bridge import виклик
        from ядро import договір_розмови

        репліки = її("театр, підбори до п’яти сантиметрів. Так, усе правильно.")
        вхід = {"розмова": "договір", "репліки": репліки, "дата": ситуації.ДАТА, "екран": {}, "сказано": "Гаразд."}
        початок = json.loads(виклик("ядро", {"дія": "розмова", "вхід": вхід}))
        запит, = початок["запити"]
        дріт = запит["модель"]
        тіло = json.loads(дріт["messages"][0]["content"])
        опис = тіло["task"]["answer_schema"]
        # її слова — з номерами коду; модель називає номери, уривок складає код
        self.assertEqual(тіло["conversation"][0]["words"],
                         "1=театр, 2=підбори 3=до 4=п’яти 5=сантиметрів. 6=Так, 7=усе 8=правильно.")
        схема = дріт["response_format"]
        self.assertEqual(схема["type"], "json_schema")
        # текст коротший лише однаковими обгортками: ті самі ключі, у кожного ті самі слова, що в декодера
        повна = схема["json_schema"]["schema"]
        self.assertEqual(опис, json.loads(json.dumps(договір_розмови.текстом(повна))))
        ключі = повна["$defs"][договір_розмови.ЗАПИС_РЕЧІ]["properties"]
        self.assertEqual(опис["$defs"][договір_розмови.ЗАПИС_РЕЧІ]["properties"],
                         {к: п["items"].get("enum", п["items"]) for к, п in ключі.items()})
        self.assertEqual({(п["type"], п["minItems"], *(set(п) - {"items", "type", "minItems"})) for п in ключі.values()},
                         {("array", 1)})
        self.assertEqual(опис["required"], ["facts", "app_action"])
        поля = опис["properties"]
        факти, повні = поля["facts"], повна["properties"]["facts"]
        self.assertEqual(повні["required"], list(факти["properties"]))
        for ключ, факт in повні["properties"].items():
            with self.subTest(факт=ключ):
                свої, повне = факт["properties"], факти["properties"][ключ]
                self.assertEqual((факт["type"], свої["words"], свої["derived"]),
                                 (["object", "null"], {"$ref": "#/$defs/her_words"}, {"type": "boolean"}))
                self.assertEqual(set(повне.get("with", ())), set(свої) - {"value", "words", "derived"})
                self.assertEqual(повне.get("enum"), свої["value"].get("enum"))
        наміри = поля["app_action"]["oneOf"]
        self.assertEqual([в["properties"]["intent"]["const"] for в in наміри], ["not_requested", "requested"])
        self.assertEqual(list(наміри[0]["properties"]), ["intent"])
        self.assertEqual(наміри[1]["required"], ["intent", "words", "tool"])
        self.assertFalse(повна["additionalProperties"])
        self.assertNotIn("additionalProperties", json.dumps(опис))
        self.assertEqual(опис["description"], "Every object has only the keys listed in its properties.")
        відповідь = ситуації.повна_відповідь({"reply": "Почула про театр і межу висоти підборів.", "need": "case",
                     "facts": {"occasion": {"value": "theatre", "quote": "театр"}},
                     "refusals": [{"kind": "heel_height", "max_cm": 5, "quote": "підбори до п’яти сантиметрів"}],
                     "app_action": {"intent": "requested", "quote": "Так, усе правильно", "tool": {"name": "confirm_case"}}})
        відповідь = за_номерами(відповідь, репліки)
        self.assertEqual(відповідь["app_action"]["words"], [6, 7, 8])
        кінець = json.loads(виклик("ядро", {"дія": "відповідь", "сесія": запит["сесія"], "ключ": запит["ключ"],
                                          "відповідь": {"текст": json.dumps(відповідь, ensure_ascii=False)}}))
        self.assertTrue(кінець["кінець"])
        self.assertIsNone(кінець["збій"])
        self.assertEqual(кінець["відповідь"]["tool"], {"name": "confirm_case", "args": {}})
        self.assertEqual(кінець["ситуація"]["сказала"]["відмови"]["значення"], {"підбор_до_см": 5})

    def test_перший_хід_лишає_місце_у_вікні_місцевої_моделі(self):
        """Розмову на ноутбуці веде модель із вікном 24 576. Слова корпусу в кожному запиті перейшли його, і вона на
        перше ж речення діставала «Не вийшло зрозуміти» (вісім записаних сцен, #7319). Її профіль і перше речення
        беруть близько 1 500 токенів, далі йде сама розмова."""
        import conversation_tools
        from ядро import запит
        from ядро.поняття import Ситуація

        з = запит.запит_розмови(Ситуація(1, {}), її("різдвяна вечеря в ресторані"),
                                модель={"вікно": 24_576, "вихід": 4_000}, інструменти=conversation_tools.для_ядра({}))
        self.assertGreater(24_576 - 4_000 - з.розмір["json_tokens_estimate"], 2_500)

    def test_запис_речі_раз_у_схемі_той_самий_суд_читача(self):
        """Вада 1 області каталогу: частковий запис речі схема розмови несе моделі раз (`$defs`), а відмову, бажання й
        названу річ читач судить тим самим описом, що й вбудований: добрий запис прийнято, код поза словником
        відкидає лише своє поле з адресою коду."""
        from ядро import договір_розмови, читач

        межа = договір_розмови.межа()
        текст = json.dumps(межа.схема, ensure_ascii=False)
        self.assertEqual(list(межа.схема["$defs"]),
                         [договір_розмови.ЗАПИС_РЕЧІ, "body_scale", "colour_families", договір_розмови.НОМЕРИ_СЛІВ, "size", "colour_name"])
        self.assertEqual(текст.count(f'"#/$defs/{договір_розмови.ЗАПИС_РЕЧІ}"'), 4)
        self.assertEqual(текст.count(договір_розмови.СЛОВА["description"]), 1)
        self.assertEqual(текст.count('"short pile"'), 1)
        відповідь = ситуації.повна_відповідь({
            "reply": "Записала.", "need": "case", "facts": {},
            "refusals": [{"kind": "item", "record": {"material.what": ["suede"]},
                          "words": [1]}],
            "wishes": [{"record": {"kind": ["chelsea boots"]}, "words": [2]}, {"record": {"kind": ["spaceship"]},
                                                                           "words": [3]}],
            "named_items": [{"record": {"kind": ["trench"]}, "hers": "yes", "words": [4]}]})
        прочитане = читач.читати(json.dumps(відповідь, ensure_ascii=False), межа)
        self.assertEqual(прочитане.прийняті["refusals"],
                         [{"kind": "item", "record": {"material.what": ["suede"]},
                           "words": [1]}])
        self.assertEqual(прочитане.прийняті["named_items"],
                         [{"record": {"kind": ["trench"]}, "hers": "yes", "words": [4]}])
        self.assertNotIn("wishes", прочитане.прийняті)
        self.assertEqual([(в.ключ, в.поле, в.чому) for в in прочитане.відкинуті],
                         [("wishes", "wishes[1].record.kind[0]", "value 'spaceship' is not in the list")])

    def test_повний_перелік_значень_поля_не_запис_речі(self):
        """Вада 11 області розмови: «прикраси хочу срібні» (ж2_похорон_срібло, прогін 06.12) — місцева модель записала
        бажання, де ключ несе весь свій перелік слів. Такий ключ нічого не звужує: це словник, а не її слова, — запис
        відкинуто з адресою ключа, повтор — лише про нього, а решта сказаного (похорон, речення опису) лишається."""
        from ядро import договір_розмови, умови_речі

        # З `аудит/проби/Прогін-пачки-0612/ж2_похорон_срібло/VIDPOVIDI/обмін/00001.json`: `conversation`
        # запиту й текст відповіді (тека проб на раннер CI не йде). Запис бажання тут — словами таблиці речі.
        обмін = json.loads((Path(__file__).with_name("фікстури") / "розмова_ж2_похорон_срібло-0612.json")
                           .read_text(encoding="utf-8"))
        розмова = обмін["conversation"]
        репліки = [{"хто": "вона", "текст": р["text"]} for р in розмова]
        self.assertEqual(договір_розмови.нумеровані(договір_розмови.слова_її(репліки), 0), розмова[0]["words"])
        дані = json.loads(обмін["відповідь"])
        дані["wishes"][0]["record"] = {"kind": ["tights", "socks"],
                                       "surface": list(умови_речі.СЛОВНИК["surface"])}
        текст = json.dumps(дані, ensure_ascii=False)
        причина = "lists every answer of this key; name only the ones her words cover"

        нове, _, прочитане = ч1.розібрати(текст, репліки)
        self.assertNotIn("wishes", прочитане.прийняті)
        self.assertNotIn("бажання", нове)
        self.assertEqual([(в.ключ, в.поле, в.чому) for в in прочитане.відкинуті],
                         [("wishes", "wishes[0].record.surface", причина)])
        self.assertEqual(нове["подія"].значення, "mourning")
        self.assertEqual([р["про"] for р in нове["опис_дня"].значення], ["occasion", "wishes"])

        с, збій, запити = прогнати(репліки, [{"текст": текст}] * 2)
        self.assertEqual(json.loads(запити[1].модель["messages"][0]["content"])["retry"]["rejected"],
                         [{"field": "wishes[0].record.surface", "reason": причина}])
        self.assertEqual((збій.вид, збій.поле), ("схема", "wishes[0].record.surface"))
        self.assertEqual(с.сказала["бажання"].значення, НЕВІДОМО)
        self.assertEqual(с.сказала["подія"].значення, "mourning")

        # Ключ, де названо не всі слова, — чинний запис: «срібні» — одне з кольорів металу.
        срібні = json.dumps({**json.loads(текст), "wishes": [{"record": {"metal": ["silver"]}, "words": [6, 7, 8]}]},
                            ensure_ascii=False)
        нове, _, прочитане = ч1.розібрати(срібні, репліки)
        self.assertEqual(прочитане.відкинуті, ())
        self.assertEqual(нове["бажання"].значення, ({"metal": ("silver",)},))
        self.assertEqual(нове["бажання"].уривок, ("прикраси хочу срібні",))

    def test_відмова_від_ознаки_цілком(self):
        """#6785: «без рисунків» — один запис (`рисунок` «є»), що знімає все з такою ознакою; річ без неї й річ, про яку
        запис мовчить, лишаються. Відмова окремою на кожен мотив знімає те саме. Усі слова ключа одним записом — не
        запис речі, ні в відмові, ні в бажанні."""
        from ядро import під_день, умови_речі
        from ядро.питання_речі import РЕДАКЦІЯ

        def сукня(ід, принт):
            return річ.читати({"id": ід, "слот": "сукня", "фото": ["x.jpg"],
                               "запис": {"редакція": РЕДАКЦІЯ, "рядки": "place dress | kind dress" + принт}})

        речі = [сукня("квіти", "\npattern what floral"), сукня("смужка", "\npattern what stripe"),
                сукня("без_назви", "\npattern what other; size small"), сукня("однотонна", " | pattern none"),
                сукня("мовчить", "")]
        репліки = [{"хто": "вона", "текст": "на роботу без рисунків узагалі"}]
        мотиви = list(умови_речі.СЛОВНИК["pattern.what"])
        причина = "lists every answer of this key; name only the ones her words cover"

        def розібрати(поле, *записи):
            текст = json.dumps({"reply": "Добре.", "need": "none", "app_action": {"intent": "not_requested"},
                                поле: [{**({"kind": "item"} if поле == "refusals" else {}), "record": з,
                                        "words": [3, 4, 5]} for з in записи]}, ensure_ascii=False)
            нове, _, прочитане = ч1.розібрати(текст, репліки)
            return нове, [(в.ключ, в.чому) for в in прочитане.відкинуті if в.ключ == поле]

        def відмови(*записи):
            нове, відкинуті = розібрати("refusals", *записи)
            self.assertEqual(відкинуті, [])
            return нове["відмови"].значення

        def знято(межі):
            return {р.ід for р in речі if під_день.відмова(р, межі)}

        self.assertEqual(знято(відмови({"pattern": ["any"]})), {"квіти", "смужка", "без_назви"})
        self.assertEqual(list(відмови({"pattern": ["any"]})["речі"]), [{"pattern": ("any",)}])
        self.assertEqual(знято(відмови({"pattern.what": ["floral"]})), {"квіти"})
        self.assertEqual(знято(відмови({"pattern.what": ["floral"]}, {"pattern.what": ["stripe"]})), {"квіти", "смужка"})

        for поле, ключ in (("refusals", "відмови"), ("wishes", "бажання")):
            for запис_ in ({"pattern.what": мотиви}, {"pattern": ["none", "any"]}):
                with self.subTest(поле=поле, запис=list(запис_)):
                    нове, відкинуті = розібрати(поле, запис_)
                    self.assertNotIn(ключ, нове)
                    self.assertIn((поле, причина), відкинуті)

    def test_загальне_слово_про_речі_записано_видами_місця(self):
        """17745 (наряд #5651): «прикраси хочу срібні» Sonnet записував бажанням лише з тоном металу, без виду
        (прогін 07.12-3), і бажання ставило «за» кожній речі з білим металом — взуттю, сумкам, поясам. Тепер загальне
        слово запис несе ключем `місце` з кожним місцем прикрас, і бажання діє лише на прикраси."""
        from ядро import договір_розмови, під_день, річ
        from ядро.питання_речі import РЕДАКЦІЯ

        # Відповідь Sonnet за підпискою на запит цієї гілки (`аудит/проби/sonnet-підписка-срібло-1012/`), запис
        # бажання — словами таблиці речі.
        обмін = json.loads((Path(__file__).with_name("фікстури") / "розмова_ж2_похорон_срібло-sonnet-1012.json")
                           .read_text(encoding="utf-8"))
        розмова = обмін["conversation"]
        репліки = [{"хто": "вона", "текст": р["text"]} for р in розмова]
        с, збій, запити = прогнати(репліки, [{"текст": обмін["відповідь"]}] * 2)
        self.assertIsNone(збій)
        self.assertEqual(len(запити), 1)
        запит = json.loads(запити[0].модель["messages"][0]["content"])
        self.assertEqual(запит["conversation"], розмова)
        місце = запит["task"]["answer_schema"]["$defs"][договір_розмови.ЗАПИС_РЕЧІ]["properties"]["place"]
        прикраси = ("earrings", "necklace", "bracelet", "ring", "brooch")
        self.assertTrue(set(прикраси) <= set(місце))
        self.assertTrue(any("When she names a place (footwear, jewellery, something on top), give place instead" in п for п in запит["task"]["rules"]))

        self.assertEqual(с.сказала["бажання"].значення, ({"place": прикраси, "metal": ("silver",)},))
        self.assertEqual(с.сказала["бажання"].уривок, ("прикраси хочу срібні",))
        self.assertEqual(знання.метал_її_прикрас(с), "silver")

        речі = {ід: річ.читати({"id": ід, "слот": місце_, "назва": ід, "ціна": 1000, "запис": {
                    "редакція": РЕДАКЦІЯ, "рядки": f"place {місце_слота(місце_)} | kind {вид} | metal {метал}"}})
                for ід, місце_, вид, метал in (("сережки срібні", "сережки", "studs", "silver"),
                                               ("кулон срібний", "кольє", "pendant", "silver"),
                                               ("сережки золоті", "сережки", "hoops", "gold"),
                                               ("черевики з срібною пряжкою", "взуття", "flat ankle boots", "silver"),
                                               ("сумка зі срібною фурнітурою", "bag", "bag", "silver"),
                                               ("ремінь зі срібною пряжкою", "пояс", "buckle belt", "silver"))}
        д = під_день.День(бажання=tuple(("wishes", з, None) for з in с.сказала["бажання"].значення))
        self.assertEqual({ід for ід, р in речі.items() if вимоги.бажана(р, д)}, {"сережки срібні", "кулон срібний"})

    def test_дія_застосунку_без_питання_й_помічниці(self):
        """17752, 17753 (наряд #5651): у прогоні пачки 10.12 на Sonnet (ж1_палітра_й_образи_з_розмови) кожна з чотирьох
        реплік на прохання дії застосунку («Покажи мою палітру», «Покажи мої збережені образи», «Відкрий останній»)
        кінчалась «що за вихід?», а хід «Покажи мої збережені образи» мав `need app`: помічниця, якої ніхто не питав,
        казала «збережених образів нема» поруч із карткою «Збережені образи — 2». Тепер договір розмови каже: хід, де
        вона лише просить дію застосунку з інструментів, — `need none` (дія відповідає їй сама), а репліка лише каже, що
        робить застосунок, як його кнопка, без питання (Е2-усе-з-розмови п.7). Запит кожного ходу ядро складає на тих
        самих репліках і екрані; відповідь Sonnet за підпискою на нього — та сама дія, що й ДО, `need none`, без «?».
        SHA-256 запиту у фікстурі — звідки відповідь, а не замок: інші пункти запиту розмови міняють інші кроки (пункт
        12 — #5715), а відповідь — про пункти 14 і 16."""
        import conversation_tools

        # Відповіді Sonnet за підпискою на запити цієї гілки (`аудит/проби/sonnet-підписка-дія-1012/`).
        обмін = json.loads((Path(__file__).with_name("фікстури") / "розмова_ж1_палітра_й_образи-sonnet-1012.json")
                           .read_text(encoding="utf-8"))
        дії = []
        for хід in обмін["ходи"]:
            with self.subTest(запис=хід["запис"]):
                репліки = [{"хто": "вона" if р["who"] == "her" else "стилістка", "текст": р["text"]}
                           for р in хід["conversation"]]
                г = ч1.хід({"сказано": "Гаразд.", "репліки": репліки, "ситуація": None, "дата": "2026-12-10", "модель": None,
                            "інструменти": conversation_tools.для_ядра(хід["екран"])})
                запит = json.loads(next(г).модель["messages"][0]["content"])
                правила = запит["task"]["rules"]
                self.assertTrue(any(п.startswith("need is what the app does after said_to_her: none — it answered "
                                                 "her, she only talked, or she only asks for an app action from "
                                                 "tools (the action answers her);") for п in правила))
                try:
                    г.send({"текст": хід["відповідь"]})
                except StopIteration as кінець:
                    _, збій, частини = кінець.value
                self.assertIsNone(збій)
                self.assertEqual(частини["need"], "none")
                дії.append(частини["tool"])
        self.assertEqual(дії, [{"name": "set_palette", "args": {}},
                               {"name": "set_palette", "args": {"gamut": "приглушені", "base": "stylist"}},
                               {"name": "looks", "args": {}},
                               {"name": "looks", "args": {"id": "стенд-збережений-2#0"}}])

    def test_підказка_лише_з_кінцем_репліки_без_нового_ходу(self):
        слово = "Що тобі не до вподоби?"
        початок = {"need": "case", "app_action": {"intent": "not_requested"}}
        for стать in ("woman", "man"):
            for зразок in ("Без підборів", "~М або 46", [], None):
                with self.subTest(стать=стать, зразок=зразок):
                    в = протокол.розмова({"розмова": "т", "репліки": її("Планую прогулянку"), "дата": "2026-12-20",
                                          "профіль": {"sex": стать},
                                          "модель": {"вікно": 128_000, "межа_повідомлень": 200_000, "вихід": 1_000}})
                    перший, = в["запити"]
                    self.assertNotIn('"hint"', перший["модель"]["messages"][0]["content"])
                    далі = протокол.відповідь(в["сесія"], перший["ключ"], {"текст": слово})
                    запис, = далі["запити"]
                    self.assertEqual(запис["сказано"], слово)
                    self.assertIn('"hint"', запис["модель"]["messages"][0]["content"])
                    ключ = запис["ключ"]
                    відповідь = {**початок, "facts": {"day_of_week": None}}
                    if зразок is not None:
                        відповідь["hint"] = зразок
                    кінець = протокол.відповідь(в["сесія"], ключ, {"текст": json.dumps(відповідь)})
                    self.assertTrue(кінець["кінець"])
                    self.assertEqual(кінець["відповідь"].get("hint"), зразок if isinstance(зразок, str) else None)
                    self.assertNotIn("hint", кінець["ситуація"]["сказала"])

    def test_без_кольорів_профілю_модель_знає_що_набору_ще_нема(self):
        """#5651: без кольорів у профілі ряду основ готувати нема з чого — підготовки у схемі нема, а запит каже моделі
        записати названий колір і чому набору ще нема. Із кольорами запит той самий, що був."""
        import conversation_tools

        def запит(**екран):
            г = ч1.хід({"сказано": "Гаразд.", "репліки": [*її("Хочу зелену основу")], "дата": "2026-12-20",
                        "модель": {"вікно": 128_000, "межа_повідомлень": 100_000, "вихід": 1_000},
                        "інструменти": conversation_tools.для_ядра(
                            {"палітра": [{"ід": "середні", "частина": "gamut"}], **екран})})
            return next(г).модель["messages"][0]["content"]

        звичайний, без = запит(), запит(без_кольорів=True)
        self.assertEqual(звичайний, запит(без_кольорів=False))
        self.assertIn('"prepare_base":{', звичайний)
        self.assertNotIn('"prepare_base":{', без)
        self.assertNotIn("are not in her profile yet", звичайний)
        self.assertIn("are not in her profile yet", без)

    def test_підготовка_основи_іншої_гами_і_вибір_із_переліку(self):
        """#6669: підготовка доступна й за відкритого ряду; після неї ключ — лише з наданого переліку, відкинутий виклик
        має повний повтор, а відповідь без виклику — слова моделі, не збій."""
        import conversation_tools
        from ядро import договір_розмови

        репліка = "Хочу приглушену гаму й сіруватий синій"
        гами = [{"ід": ід, "частина": "gamut"} for ід in ("середні", "приглушені")]
        підготовка = {"gamut": "приглушені", "prepare_base": True}
        вибір = {"gamut": "приглушені", "base": "grayish_blue"}

        def хід(база=None, *, підготовлено=False, історія=()):
            """Створює той самий хід із переліком, що його надав екран."""
            перелік = гами + ([{"ід": база, "частина": "base"}] if база else [])
            return ч1.хід({"сказано": "Гаразд.", "репліки": [*історія, *її(репліка)], "дата": "2026-12-20",
                            "модель": {"вікно": 128_000, "межа_повідомлень": 100_000, "вихід": 1_000},
                            "інструменти": conversation_tools.для_ядра(
                                {"палітра": перелік, "палітра_підготовлена": підготовлено})})

        def відповідь(аргументи, слова=(1, 2)):
            """Формує записану відповідь моделі на прохання про палітру."""
            return {"текст": json.dumps({"reply": "Гаразд.", "need": "none", "facts": {}, "app_action": {
                "intent": "requested", "words": list(слова),
                "tool": {"name": "set_palette", "args": аргументи}}})}

        for база in (None, "moderate_blue"):
            with self.subTest(база=база):
                г = хід(база)
                self.assertEqual(next(г).вид, "розмова")
                with self.assertRaises(StopIteration) as кінець:
                    г.send(відповідь(підготовка))
                _, збій, частини = кінець.exception.value
                self.assertIsNone(збій)
                self.assertEqual(частини["tool"]["args"], підготовка)

        for аргументи in (dict(вибір, base="arbitrary_blue"), підготовка, dict(вибір, prepare_base=True)):
            for виправлено in (True, False):
                with self.subTest(відкинуто=аргументи, виправлено=виправлено):
                    г = хід("grayish_blue", підготовлено=True)
                    next(г)
                    повтор = json.loads(г.send(відповідь(аргументи)).модель["messages"][0]["content"])
                    self.assertTrue(повтор["retry"]["rejected"][0]["field"].startswith("app_action"))
                    with self.assertRaises(StopIteration) as кінець:
                        г.send(відповідь(вибір if виправлено else аргументи))
                    _, збій, частини = кінець.exception.value
                    self.assertEqual(збій is None, виправлено)
                    self.assertEqual(частини.get("tool"), {"name": "set_palette", "args": вибір} if виправлено else None)
                    self.assertEqual("основу_не_прийнято" in частини, not виправлено)

        for текст in (json.dumps({"need": "none", "facts": {},
                                  "app_action": {"intent": "not_requested"}}),
                      відповідь({"base": "grayish_blue"})["текст"], відповідь({"gamut": "приглушені"})["текст"]):
            with self.subTest(прийнято=текст):
                г = хід("grayish_blue", підготовлено=True)
                next(г)
                with self.assertRaises(StopIteration) as кінець:
                    г.send({"текст": текст})
                _, збій, частини = кінець.exception.value
                self.assertIsNone(збій)
                self.assertNotIn("основу_не_прийнято", частини)

        історія = []
        for і in range(75):
            історія += її(f"розповідаю далі про свій день номер {і}, " + "і ще трохи слів про погоду та дорогу " * 10)
            історія.append({"хто": "стилістка", "текст": "Записала."})
        останні_слова = len(договір_розмови.слова_її(історія).межі) + 1
        for підготовлено, база, аргументи in ((False, None, підготовка), (False, "moderate_blue", підготовка),
                                             (True, "grayish_blue", вибір)):
            with self.subTest(зведення_з_рядом=база):
                г = хід(база, підготовлено=підготовлено, історія=історія)
                self.assertEqual(next(г).вид, "зведення")
                з = г.send({"текст": "Вона розповідала про погоду й дорогу."})
                self.assertEqual(з.вид, "розмова")
                self.assertIn("Вона розповідала про погоду й дорогу.", з.модель["messages"][0]["content"])
                self.assertLessEqual(з.розмір["messages_utf16_units"], 100_000)
                with self.assertRaises(StopIteration) as кінець:
                    г.send(відповідь(аргументи, (останні_слова, останні_слова + 1)))
                _, збій, частини = кінець.exception.value
                self.assertIsNone(збій)
                self.assertEqual(частини["tool"]["args"], аргументи)

    def test_чотири_кольори_в_розмові_й_заміна_тла(self):
        import conversation_tools

        дата = "2026-12-20"
        барви = {"base": "medium_gray", "light": "white", "dark": "black", "accent": "strong_purple"}
        екран = {"палітра": [{"ід": к, "частина": "hue"} for к in барви.values()]}
        г = ч1.хід({"сказано": "Гаразд.", "дата": дата, "репліки": її("Сіре з білим, чорним і фіолетовим"),
                    "ситуація": None, "інструменти": conversation_tools.для_ядра(екран)})
        self.assertEqual(next(г).вид, "розмова")
        слова = [1, 2, 3, 4, 5, 6]
        в = {"reply": "Гаразд.", "need": "none", "facts": {}, "app_action": {
            "intent": "requested", "words": слова, "tool": {"name": "set_palette", "args": барви}},
            "story": [{"text": "Grey with black, white and purple.", "about": "palette", "words": слова}]}
        with self.assertRaises(StopIteration) as кінець:
            г.send({"текст": json.dumps(в)})
        день, збій, частини = кінець.exception.value
        self.assertIsNone(збій)
        self.assertEqual(частини["tool"]["args"], барви)
        self.assertEqual({р: к for р, к, *_ in день.слова_барв}, барви)
        новий = ч1.правка(день, "барви_набору", {"light": "stylist", "dark": "deep_blue"}, дата)
        self.assertEqual({р for р, *_ in новий.слова_барв}, {"base", "accent"})

    def test_слова_йдуть_за_кольором_на_інше_місце(self):
        import conversation_tools
        from ядро import запит

        перші = {"base": "black", "light": "white", "accent": "strong_purple"}
        разом = {"base": "strong_purple", "dark": "black", "light": "white", "accent": "vivid_yellow"}
        екран = {"палітра": [{"ід": к, "частина": "hue"} for к in разом.values()]}

        def хід(день, текст, барви, поле, групи):
            г = ч1.хід({"сказано": "Гаразд.", "дата": "2026-12-20", "репліки": її(текст),
                        "ситуація": день.в_json() if день else None, "інструменти": conversation_tools.для_ядра(екран)})
            next(г)
            в = {"reply": "Гаразд.", "need": "none", "facts": {}, "app_action": {
                "intent": "requested", "words": list(range(1, len(текст.split()) + 1)),
                "tool": {"name": "set_palette", "args": барви}},
                поле: [{"record": {"colours.family": к}, "words": н} for к, н, _ in групи],
                "story": [{"text": т, "about": "palette", "words": н} for _, н, т in групи]}
            with self.assertRaises(StopIteration) as кінець:
                г.send({"текст": json.dumps(в)})
            с, збій, частини = кінець.exception.value
            self.assertIsNone(збій)
            self.assertEqual(частини["tool"]["args"], барви)
            return с

        день = хід(None, "чорне з білим і фіолетовий", перші, "wishes",
                   [(["black", "white"], [1, 2, 3], "Black and white."), (["purple"], [5], "Purple.")])
        for роль, колір in (("base", "white"), ("light", "black")):
            новий = ч1.правка(день, "барви_набору", {роль: "stylist"}, None)
            self.assertEqual(запит._випадок(новий)["wishes"]["value"],
                             ({"colours.family": (колір,)}, {"colours.family": ("purple",)}))
            self.assertEqual(запит._випадок(новий)["her_day_in_words"], "Purple.")
        пара = хід(None, "чорне з білим", {"base": "black", "light": "white"},
                   "named_items", [(["black", "white"], [1, 2, 3], "Black and white.")])
        решта = ч1.правка(пара, "барви_набору", {"base": "stylist"}, None)
        self.assertEqual(list(решта.сказала["названі_речі"][0].запис["colours.family"]), ["white"])
        день = хід(день, "і ще жовтий додай", {"accent": "vivid_yellow"}, "named_items", [(["yellow"], [3], "Yellow.")])
        новий = ч1.правка(день, "барви_набору", разом, None)
        self.assertEqual(запит._випадок(новий)["her_day_in_words"], "Black and white. Purple. Yellow.")
        self.assertEqual({р: к for р, к, *_ in новий.слова_барв}, разом)
        self.assertEqual(новий.сказала["бажання"], день.сказала["бажання"])
        self.assertEqual(новий.сказала["названі_речі"], день.сказала["названі_речі"])
        заміна = ч1.правка(новий, "барви_набору", {"base": "strong_green"}, None)
        self.assertEqual(запит._випадок(заміна)["her_day_in_words"], "Black and white. Yellow.")
        self.assertEqual(заміна.сказала["бажання"].уривок, ("чорне з білим",))
        невдала = ч1.правка(день, "барви_набору", перші, None)
        self.assertEqual(запит._випадок(невдала)["her_day_in_words"], "Black and white. Purple.")
        self.assertEqual(невдала.сказала["названі_речі"], НЕВІДОМО)

    def test_підготовлений_хід_палітри_доповнює_записи(self):
        """Друга відповідь тієї самої репліки дістає вже прийнятий день і записує нові поля (#6671)."""
        import conversation_tools

        дата = "2026-12-20"
        репліки = її("Дощ. Беру собаку. Їду на таксі. Хочу приглушену гаму й сірувату основу")
        початкова = ч1.порожня(дата)
        гама = {"ід": "приглушені", "частина": "gamut"}

        def хід(день, аргументи, екран, **дані):
            """Проводить відповідь на тій самій репліці через звичайний читач ядра."""
            г = ч1.хід({"сказано": "Гаразд.", "дата": дата, "репліки": репліки, "ситуація": день.в_json(),
                        "інструменти": conversation_tools.для_ядра(екран)})
            з = next(г)
            в = {"reply": "Гаразд.", "need": "none", "app_action": {
                "intent": "requested", "words": [7, 8, 9, 10, 11, 12],
                "tool": {"name": "set_palette", "args": аргументи}}, **дані}
            with self.assertRaises(StopIteration) as кінець:
                г.send({"текст": json.dumps(в)})
            return json.loads(з.модель["messages"][0]["content"]), кінець.exception.value

        опади = {"value": "rain", "words": [1]}
        опис = [{"text": "She is taking her dog with her.", "about": "other", "words": [2, 3]}]
        _, (перша, збій, частини) = хід(початкова, {"gamut": "приглушені", "prepare_base": True},
                                     {"палітра": [гама]}, facts={"precipitation": опади}, story=опис)
        self.assertIsNone(збій)
        self.assertTrue(частини["tool"]["args"]["prepare_base"])
        екран = {"палітра": [гама, {"ід": "grayish_blue", "частина": "base"}], "палітра_підготовлена": True}
        вибір = {"base": "grayish_blue", "gamut": "приглушені"}
        рух = {"value": "sit", "words": [4, 5, 6]}
        for дані in ({"facts": {"movement": рух}}, {"facts": {"movement": рух, "precipitation": опади}, "story": опис}):
            with self.subTest(повторено="story" in дані):
                тіло, (друга, збій, частини) = хід(перша, вибір, екран, **дані)
                self.assertIn("Дощ", json.dumps(тіло["situation_so_far"], ensure_ascii=False))
                self.assertIsNone(збій)
                self.assertEqual(друга.сказала["опади"], перша.сказала["опади"])
                self.assertEqual(друга.сказала["опис_дня"], перша.сказала["опис_дня"])
                self.assertEqual(друга.сказала["рух"].значення, "sit")
                self.assertEqual(частини["tool"]["args"], вибір)

    def test_ожеледиця_її_словом_поверхня_лід(self):
        """ФАКТИ-ДНЯ п.9 (наряд Суд-наново, тема 10): ризик ожеледиці — факт лише з поверхні Ситуації, а поверхня
        не мала значення для льоду, і «ожеледиця» лишалась тільки в описі дня. Тепер `surface` має код `ice`: договір
        розмови дає його моделі, Ситуація тримає його з її уривком, стилістка дістає в `day`, а картка показує словом
        «ожеледиця» з тієї самої таблиці внутрішньої мови."""
        import внутрішня_мова
        from ядро import запит

        репліки = її("на роботу пішки, на вулиці ожеледиця")
        с, збій, запити = прогнати(репліки, [{"текст": ситуації._в({
            "occasion": {"value": "work", "quote": "на роботу"}, "surface": {"value": "ice", "quote": "ожеледиця"}})}])
        self.assertIsNone(збій)
        схема = json.loads(запити[0].модель["messages"][0]["content"])["task"]["answer_schema"]
        self.assertIn("ice", схема["properties"]["facts"]["properties"]["surface"]["enum"])
        self.assertEqual((с.сказала["поверхня"].значення, с.сказала["поверхня"].уривок), ("ice", "ожеледиця"))
        self.assertEqual(запит._день(с)["surface"]["value"], "ice")
        self.assertIn(("поверхня", "ice"), [(р["поле"], р["значення"]) for р in ч1.картка_сценарію(с, репліки)["рядки"]])
        self.assertEqual(внутрішня_мова.ТАБЛИЦЯ[внутрішня_мова.ПОЛЯ_КОДІВ_ЯДРА["поверхня"]]["ice"], "ожеледиця")

    def test_письмовий_дрес_код_ставить_смугу_без_вечірнього_підйому(self):
        """ФАКТИ-ДНЯ п.1 (наряд Суд-наново, тема 12): письмова вимога до одягу — hard (K-KOH-05), а розмова мала лише
        ошатність. Тому код губився, і вечір піднімав смугу на щабель (K-KOH-06): «смарт-кежуал на запрошенні»
        увечері ставало 7, «коктейль» — 8 (проба Sonnet ДО у PR). Тепер `dress_code` — факт договору: вечір смуги з
        письмовим кодом не підіймає; щабель — той, що модель вивела з тих самих слів (правило драбини:
        semi-formal весілля вдень — не коктейль), а без нього — щабель драбини коду, як плитка. Стилістка дістає код у
        `day`, картка — рядок «Дрес-код». Рука сильніша за старіший код, новіший код — за руку."""
        import внутрішня_мова
        from ядро import запит

        вечір = [{"place": "restaurant_casual", "part_of_day": "evening", "quote": "ввечері ресторан"}]

        def день(слова, факти, етапи=вечір, відомий=None):
            return прогнати(її(слова), [{"текст": ситуації._в(факти, stages=етапи)}], *([відомий] if відомий else []))

        def код(значення, уривок="дрес-код", ошатність=None, її=None):
            факти = {"dress_code": {"value": значення, "quote": уривок}}
            if ошатність:
                факти["formality"] = {"value": ошатність, "quote": її or уривок}
            return факти

        випадки = {"smart_casual": ("neat", (5.0, 6.0)), "cocktail": ("smart", (7.0, 7.0))}
        for значення, (ошатність, смуга) in випадки.items():
            with self.subTest(код=значення):
                с, збій, _ = день(f"в суботу ввечері ресторан, на запрошенні дрес-код {значення}",
                                  код(значення, ошатність=ошатність))
                self.assertIsNone(збій)
                self.assertEqual(с.сказала["письмовий_код"].значення, значення)
                self.assertEqual(с.виведено["смуга_ошатності"].значення, смуга)
                self.assertEqual(с.виведено["смуга_ошатності"].з_чого, ("ошатність", "письмовий_код"))
                self.assertEqual(запит._день(с)["dress_code"]["value"], значення)
                self.assertIn(("письмовий_код", значення),
                              [(р["поле"], р["значення"]) for р in ч1.картка_сценарію(с, її("…"))["рядки"]])
        self.assertEqual(внутрішня_мова.ПОЛЯ_КОДІВ_ЯДРА["письмовий_код"], "dress_code")

        # semi-formal на весіллі вдень: модель з тих самих слів вивела neat — щабель її, а не smart драбини коду.
        с, _, _ = день("весілля подруги вдень, на запрошенні semi-formal", код("semi_formal", "semi-formal", "neat"),
                       [{"place": "wedding", "part_of_day": "day", "quote": "весілля подруги вдень"}])
        self.assertEqual(с.виведено["смуга_ошатності"].значення, (5.0, 6.0))
        # Ошатність з інших її слів щабля коду не ставить: щабель драбини коду, без підйому.
        с, _, _ = день("ввечері ресторан, хочу охайно, на запрошенні дрес-код коктейль",
                       код("cocktail", "дрес-код коктейль", "neat", "хочу охайно"))
        self.assertEqual((с.виведено["смуга_ошатності"].значення, с.виведено["смуга_ошатності"].з_чого),
                         ((7.0, 7.0), ("письмовий_код",)))

        # «Прибрати» на рядку картки знімає саме письмовий код, а не ошатність, яку плитка «дрес-код» форми несе
        # (`ПОЛЯ_ФОРМИ`). Без коду діє засвідчена світська норма (K-KOH-06).
        звичай = код("smart_casual", ошатність="neat")
        звичай["formality"].update(branch="social", derived=True)
        с, _, _ = день("в суботу ввечері ресторан, на запрошенні дрес-код смарт-кежуал", звичай)
        прибрано = ч1.правка(с, "письмовий_код", None, ситуації.ДАТА)
        self.assertEqual(прибрано.сказала["письмовий_код"].значення, НЕВІДОМО)
        self.assertEqual(прибрано.сказала["ошатність"], с.сказала["ошатність"])
        self.assertEqual(прибрано.виведено["смуга_ошатності"].значення, (7.0, 7.0))

        # Рука на ошатності — її новіше слово про рівень — сильніша за старіший письмовий код.
        тапнуто = ч1.правка(с, "дрес_код", "cocktail", ситуації.ДАТА)
        self.assertEqual(тапнуто.сказала["письмовий_код"].значення, "smart_casual")
        self.assertEqual(тапнуто.виведено["смуга_ошатності"].значення, (7.0, 7.0))
        # Новіший письмовий код — сильніший за руку, хоч хід і не переписав ошатності (рецензія #5579).
        с, збій, _ = день("ой, на запрошенні дрес-код black tie", код("black_tie", "дрес-код black tie"), [],
                          тапнуто)
        self.assertIsNone(збій)
        self.assertEqual(с.сказала["ошатність"].значення, НЕВІДОМО)
        self.assertEqual((с.виведено["смуга_ошатності"].значення, с.виведено["смуга_ошатності"].з_чого),
                         ((9.0, 9.0), ("письмовий_код",)))
        # Старіший код, який хід лише повторив, руки не знімає.
        розмова = її("в суботу ввечері ресторан, на запрошенні дрес-код смарт-кежуал") + її("а взуття яке?")
        с, збій, _ = прогнати(розмова, [{"текст": ситуації._в(код("smart_casual", "дрес-код смарт-кежуал"))}], тапнуто)
        self.assertIsNone(збій)
        self.assertEqual(с.сказала["ошатність"], тапнуто.сказала["ошатність"])
        self.assertEqual(с.виведено["смуга_ошатності"].значення, (7.0, 7.0))

        # Її прохання і виведена світська норма дають різні підстави на тому самому щаблі.
        с, _, _ = день("в суботу ввечері ресторан, хочу охайно",
                       {"formality": {"value": "neat", "quote": "охайно", "branch": "social"}})
        self.assertEqual(с.виведено["смуга_ошатності"].значення, (5, 6))
        с, _, _ = день("в суботу ввечері ресторан з друзями",
                       {"formality": {"value": "neat", "quote": "ресторан з друзями", "derived": True, "branch": "social"}})
        self.assertEqual(с.виведено["смуга_ошатності"].значення, (7, 7))

    def test_розмова_розрізняє_null_і_пропуск_поля(self):
        відомий = ситуації.ситуація("с2")
        слова = її("нічого додати")
        повна = ситуації.повна_відповідь({"reply": "Зрозуміло."})
        с, збій, _ = прогнати(слова, [{"текст": json.dumps(повна)}], відомий)
        self.assertIsNone(збій)
        self.assertEqual(с.сказала["подія"], відомий.сказала["подія"])
        self.assertEqual(с.сказала["смуга_погоди"], відомий.сказала["смуга_погоди"])

        без_наміру = {к: в for к, в in повна.items() if к != "app_action"}
        без_події = {**повна, "facts": {к: в for к, в in повна["facts"].items() if к != "occasion"}}
        # без рішення про дію — дію не прийнято, повтор лише про неї, а текст їй і факти йдуть далі (#5327; корінь
        # `Е2-межі`, п.2, п.5)
        с, збій, запити = прогнати(слова, [{"текст": json.dumps(без_наміру)}] * 2, відомий)
        self.assertEqual((збій.вид, збій.поле), ("схема", "app_action"))
        self.assertEqual(json.loads(запити[1].модель["messages"][0]["content"])["retry"]["rejected"],
                         [{"field": "app_action", "reason": "required field is missing"}])
        self.assertEqual((с.версія, с.сказала), (відомий.версія, відомий.сказала))
        # факту без ключа нема — як null: записане лишається, повтору нема
        с, збій, запити = прогнати(слова, [{"текст": json.dumps(без_події)}], відомий)
        self.assertIsNone(збій)
        self.assertEqual(len(запити), 1)
        self.assertEqual(с.сказала["подія"], відомий.сказала["подія"])

    def test_записана_відповідь_руки_в_огорожі(self):
        текст = ВІДПОВІДІ_РОЗМОВИ["рука"]
        гола = розбір.прочитати({"текст": текст}, "вибір", None)
        self.assertEqual(гола["chosen"], "ease_the_knot")
        self.assertEqual(розбір.прочитати({"текст": f"```json\n{текст}\n```"}, "вибір", None), гола)

    def test_записані_огорожі_дають_той_самий_діагноз(self):
        """Огорожа довкола записаної відповіді — лише рядок журналу: прийняте й відкинуте ті самі, що без неї."""
        def вердикт(текст, репліки):
            нове, частини, прочитане = ч1.розібрати(за_номерами(текст, репліки), репліки)
            return (нове, частини, [(в.ключ, в.поле) for в in прочитане.відкинуті], прочитане.вид,
                    tuple(з for з in прочитане.журнал if з != "fence"))

        відповіді = биті = 0
        for записана in ВІДПОВІДІ_РОЗМОВИ["мамай"]:
            репліки = [{"хто": "вона" if р["who"] == "her" else "стилістка", "текст": р["text"]}
                       for р in записана["репліки"]]
            сире = записана["текст"]
            рядки = сире.strip().splitlines()
            with self.subTest(джерело=записана["джерело"]):
                self.assertEqual((рядки[0], рядки[-1]), ("```json", "```"))
                гола = "\n".join(рядки[1:-1])
                діагноз = вердикт(сире, репліки)
                self.assertEqual(діагноз, вердикт(гола, репліки))
                биті += діагноз[3] == "не_json"
                if діагноз[3] != "не_json":  # обірваний JSON — без об'єкта, огорожі в журналі нема
                    self.assertIn("fence", ч1.розібрати(сире, репліки)[2].журнал)
                відповіді += 1
        self.assertEqual((відповіді, биті), (58, 2))

    def test_читач_дає_діагноз_на_записаних_відповідях_qwen(self):
        import conversation_tools

        відповіді = 0
        інструменти = conversation_tools.для_ядра({})
        for сцена in ВІДПОВІДІ_РОЗМОВИ["qwen"]:
            for спроба, текст in enumerate(сцена["відповіді"], 1):
                відповіді += 1
                with self.subTest(сцена=сцена["сцена"], спроба=спроба):
                    _, _, прочитане = ч1.розібрати(за_номерами(текст, її(сцена["репліка"])), її(сцена["репліка"]),
                                                   інструменти)
                    for в in прочитане.відкинуті:
                        self.assertTrue(в.поле)
                        self.assertTrue(в.чому)
        self.assertEqual(відповіді, 46)

    def test_повтор_називає_ваду_під_огорожею(self):
        добра = ситуації._в({"occasion": {"value": "theatre", "quote": "театр"}})
        погана = json.dumps({**json.loads(добра), "need": {"enum": ["case"]}}, ensure_ascii=False)
        for текст in (погана, f"```json\n{погана}\n```"):
            с, збій, запити = прогнати(її("театр"), [{"текст": текст}, {"текст": f"```json\n{добра}\n```"}])
            self.assertIsNone(збій)
            self.assertEqual(с.сказала["подія"].значення, "theatre")
            повтор = json.loads(запити[1].модель["messages"][0]["content"])["retry"]
            self.assertEqual(повтор["rejected"], [{"field": "need", "reason": "expected string"}])

    def test_текст_навколо_огорожі_не_відкидає(self):
        """Текст довкола й друга огорожа — журнал форми, а не вада: читач бере перший JSON-об'єкт (п.3)."""
        огорожа = '```json\n{"facts":{},"app_action":{"intent":"not_requested"}}\n```'
        for текст in (f"Відповідь:\n{огорожа}", f"{огорожа}\nДякую.", f"{огорожа}\n{огорожа}"):
            with self.subTest(текст=текст):
                _, частини, прочитане = ч1.розібрати(текст, [])
                self.assertEqual(частини, {"need": "none"})
                self.assertEqual(прочитане.відкинуті, ())
                self.assertIn("text_around", прочитане.журнал)

    def test_година_й_градуси_лише_уривком(self):
        """Т2. Години й градуси — лише в її уривках; до запиту уривки не йдуть. Межа смуги погоди в `day`
        (`weather_band_range`) — означення самої смуги (`сценарій.МЕЖІ_СМУГ`), не її градуси: тіло звіряють без неї
        (рішення менеджера 10.12 у #5654). У с2 її «мінус вісім» збігається з межею frost — тому с2 і тут."""
        чужі = ("19:30", "16:00", "вісім", "-8", "−8", "+12")
        с4, с5, с2 = (ситуації.ситуація(с) for с in ("с4", "с5", "с2"))
        self.assertEqual(тіло_руки1(с2)["day"]["weather_band_range"], "-8 to below 2 C")
        for с in (с4, с5, с2):
            текст = без_уривків(с)
            запит_руки = тіло_руки1(с)
            запит_руки["day"].pop("weather_band_range", None)
            тіло = json.dumps(запит_руки, ensure_ascii=False)
            for ч in чужі:
                with self.subTest(версія=с.версія, чуже=ч):
                    self.assertNotIn(ч, текст)
                    self.assertNotIn(ч, тіло)
        self.assertEqual(с4.сказала["етапи"][0].частина_дня, "evening")
        self.assertEqual(с5.сказала["етапи"][0].частина_дня, "day")
        self.assertEqual(с2.сказала["смуга_погоди"].значення, "frost")

    def test_друге_місце_має_етап(self):
        """Т3. Два етапи с5, другий — заклад; запит несе обидва; запис старого договору — `Збій{схема}`."""
        с = ситуації.ситуація("с5")
        етапи = с.сказала["етапи"]
        self.assertEqual(len(етапи), 2)
        self.assertEqual(етапи[1].місце, "restaurant_upscale")
        self.assertEqual([е["place"] for е in тіло_руки1(с)["day"]["stages"]], ["unknown", "restaurant_upscale"])
        слова = ситуації.СЦЕНИ["с5"][0][0]
        с2, збій, _ = прогнати(її(слова), [{"текст": запис("с5", 1)}] * 2)
        self.assertEqual(збій.вид, "схема")
        self.assertEqual(с2.версія, 1)

    def test_пора_року_з_її_слова_чи_дати(self):
        """Т4. Пора — з місяця, який вона назвала, а без нього — з дати."""
        пора = ситуації.ситуація("с5").виведено["пора_року"]
        self.assertEqual((пора.значення, пора.джерело, пора.з_чого), ("summer", "код", ("місяць",)))
        пора = ситуації.ситуація("с6", ходів=1, дата="2026-11-20").виведено["пора_року"]
        self.assertEqual((пора.значення, пора.джерело), ("autumn", "дата"))
        for сцена in ("с5", "с6"):
            _, збій, _ = прогнати(її(ситуації.СЦЕНИ[сцена][0][0]), [{"текст": запис(сцена, 1)}] * 2)
            self.assertEqual(збій.вид, "схема")

    def test_виведене_не_подано_як_її_слово(self):
        """Т5. Виведене — лише у `виведено`, зі своїм джерелом; погоди не казала — «невідомо», не з місяця."""
        с5, с8 = ситуації.ситуація("с5"), ситуації.ситуація("с8")
        self.assertEqual(с5.виведено["чужий_колір"].значення, НЕВІДОМО)
        self.assertIsNone(с5.виведено["чужий_колір"].джерело)
        self.assertEqual(с5.сказала["подія"].значення, "wedding_guest")
        # мінус десять — сухий мороз, про сіль код мовчить; той самий сніг біля нуля — сіль (K-OUT-44, K-WEA-07)
        self.assertEqual((с8.виведено["сіль"].значення, с8.виведено["сіль"].джерело), (НЕВІДОМО, None))
        біля_нуля = ч1.правка(с8, "смуга_погоди", "frost", ситуації.ДАТА)
        self.assertEqual((біля_нуля.виведено["сіль"].значення, біля_нуля.виведено["сіль"].джерело), (True, "код"))
        self.assertEqual(с5.сказала["смуга_погоди"].значення, НЕВІДОМО)
        self.assertEqual(с5.виведено["пора_року"].джерело, "код")
        for с in (с5, с8):
            for ф in с.виведено.values():
                self.assertNotEqual(ф.джерело, "її_слова")
            картка = ч1.картка_сценарію(с, [])
            for рядок in картка["рядки"]:
                with self.subTest(поле=рядок["поле"]):
                    self.assertEqual(рядок["джерело"] == "її_слова", рядок["блок"] != "виведено")
            self.assertNotIn("сіль", [р["поле"] for р in картка["рядки"]])

    def test_один_повтор_далі_без_змін(self):
        """Т6. Хибний факт двічі: один повтор лише про нього, далі хід іде з прийнятим (текст їй, потреба), а факт —
        не записаний; `Збій` поруч — журнал. Не прийнято нічого — версія та сама, `Збій` для чату (п.6)."""
        погана = ситуації._в({"occasion": {"value": "party", "quote": "на вечірку"}})
        с, збій, запити = прогнати(її("на вечірку"), [{"текст": погана}] * 2)
        self.assertEqual(с.версія, 1)  # хід прийнято, а в дні нічого не змінилось
        self.assertEqual(с.сказала["подія"].значення, НЕВІДОМО)
        self.assertEqual((збій.вид, збій.частина, збій.поле), ("схема", "ситуація", "facts.occasion.value"))
        self.assertEqual(len(запити), 2)
        повтор = json.loads(запити[1].модель["messages"][0]["content"])["retry"]
        self.assertEqual([в["field"] for в in повтор["rejected"]], ["facts.occasion.value"])
        # той самий хід протоколом: кінець із відповіддю, збій — лише що не прийнято
        def протоколом(текст):
            в = json.loads(протокол.виклик(json.dumps({"дія": "розмова", "вхід": {
                "розмова": "т6", "репліки": її("на вечірку"), "дата": ситуації.ДАТА, "сказано": "Гаразд."}}, ensure_ascii=False)))
            while not в["кінець"]:
                з, = в["запити"]
                в = json.loads(протокол.виклик(json.dumps({"дія": "відповідь", "сесія": в["сесія"], "ключ": з["ключ"],
                                                           "відповідь": {"текст": текст}}, ensure_ascii=False)))
            return в
        в = протоколом(за_номерами(погана, її("на вечірку")))
        self.assertEqual((в["ситуація"]["версія"], в["збій"]["вид"], в["відповідь"]["reply"]), (1, "схема", "Гаразд."))
        в = протоколом("Записала: вечірка.")
        self.assertEqual((в["ситуація"]["версія"], в["збій"]["вид"], в["відповідь"]), (1, "не_json", None))

    def test_повтор_не_обрізає_факт(self):
        """Т7. Запис ж3:1 не за договором → повтор складеною: кафе ввечері, обрізаного тексту нема."""
        слова, складена = ситуації.СЦЕНИ["ж3"][0]
        с, збій, запити = прогнати(її(слова), [{"текст": запис("ж3", 1)}, {"текст": складена}])
        self.assertIsNone(збій)
        self.assertEqual(len(запити), 2)
        self.assertIn("retry", json.loads(запити[1].модель["messages"][0]["content"]))
        етап = с.сказала["етапи"][0]
        self.assertEqual((етап.місце, етап.частина_дня), ("cafe", "evening"))
        обрізане = "кава з подругою в кафе о"
        self.assertNotIn(обрізане, json.dumps(тіло_руки1(с), ensure_ascii=False))
        картка = ч1.картка_сценарію(с, її(слова))
        self.assertNotIn(обрізане, [р["уривок"] for р in картка["рядки"]] + картка["не_записано"])
        self.assertEqual(картка["твої_слова"], [слова])

    def test_повтор_лише_про_відкинуте(self):
        """Прийняте з першої спроби лишається (рух, порожній перелік меж, опис), з повтору — лише відкинуте
        («до театру» — не її слова) (корінь `Е2-межі`, п.5)."""
        слова = "Йду в театр пішки, без підборів"
        перша = ситуації._в({"occasion": ситуації._ф("theatre", "до театру"),
                             "movement": ситуації._ф("walk", "пішки")}, refusals=[], story=[])
        повтор = ситуації._в({"occasion": ситуації._ф("theatre", "в театр")},
                              refusals=[{"kind": "feature", "value": "heels", "quote": "без підборів"}],
                              story=[{"text": "She does not want heels.", "about": "refusals", "quote": "без підборів"}])
        с, збій, запити = прогнати(її(слова), [{"текст": перша}, {"текст": повтор}])
        self.assertIsNone(збій)
        self.assertEqual(len(запити), 2)
        self.assertEqual([в["field"] for в in json.loads(запити[1].модель["messages"][0]["content"])["retry"]["rejected"]],
                         ["facts.occasion.words"])
        self.assertEqual(с.сказала["рух"].значення, "walk")
        self.assertEqual((с.сказала["подія"].значення, с.сказала["подія"].уривок), ("theatre", "в театр"))
        self.assertEqual(с.сказала["відмови"].значення, НЕВІДОМО)
        self.assertEqual(с.сказала["опис_дня"].значення, НЕВІДОМО)

    def test_тап_пише_ту_саму_ситуацію(self):
        """Т8. Плитка «Де: Офіс» — та сама `Ситуація`, нова версія, у запиті `place=office` з джерелом `форма`."""
        с = ситуації.ситуація("с8")
        в = json.loads(протокол.виклик(json.dumps({"дія": "правка", "вхід": {
            "ситуація": с.в_json(), "поле": "місце", "значення": "офіс", "дата": ситуації.ДАТА}},
            ensure_ascii=False)))
        self.assertIsNone(в["збій"])
        після = ч1.з_json(в["ситуація"])
        self.assertEqual(після.версія, с.версія + 1)
        етап, = тіло_руки1(після)["day"]["stages"]
        self.assertEqual((етап["place"], етап["source"]), ("office", "hand"))
        self.assertEqual(після.сказала["пішки_хв"], с.сказала["пішки_хв"])

    def test_новий_хід_не_стирає_інших_полів(self):
        """Т9. Другий хід с6 доповнює: субота, місце й перший намір лишаються; правка рукою після слова — новіше
        сильніше й інших полів не чіпає."""
        с = ситуації.ситуація("с6")
        self.assertEqual(с.сказала["день_тижня"].значення, "saturday")
        self.assertEqual(с.сказала["етапи"][0].місце, "restaurant_upscale")
        self.assertEqual([ф.значення for ф in с.сказала["намір"]], ["context_optimal", "conventional"])
        тапнуто = ч1.правка(с, "місце", "офіс", ситуації.ДАТА)
        етап = тапнуто.сказала["етапи"][0]
        self.assertEqual((етап.місце, етап.джерело_поля("місце"), етап.джерело), ("office", "форма", "її_слова"))
        self.assertEqual(тапнуто.сказала["намір"], с.сказала["намір"])
        _, збій, _ = прогнати(її(ситуації.СЦЕНИ["с6"][0][0]), [{"текст": запис("с6", 15)}] * 2, с)
        self.assertEqual(збій.вид, "схема")

    def test_відмова_доходить_до_пулу_запиту_картки(self):
        """Т10. «Без підборів»: пар з каблуком у пулі нема, пара з невідомим каблуком лишається, запит каже відмову."""
        from ядро.питання_речі import РЕДАКЦІЯ

        на_підборах = ["wedge", "block", "tapered", "stiletto"]
        відповідь = ситуації._в({"occasion": ситуації._ф("work", "на роботу")},
                                refusals=[{"kind": "item", "record": {"shoe.heel": на_підборах},
                                           "quote": "без підборів"}])
        с, збій, _ = прогнати(її("на роботу, без підборів"), [{"текст": відповідь}])
        self.assertIsNone(збій)
        межі = {"речі": [{"shoe.heel": tuple(на_підборах)}]}
        self.assertEqual(с.сказала["відмови"].значення, межі)
        def пара(ід, підбор="", крамниця_см=None, **поля):
            крамниця = {} if крамниця_см is None else {"крамниця": {"підбор_см": крамниця_см}}
            return _пара(ід, запис={"редакція": РЕДАКЦІЯ, "рядки": "place shoes | kind pumps" + підбор, **крамниця},
                         **поля)
        на_фото = "\nshoe heel block; heel height 5–8 / over 8"
        каталог = _каталог(пара("підбори", крамниця_см=8, висота_з_крамниці=8),
                           пара("пласкі", на_фото, крамниця_см=0, висота_з_крамниці=0),
                           пара("з_фото", на_фото), пара("невідомо"),
                           пара("число_без_свідчення", каблук_см=8))
        п = пул.зібрати(с, 1, 7, каталог)
        у_пулі = {р["ід"] for р in п.речі}
        self.assertNotIn("підбори", у_пулі)
        self.assertNotIn("з_фото", у_пулі)
        self.assertTrue({"пласкі", "невідомо", "число_без_свідчення"} <= у_пулі)
        self.assertEqual({(в["ід"], в["причина"]) for в in п.відкинуто if в["межа"] == "її_відмова"},
                         {("підбори", "запис"), ("з_фото", "запис")})
        тіло = тіло_руки1(с, каталог)
        self.assertEqual(тіло["case"]["refusals"]["value"], {"речі": [{"shoe.heel": на_підборах}]})

    def test_картка_сценарію_з_полів_ситуації(self):
        """Т36. Рядок картки — поле `Ситуації` раз, зі своїм джерелом; невідомого поля на картці нема."""
        for сцена in ("с5", "с4"):
            с = ситуації.ситуація(сцена)
            картка = ч1.картка_сценарію(с, її(ситуації.СЦЕНИ[сцена][0][0]))
            ключі = [(р["блок"], р["поле"]) for р in картка["рядки"]]
            self.assertEqual(len(ключі), len(set(ключі)))
            for р in картка["рядки"]:
                with self.subTest(сцена=сцена, поле=р["поле"]):
                    if р["блок"] == "етапи":
                        ф = с.сказала["етапи"][0]
                        значення = getattr(ф, р["поле"])
                    else:
                        ф = getattr(с, р["блок"])[р["поле"]]
                        значення = ф.значення
                    self.assertNotEqual(значення, НЕВІДОМО)
                    self.assertEqual((р["значення"], р["джерело"]), (значення, ф.джерело))
            self.assertEqual(картка["твої_слова"], [ситуації.СЦЕНИ[сцена][0][0]])
        поля = [р["поле"] for р in ч1.картка_сценарію(ситуації.ситуація("с5"), [])["рядки"]]
        self.assertNotIn("смуга_погоди", поля)
        self.assertNotIn("ошатність", поля)

    def test_названа_й_бажана_річ_на_картці(self):
        """17506. «Хочу вдягти оцю свою синю сукню»: модель записала річ і бажання — картка показує їх її уривками
        (рядок поля з уривком кожної речі), а не мовчить; у «Не записано» сказаного вже в полях нема."""
        слова = "Хочу вдягти оцю свою синю сукню на роботу"
        відповідь = ситуації._в({"occasion": ситуації._ф("work", "на роботу")},
                                named_items=[{"record": {"kind": ["dress"], "colours.family": ["blue"]}, "hers": "yes",
                                              "quote": "оцю свою синю сукню"}],
                                wishes=[{"record": {"kind": ["dress"]}, "quote": "вдягти оцю свою синю сукню"}])
        с, збій, _ = прогнати(її(слова), [{"текст": відповідь}])
        self.assertIsNone(збій)
        картка = ч1.картка_сценарію(с, її(слова))
        рядки = {р["поле"]: р for р in картка["рядки"]}
        записано = {п: (рядки[п]["уривок"], рядки[п]["джерело"]) for п in ("названі_речі.0", "бажання.0") if п in рядки}
        self.assertEqual(записано,
                         {"названі_речі.0": ("оцю свою синю сукню", "її_слова"),
                          "бажання.0": ("вдягти оцю свою синю сукню", "її_слова")})
        self.assertEqual(рядки["названі_речі.0"]["значення"],
                         {"запис": {"kind": ["dress"], "colours.family": ["blue"]}, "її_річ": True})
        self.assertEqual(рядки["бажання.0"]["значення"], {"kind": ["dress"]})
        self.assertEqual(картка["не_записано"], [])
        # «Прибрати» на рядку речі: поле знято, бажання лишилось; її старі слова річ назад не пишуть, новіші — пишуть
        прибрано = ч1.правка(с, "названі_речі.0", None, ситуації.ДАТА)
        поля = [р["поле"] for р in ч1.картка_сценарію(прибрано, її(слова))["рядки"]]
        self.assertNotIn("названі_речі.0", поля)
        self.assertIn("бажання.0", поля)
        self.assertIn("названі_речі", прибрано.сказала["прибрала"].значення)
        далі = її(слова) + її("Ще й на вечерю потім")
        знову, збій, _ = прогнати(далі, [{"текст": відповідь}], прибрано)
        self.assertIsNone(збій)
        self.assertEqual(знову.сказала["названі_речі"], НЕВІДОМО)
        свіжа = ситуації._в({}, named_items=[{"record": {"kind": ["dress"], "colours.family": ["blue"]}, "hers": "yes",
                                              "quote": "свою синю сукню"}])
        знову, збій, _ = прогнати(її(слова) + її("Таки свою синю сукню"), [{"текст": свіжа}], прибрано)
        self.assertIsNone(збій)
        self.assertEqual([р.уривок for р in знову.сказала["названі_речі"]], ["свою синю сукню"])
        with self.assertRaises(ч1.ХибнеЗначення):
            ч1.правка(с, "названі_речі.0", {"kind": ["dress"]}, ситуації.ДАТА)
        # кожна річ — свій рядок з її уривком і кодами запису
        с = ситуації.ситуація("ж1_213")
        річ, = [р for р in ч1.картка_сценарію(с, [])["рядки"] if р["поле"].startswith("названі_речі")]
        self.assertEqual(річ["поле"], "названі_речі.0")
        self.assertEqual(річ["уривок"], "з лляною сукнею Амора з vilni.store")
        self.assertEqual(річ["значення"]["назва"], "Амора")

    def test_названа_річ_і_крамниця_доходять(self):
        """Т43. «Сукня Амора з vilni.store, теракотова»: річ, крамниця й колір — у `сказала` і в запиті."""
        с = ситуації.ситуація("ж1_213")
        self.assertEqual(с.сказала["подія"].значення, "walk")
        р, = с.сказала["названі_речі"]
        теракотова = ("orange", "brown")
        self.assertEqual((р.назва, р.крамниця, р.запис), ("Амора", "vilni.store", {
            "kind": ("dress",), "composition": ("linen",), "colours.family": теракотова}))
        названа, = тіло_руки1(с)["case"]["named_items"]
        self.assertEqual((названа["name"], названа["shop"], названа["record"]["colours.family"]),
                         ("Амора", "vilni.store", list(теракотова)))

    def test_її_річ_дане_бажана_прохання(self):
        """17751 (наряд #5651, рішення менеджера 10.12): річ, про яку вона каже як про дане свого дня (у чому буде, що
        має, що вже обрала), розмова записує її власною, а річ, якої вона хоче, шукає чи просить, — проханням. Прогін
        пачки 10.12 на Sonnet, ж1_робота_дощ_замша: «взуття — замшеві чоботи» лягло без `hers`, тож у пулі чоботи
        стали бажанням, а рука 1 узяла інші. Тут — записані репліки сталого набору з названими речами, запит кожної —
        кодом гілки, відповіді Sonnet за підпискою: дане лягає її річчю й доходить до визначення її речей
        (`знання.закріплені_речі`), жодне прохання її річчю не стає. SHA-256 запиту у фікстурі — звідки відповідь, а не
        замок: інші пункти запиту міняють інші кроки, а відповідь — про пункт 12."""
        import conversation_tools

        # Проба, що дала відповіді, — `аудит/проби/sonnet-підписка-її-річ-1012/`.
        обмін = json.loads((Path(__file__).with_name("фікстури") / "розмова_її_річ_дане-1012.json")
                           .read_text(encoding="utf-8"))
        for сцена, с in обмін["сцени"].items():
            with self.subTest(сцена=сцена):
                г = ч1.хід({"сказано": "Гаразд.", "репліки": с["репліки"], "ситуація": с["ситуація"], "дата": обмін["дата"], "модель": None,
                            "фото": с["фото"], "інструменти": conversation_tools.для_ядра(обмін["екран"])})
                тіло = next(г).модель["messages"][0]["content"]
                тіло = json.loads(тіло if isinstance(тіло, str) else тіло[0]["text"])
                self.assertTrue(any("A thing she names: hers is yes when she speaks of it as a given of her day" in п
                                    for п in тіло["task"]["rules"]))
                try:
                    г.send({"текст": с["відповідь"]})
                except StopIteration as кінець:
                    нова, збій, _ = кінець.value
                self.assertIsNone(збій)
                названі = нова.сказала["названі_речі"]
                названі = названі if isinstance(названі, tuple) else ()
                бажання = getattr(нова.сказала["бажання"], "значення", None)
                бажання = бажання if isinstance(бажання, tuple) else ()
                self.assertEqual(len([н for н in названі if н.її_річ is not True]) + len(бажання), с["прохань"])
                # «її» фікстури — кодами виду; записи відповідей — словами таблиці речі
                види = {"boots": ("tall boots",), "sneakers": ("sneakers", "plimsolls"), "blouse": ("blouse",)}
                її_види = [види[в] for в in с["її"]]
                self.assertEqual([н.запис.get("kind", ()) for н in названі if н.її_річ is True], її_види)
                self.assertEqual([р.підпис_її["record"]["kind"] for р in знання.закріплені_речі(нова)], її_види)

    def test_бажання_лише_з_її_слів(self):
        """17771 (доробка області розмови, ЗНАХІДКА складання 10.12): бажання — річ чи її ознака, яку вона просить; слова
        про образ загалом, яких жодне поле запису речі не називає («теплий закритий»), записом не стають — їх несе
        опис дня. Прогін пачки 10.12 (2) на Sonnet, ж7: «Потрібен теплий закритий образ» лягло бажанням `fit: regular`,
        і пул позначив бажаним майже все. Тут — її репліки прогону, відповіді Sonnet за підпискою на запит прогону з
        правилом гілки: у ж7 посадки нема (тричі), а бажання, яке вона каже словами, лишається — срібні прикраси,
        костюм-двійка, «вільний светр, не обтислий» (посадка, яку вона назвала)."""
        # Проба, що дала відповіді, — `аудит/проби/sonnet-підписка-бажання-1012/`.
        обмін = json.loads((Path(__file__).with_name("фікстури") / "розмова_бажання_зі_слів-1012.json")
                           .read_text(encoding="utf-8"))
        записи = {}
        for сцена, с in обмін["сцени"].items():
            with self.subTest(сцена=сцена):
                г = ч1.хід({"сказано": "Гаразд.", "репліки": с["репліки"], "ситуація": None, "дата": обмін["дата"], "модель": None})
                тіло = next(г).модель["messages"][0]["content"]
                тіло = json.loads(тіло if isinstance(тіло, str) else тіло[0]["text"])
                self.assertTrue(any("Her words that no key of item_record names" in п for п in тіло["task"]["rules"]))
                try:
                    г.send({"текст": с["відповідь"]})
                except StopIteration as кінець:
                    нова, збій, _ = кінець.value
                self.assertIsNone(збій)
                бажання = getattr(нова.сказала["бажання"], "значення", None)
                названі = нова.сказала["названі_речі"]
                записи[сцена] = ([dict(з) for з in бажання] if isinstance(бажання, tuple) else []) + \
                    ([dict(н.запис) for н in названі] if isinstance(названі, tuple) else [])
        for сцена in ("ж7_1", "ж7_2", "ж7_3"):
            self.assertEqual(sorted(з.get("kind", ()) for з in записи[сцена]), [("coat",), ("tall boots",)], сцена)
            self.assertFalse([к for з in записи[сцена] for к in з if к.startswith("fit")], сцена)
        self.assertIn(("silver",), [з.get("metal") for з in записи["ж2_срібло"]])
        self.assertIn(("trouser suit", "skirt suit"), [з.get("kind") for з in записи["ж1_костюм"]])
        self.assertEqual(записи["вільний_светр"], [{"kind": ("sweater",), "fit.top": ("loose",)}])

    def test_а_якщо_день_інший_при_образах(self):
        """Наряд #5651, коментар менеджера 10.12 (рішення 03.12, наряд Розмова-діє-на-образ): при образах на екрані її
        «а якщо день інший» (інша погода, інші плани) — питання про той день, а не прохання зібрати: день записано,
        потреба case, дії нема; відповідь каже, чого такий день просить, що образи на екрані — під попередній день, і що
        «Зібрати ще раз» збере під новий, а ці лишаться в «Усіх образах». Її пряме «так, збери під дощ» — build. Прогін
        пачки 10.12 (2) на Sonnet, ж3, хід 3 «а якщо буде не мороз, а дощ і плюс два?»: правила про це запит розмови ядра
        не мав (перенесено лише половину старого правила — про `change_look`), і відповідь питала мету. Тут — її репліки
        прогону, відповіді Sonnet за підпискою на записаний запит ходу 3 з правилом гілки. Ходи 2–3 прогону —
        `change_look`, дня не міняють (`situation_so_far` записів 00020, 00023, 00026 той самий), тож день до ходу 3 —
        хід ядра на записаній відповіді ходу 1."""
        # Проба, що дала відповіді, — `аудит/проби/sonnet-підписка-а-якщо-1012/`.
        import conversation_tools

        обмін = json.loads((Path(__file__).with_name("фікстури") / "розмова_а_якщо_день-1012.json")
                           .read_text(encoding="utf-8"))

        def хід(репліки, сит, відповідь):
            # правила про образи на екрані модель дістає, коли вони там є, — перша репліка дня їх не несе
            екран = [{"ід": "0·ч1", "річ": "ч1", "образ": 1, "слот": "взуття", "назва": "Чорні чоботи"}] if сит else []
            г = ч1.хід({"сказано": "Гаразд.", "репліки": репліки, "ситуація": сит, "дата": обмін["дата"], "модель": None,
                        "інструменти": conversation_tools.для_ядра({"на_екрані": екран})})
            тіло = next(г).модель["messages"][0]["content"]
            тіло = json.loads(тіло if isinstance(тіло, str) else тіло[0]["text"])
            self.assertEqual(any("When she asks what if her day were different" in п
                                 for п in тіло["task"]["rules"]), bool(екран))
            try:
                г.send({"текст": відповідь})
            except StopIteration as кінець:
                нова, збій, частини = кінець.value
            self.assertIsNone(збій)
            return нова, частини, json.loads(відповідь)

        сцени = обмін["сцени"]
        день, _, _ = хід(сцени["дощ_плюс_два"]["репліки"][:1], None, обмін["відповідь_ходу_1"])
        self.assertEqual((день.сказала["смуга_погоди"].значення, день.сказала["опади"].значення), ("frost", "snow"))
        дощ, частини, сире = хід(сцени["дощ_плюс_два"]["репліки"], день.в_json(), сцени["дощ_плюс_два"]["відповідь"])
        self.assertEqual((частини["need"], сире["app_action"]["intent"]), ("case", "not_requested"))
        self.assertEqual((дощ.сказала["смуга_погоди"].значення, дощ.сказала["опади"].значення), ("cold", "rain"))
        плани, частини, сире = хід(сцени["інші_плани"]["репліки"], день.в_json(), сцени["інші_плани"]["відповідь"])
        self.assertEqual((частини["need"], сире["app_action"]["intent"]), ("case", "not_requested"))
        self.assertEqual(плани.сказала["смуга_погоди"].значення, "frost")
        self.assertEqual(сцени["так_збери"]["репліки"][-2]["текст"], json.loads(сцени["дощ_плюс_два"]["відповідь"])["reply"])
        _, частини, сире = хід(сцени["так_збери"]["репліки"], дощ.в_json(), сцени["так_збери"]["відповідь"])
        self.assertEqual((частини["need"], сире["app_action"]["intent"]), ("build", "not_requested"))

    def test_день_з_плитки_події_дістає_щабель(self):
        """Наряд #5651, рішення менеджера 10.12 (2): день, у якому подія є, а щабля нема (зібраний плитками), дістає
        щабель ошатності з `derived` тим самим запитом розмови без її репліки (`лише_щабель`) і тим самим правилом
        драбини; її слів про подію нема, тож відповідь називає картку (`from_card`). Сцени — кожна плитка події без
        дрес-коду (театр — день `test_РП_23`: вечір підносить neat до 7) і розмова «на роботу», після якої її рука
        ставить театр: виведений щабель роботи правка знімає, виклик виводить щабель театру. Запит кожної сцени — кодом
        гілки, відповіді — Sonnet за підпискою; SHA-256 запиту у фікстурі — звідки відповідь, а не замок. Рівень,
        названий нею, і письмовий код зміну події переживають; день, що щабля не чекає, запиту не має."""
        import внутрішня_мова as ВМ
        from ядро.драбина import один_щабель

        # Проба, що дала відповіді, — `аудит/проби/sonnet-підписка-щабель-плитки-1012/`.
        обмін = json.loads((Path(__file__).with_name("фікстури") / "розмова_щабель_плитки-1012.json")
                           .read_text(encoding="utf-8"))
        self.assertEqual(set(обмін["сцени"]) - {"робота_потім_театр_рукою"}, set(ВМ.ТАБЛИЦЯ["occasion"]))
        розмова = json.loads((Path(__file__).with_name("фікстури") / "розмова_її_річ_дане-1012.json")
                             .read_text(encoding="utf-8"))["сцени"]["ж1_робота_дощ_замша"]
        for сцена, с in обмін["сцени"].items():
            with self.subTest(сцена=сцена):
                попередня = None
                if с["репліки"]:  # розмова «на роботу» з її записаною відповіддю, потім рука на події
                    г = ч1.хід({"сказано": "Гаразд.", "репліки": розмова["репліки"], "ситуація": None, "дата": с["дата"], "модель": None})
                    next(г)
                    try:
                        г.send({"текст": розмова["відповідь"]})
                    except StopIteration as кінець:
                        попередня, збій, _ = кінець.value
                    self.assertEqual((попередня.сказала["ошатність"].джерело, збій), ("вивела", None))
                    попередня = попередня.в_json()
                день = ч1.з_json(обвязка.ситуація_з_форми(с["форма"], с["дата"], попередня)["ситуація"])
                self.assertEqual((день.сказала["подія"].джерело, день.сказала["ошатність"].значення),
                                 ("форма", НЕВІДОМО))
                г = ч1.хід({"сказано": "Гаразд.", "репліки": с["репліки"], "ситуація": день.в_json(), "дата": с["дата"], "модель": None,
                            "лише_щабель": True})
                тіло = next(г).модель["messages"][0]["content"]
                тіло = json.loads(тіло if isinstance(тіло, str) else тіло[0]["text"])
                self.assertTrue(any("from the card alone, with from_card: true instead of words" in п
                                    for п in тіло["task"]["rules"]))
                self.assertEqual(тіло["situation_so_far"]["facts"]["occasion"]["source"], "hand")
                # Щабель з картки виведений за побудовою: відповідь без `derived` приймається з першого разу (як у
                # записаному обміні `аудит/проби/розмова-перелік-1/обміни/с3_003.json`), з `derived: false` — ні.
                без = json.loads(с["відповідь"])
                без["facts"]["formality"].pop("derived", None)
                суперечить = json.loads(с["відповідь"])
                суперечить["facts"]["formality"]["derived"] = False
                for текст, прийнято in ((json.dumps(суперечить), False), (json.dumps(без), True), (с["відповідь"], True)):
                    г = ч1.хід({"сказано": "Гаразд.", "репліки": с["репліки"], "ситуація": день.в_json(), "дата": с["дата"], "модель": None,
                                "лише_щабель": True})
                    next(г)
                    try:
                        г.send({"текст": текст})
                        нова = None  # відкинуто: генератор просить повтору, а не кінчається
                    except StopIteration as кінець:
                        нова, збій, частини = кінець.value
                        self.assertIsNone(збій)
                    self.assertEqual(нова is not None, прийнято)
                щабель = нова.сказала["ошатність"]
                self.assertEqual((щабель.джерело, щабель.з_чого, щабель.уривок), ("вивела", ("подія",), None))
                self.assertEqual(частини, {"formality": json.loads(с["відповідь"])["facts"]["formality"]["value"]})
                self.assertEqual(один_щабель(*щабель.значення), частини["formality"])
                self.assertEqual((нова.версія, нова.сказала["подія"]), (день.версія + 1, день.сказала["подія"]))
                self.assertEqual({п: з for п, з in нова.сказала.items() if п != "ошатність"},
                                 {п: з for п, з in день.сказала.items() if п != "ошатність"})
                if сцена == "theatre":
                    # У записаній розмові немає гілки. Назва події не засвідчує норму.
                    self.assertEqual(нова.виведено["смуга_ошатності"].значення, (5, 6))
                    for гілка, смуга in (("business", (5, 6)), ("social", (7, 7))):
                        відповідь = json.loads(с["відповідь"])
                        відповідь["facts"]["formality"]["branch"] = гілка
                        хід = ч1.хід({"сказано": "Гаразд.", "репліки": с["репліки"], "ситуація": день.в_json(), "дата": с["дата"],
                                     "модель": None, "лише_щабель": True})
                        next(хід)
                        with self.assertRaises(StopIteration) as результат:
                            хід.send({"текст": json.dumps(відповідь)})
                        стан, збій, _ = результат.exception.value
                        self.assertIsNone(збій)
                        self.assertEqual(стан.сказала["ошатність"].гілка_ошатності, гілка)
                        self.assertEqual(стан.виведено["смуга_ошатності"].значення, смуга)
                # день уже має щабель: другого виклику нема
                self.assertEqual(next(ч1.хід({"сказано": "Гаразд.", "репліки": [], "ситуація": нова.в_json(), "дата": с["дата"],
                                              "модель": None, "лише_щабель": True}), "без запиту"), "без запиту")
        # той самий виклик протоколом: запит, відповідь, нова версія; рівень, названий нею, і письмовий код
        # зміну події переживають, і такий день виклику не має
        театр = обмін["сцени"]["theatre"]
        день = обвязка.ситуація_з_форми(театр["форма"], театр["дата"], None)["ситуація"]
        вхід = {"розмова": "щабель", "репліки": [], "ситуація": день, "дата": театр["дата"], "лише_щабель": True}
        в = json.loads(протокол.виклик(json.dumps({"дія": "розмова", "вхід": вхід}, ensure_ascii=False)))
        з, = в["запити"]
        в = json.loads(протокол.виклик(json.dumps({"дія": "відповідь", "сесія": в["сесія"], "ключ": з["ключ"],
                                                   "відповідь": {"текст": театр["відповідь"]}}, ensure_ascii=False)))
        self.assertEqual((в["кінець"], в["збій"], в["відповідь"], в["ситуація"]["версія"]),
                         (True, None, {"formality": "neat"}, день["версія"] + 1))
        рядок, = [р for р in в["картка_сценарію"]["рядки"] if р["поле"] == "ошатність"]  # картка: виведено з події
        self.assertEqual((рядок["джерело"], рядок["уривок"], рядок["з_чого"]), ("вивела", None, ["подія"]))
        виведений = ч1.з_json(в["ситуація"])
        self.assertTrue(ч1.чекає_щабля(ч1.правка(виведений, "нагода", "весілля_гість", театр["дата"]).сказала))
        self.assertFalse(ч1.чекає_щабля(ч1.правка(виведений, "нагода", "театр", театр["дата"]).сказала))
        уривок = розмова["репліки"][0]["текст"].split(",")[0]
        for поле, факт in (("ошатність", {"значення": [5, 6], "джерело": "її_слова", "уривок": [уривок]}),
                           ("письмовий_код", {"значення": "cocktail", "джерело": "її_слова", "уривок": [уривок]})):
            with self.subTest(поле=поле):
                її_день = ч1.з_json(dict(в["ситуація"], сказала={**в["ситуація"]["сказала"], "ошатність": {
                    "значення": "невідомо"}, поле: факт}))
                після = ч1.правка(її_день, "нагода", "весілля_гість", театр["дата"])
                self.assertEqual(після.сказала[поле], її_день.сказала[поле])
                в2 = json.loads(протокол.виклик(json.dumps({"дія": "розмова", "вхід": dict(
                    вхід, ситуація=після.в_json())}, ensure_ascii=False)))
                self.assertEqual((в2["кінець"], в2["запити"], в2["відповідь"], в2["ситуація"]["версія"]),
                                 (True, [], None, після.версія))

    def test_дорога_й_підошва_до_правила_взуття(self):
        """Т46. У сухий день лишаються її 20 хвилин пішки для K-SHO-16. Зимовий протектор K-WEA-06 тут не потрібен."""
        с8 = ситуації.ситуація("с8")
        відомі = [річ.читати(_пара("а", запис=_протектор("deep tread", підбор_см=3)))]
        стан = знання.стан_правил(с8, відомі, {})
        self.assertEqual(стан["K-SHO-16"], {"стан": "суджено"})
        self.assertEqual(стан["K-WEA-06"], {"стан": "суджено"})
        без_каблука = річ.читати(_пара("б", запис=_протектор("deep tread")))
        # стара колонка «підошва» каталогу протектора не каже: K-WEA-06 читає лише запис
        без_підошви = річ.читати(_пара("в", висота_з_крамниці=3, підошва="протектор"))
        стан = знання.стан_правил(с8, [без_каблука, без_підошви], {})
        self.assertEqual(стан["K-SHO-16"], {"стан": "немає_входу", "поле": "каблук"})
        self.assertEqual(стан["K-WEA-06"], {"стан": "немає_входу", "поле": "tread"})
        сухо = ситуації.ситуація("с8_сухо")
        self.assertEqual(сухо.сказала["смуга_погоди"].значення, "cool")
        помірно = ч1.правка(сухо, "смуга_погоди", "mild", ситуації.ДАТА)
        стан = знання.стан_правил(помірно, [без_каблука, без_підошви], {})
        self.assertEqual(помірно.сказала["пішки_хв"].значення, 20)
        self.assertEqual(стан["K-SHO-16"], {"стан": "немає_входу", "поле": "каблук"})
        self.assertEqual(стан["K-WEA-06"], {"стан": "нема_чого"})

    def test_уривок_з_номерів_значення_не_судить(self):
        """Т50. Уривок складає код із номерів її слів; номер поза її словами — хибний лише свій запис; значення з
        уривка код не судить (корінь `Е2-межі`, п.7)."""
        from ядро import договір_розмови

        слова = "я гостя на весіллі сестри, церемонія надворі о 16:00"
        чужий = ситуації._в(stages=[{"place": "park", "quote": "у парку"}])
        с, збій, _ = прогнати(її(слова), [{"текст": чужий}] * 2)
        self.assertEqual((збій.вид, збій.поле, с.версія), ("схема", "stages[0].words", 1))
        self.assertEqual(с.сказала["етапи"], НЕВІДОМО)
        її_уривок = ситуації._в(stages=[{"place": "park", "quote": "церемонія надворі"}])
        с, збій, _ = прогнати(її(слова), [{"текст": її_уривок}])
        self.assertIsNone(збій)
        self.assertEqual((с.сказала["етапи"][0].місце, с.сказала["етапи"][0].уривок), ("park", "церемонія надворі"))
        # уривок — цілі її слова за побудовою: розділові знаки по краях не йдуть, розрив — « … »
        с_слова = договір_розмови.слова_її(її(слова))
        self.assertEqual(договір_розмови.уривок([5], с_слова, "f"), ("сестри", True))
        self.assertEqual(договір_розмови.уривок([2, 6, 7], с_слова, "f")[0], "гостя на весіллі сестри, церемонія надворі")
        два = договір_розмови.слова_її([{"хто": "вона", "текст": "піду з дітьми в парку, потім"}, {"хто": "вона", "текст": "і ще кава"}])
        self.assertEqual(договір_розмови.уривок([2, 5, 6, 8, 9], два, "f")[0], "з дітьми в парку, потім … ще кава")
        with self.assertRaisesRegex(Exception, "not one of her words"):
            договір_розмови.уривок([11], с_слова, "f")

    def test_довга_розмова_вікном_і_зведенням(self):
        """Мірило (ґ): розмова понад вікно — старші репліки зводить модель, запит розмови в межах вікна, кожне
        сказане раніше лишається в `Ситуації`, доки вона його не змінила; код не обрізає мовчки."""
        попередня = ситуації.ситуація("с8")
        репліки = []
        for і in range(40):
            репліки += її(f"розповідаю далі про свій день номер {і}, " + "і ще трохи слів про погоду та дорогу " * 10)
            репліки.append({"хто": "стилістка", "текст": "Записала."})
        репліки += її("а ще йду по асфальту")
        # вікно 18 тис.: її прохання й відмови — словами таблиці речі; самі слова й питання важать ≈4 тис. (#6704, 3в)
        # вікно 13,8 тис.: 200 — код `any` у схемі запису речі (#6785) і 200 — речення правил про суму на образ і про
        # змінений день при образах на екрані (#5651)
        # вікно 13,4 тис.: 100 — речення правила про «нотку» стилю (#6730)
        # вікно 13,3 тис.: 300 — умови тем запрошення (#6765) разом із правилом речі (#6776)
        # вікно 13 тис. (12 тис., поки правило знака й підтону не доросло до слова форми, #6606; 12,5 — до правил
        # #6685, #6725 і #6776): один запит розмови несе й договір тексту їй, потреби й інструментів (наряд
        # Розмова-одне-розуміння) — у 8 тис. після зведення лишалось менше за одну репліку
        модель = {"вікно": 18_000, "вихід": 1_000}
        відповідь = ситуації._в({"surface": {"value": "asphalt", "quote": "по асфальту"}})
        с, збій, запити = прогнати(репліки, [{"текст": "Вона йде на роботу пішки, говорила про погоду й дорогу."},
                                             {"текст": відповідь}], попередня, модель=модель)
        self.assertIsNone(збій)
        self.assertEqual([з.вид for з in запити], ["зведення", "розмова"])
        розмова = запити[1]
        self.assertLessEqual(розмова.розмір["json_tokens_estimate"] + 1_000, розмова.розмір["limit_tokens"])
        тіло = розмова.модель["messages"][0]["content"]
        self.assertIn("Вона йде на роботу пішки", тіло)
        self.assertNotIn("день номер 0,", тіло)
        self.assertEqual((с.сказала["подія"].значення, с.сказала["пішки_хв"].значення, с.сказала["поверхня"].значення),
                         ("work", 20, "asphalt"))
        self.assertEqual(с.версія, попередня.версія + 1)

    def test_витіснене_слово_не_губиться_й_не_двоїться(self):
        """Мірило (г), (ґ) на ходах стенда с23: «Довго стоятиму в черзі» лягло в рух, новіший хід поставив «sit» —
        витіснене слово стає «Не записано», а не зникає; слово, що лягло в поле, рядком «Не записано» не повторюється,
        хоч модель і поклала його реченням опису дня `about: other` (с23, хід 9); шматок іншого уривка окремим рядком
        не стоїть."""
        перша = "Зустріч з подругами у старовинній бібліотеці після презентації"
        с, збій, _ = прогнати(її(перша), [{"текст": ситуації._в(
            stages=[{"place": "presentation", "quote": "після презентації"}],
            story=[{"text": "She meets friends in an old library.", "about": "other", "quote": перша},
                   {"text": "The library is old.", "about": "other", "quote": "у старовинній бібліотеці"}])}])
        self.assertIsNone(збій)
        self.assertEqual(ч1.картка_сценарію(с, її(перша))["не_записано"], [перша])
        репліки = її(перша) + її("Довго стоятиму в черзі")
        с, збій, _ = прогнати(репліки, [{"текст": ситуації._в(
            {"movement": {"value": "stand", "quote": "Довго стоятиму в черзі"}})}], с)
        self.assertEqual(с.сказала["рух"].значення, "stand")
        репліки += її("Сидітиму біля відчиненого вікна")
        с, збій, _ = прогнати(репліки, [{"текст": ситуації._в(
            {"movement": {"value": "sit", "quote": "Сидітиму біля відчиненого вікна"}},
            story=[{"text": "She will sit by an open window.", "about": "other",
                    "quote": "Сидітиму біля відчиненого вікна"}])}], с)
        self.assertIsNone(збій)
        self.assertEqual((с.сказала["рух"].значення, с.сказала["рух"].уривок), ("sit", "Сидітиму біля відчиненого вікна"))
        не_записано = ч1.картка_сценарію(с, репліки)["не_записано"]
        self.assertCountEqual(не_записано, [перша, "Довго стоятиму в черзі"])

    def test_палітра_дня_запитом_ч4(self):
        """П.2, п.5: запит палітри дня будує Ч4 (вид `палітра`, міра вікна з джерелом): колорит, перелік і схема
        відповіді — від виробника палітри, а день і випадок — з `Ситуації`, як у рук (с5 на стенді: `weather_band`
        «warm» з місяця від старого паспорта); нечитана відповідь — один повтор, далі ранг коду; збій моделі — ранг
        коду."""
        import вибір_дня as ВД
        from ядро import запит

        with open(Path(__file__).parents[2] / "стенд_вх.json", encoding="utf-8") as ф:
            вх = json.load(ф)
        модель = {"вікно": 1_000_000, "джерело_вікна": "model_docs", "вихід": 4_000}
        from ядро import палітра_дня

        # вхід вибору складає ядро з профілю (той самий, що в «Зібрати»), а не показ (прогін 14.12-1)
        профіль = {"колір": {"шкіра": [вх["шкіра"]], "волосся": вх["волосся"], "очі": вх["очі"]},
                   "мірки": {"зріст": вх["зріст"], "обхвати": вх["обхвати"]}}
        виклик = lambda д: json.loads(протокол.виклик(json.dumps(д, ensure_ascii=False)))
        в = виклик({"дія": "палітра", "вхід": {"профіль": профіль, "дата": ситуації.ДАТА, "модель": модель}})
        з = в["запити"][0]
        self.assertEqual((з["вид"], з["розмір"]["limit_source"], з["розмір"]["limit_tokens"]),
                         ("палітра", "model_docs", 1_000_000))
        порожня = ч1.порожня(ситуації.ДАТА)
        старий = json.loads(ВД.вибір_палітри(dict(палітра_дня.вхід_вибору({"профіль": профіль}, порожня),
                                                  контекст_ядра=запит.контекст_палітри(порожня)))["промпт"])
        новий = json.loads(з["модель"]["messages"][0]["content"])
        self.assertEqual({к: в for к, в in новий.items() if к not in ("case", "day")},
                         {к: в for к, в in старий.items() if к not in ("case", "day")})
        self.assertEqual(новий["case"], запит._випадок(порожня))
        # день — лише з `Ситуації`, як у рук і в «Зібрати»: вимог нагоди старого сценарію показу тут нема
        self.assertEqual(новий["day"], запит._день(порожня))
        # погоди вона не назвала — смуги пори року з дати, якими день бере пул (рішення менеджера 14.12, #5652)
        self.assertEqual(новий["day"]["weather_band"]["source"], "date")
        в = виклик({"дія": "відповідь", "сесія": з["сесія"], "ключ": з["ключ"], "відповідь": {"текст": "не json"}})
        if not в["кінець"]:
            повтор = в["запити"][0]
            self.assertNotEqual(повтор["модель"]["messages"][0]["content"], з["модель"]["messages"][0]["content"])
            в = виклик({"дія": "відповідь", "сесія": повтор["сесія"], "ключ": повтор["ключ"],
                        "відповідь": {"текст": "знову не json"}})
        self.assertTrue(в["кінець"])
        self.assertEqual(в["палітра"]["вибір"]["обрала"]["scheme"], "code_rank")
        в = виклик({"дія": "палітра", "вхід": {"профіль": профіль, "дата": ситуації.ДАТА, "модель": модель}})
        з = в["запити"][0]
        в = виклик({"дія": "відповідь", "сесія": з["сесія"], "ключ": з["ключ"], "відповідь": {"збій": {"вид": "мережа"}}})
        self.assertEqual((в["кінець"], в["збій"], в["палітра"]["вибір"]["обрала"]["scheme"]), (True, None, "code_rank"))

    def test_вхід_вибору_палітри_складає_ядро(self):
        """Прогін 14.12-1: показ складав свій вхід вибору, окремий від «Зібрати». Вхід вибору складає одне місце
        (`палітра_дня.вхід_вибору`) для екрана й «Зібрати»: з профілю й `Ситуації`; одягу дня в ньому нема — основу
        стилістка обирає за людиною й днем."""
        from unittest.mock import patch

        from ядро import палітра_дня

        профіль = {"колір": {"шкіра": ["#deb295"], "волосся": ["#f1dbaa"], "очі": "#759087"},
                   "мірки": {"зріст": 168, "обхвати": {}}}
        модель = {"вікно": 1_000_000, "джерело_вікна": "model_docs", "вихід": 4_000}
        with patch.object(палітра_дня, "вхід_вибору", wraps=палітра_дня.вхід_вибору) as складач:
            в = протокол.палітра({"профіль": профіль, "дата": ситуації.ДАТА, "модель": модель})
        self.addCleanup(протокол._СЕСІЇ.pop, в["сесія"], None)
        (вхід, _с), _ = складач.call_args
        self.assertEqual(вхід["профіль"], профіль)
        self.assertNotIn("одяг_дня", палітра_дня.вхід_вибору(вхід, _с))
        self.assertEqual(в["запити"][0]["вид"], "палітра")
        # старий вхід показу (`вибір`) — чужий ключ
        self.assertEqual(протокол.палітра({"вибір": {}, "дата": ситуації.ДАТА})["збій"]["поле"], "вибір")

    def test_схема_з_тапу_у_сказала(self):
        """П.5: схема, яку вона обрала тапом у показі (ключ гілки, «тональна»), — у `сказала.схема` з джерелом
        `форма`, нова версія; ключ не зі словника — `Збій правка`, нової Ситуації нема (показ тримає свою)."""
        попередня = ситуації.ситуація("с8")
        в = json.loads(протокол.виклик(json.dumps({"дія": "правка", "вхід": {
            "ситуація": попередня.в_json(), "поле": "схема", "значення": "тональна", "дата": ситуації.ДАТА}},
            ensure_ascii=False)))
        self.assertIsNone(в["збій"])
        с = ч1.з_json(в["ситуація"])
        self.assertEqual((с.сказала["схема"].значення, с.сказала["схема"].джерело, с.версія),
                         ("tonal", "форма", попередня.версія + 1))
        в = json.loads(протокол.виклик(json.dumps({"дія": "правка", "вхід": {
            "ситуація": попередня.в_json(), "поле": "схема", "значення": "веселкова", "дата": ситуації.ДАТА}},
            ensure_ascii=False)))
        self.assertEqual((в.get("ситуація"), в["збій"]["вид"]), (None, "правка"))

    def test_плитка_показу_кодом_ситуації(self):
        """П.4, с8: плитка показу несе ключ старого словника («офіс», «побачення»), Ситуація — код схеми; тап «Офіс»
        лягає в місце першого етапу кодом `office` з джерелом `форма` (на стенді Н4 ядро відкидало «офіс» як «не з
        переліку», і до стилістки тап не доходив)."""
        попередня = ситуації.ситуація("с8")
        for поле, плитка, читати, код in (("місце", "офіс", lambda с: с.сказала["етапи"][0].місце, "office"),
                                          ("нагода", "побачення", lambda с: с.сказала["подія"].значення, "date")):
            with self.subTest(поле=поле):
                в = json.loads(протокол.виклик(json.dumps({"дія": "правка", "вхід": {
                    "ситуація": попередня.в_json(), "поле": поле, "значення": плитка, "дата": ситуації.ДАТА}},
                    ensure_ascii=False)))
                self.assertIsNone(в["збій"])
                с = ч1.з_json(в["ситуація"])
                self.assertEqual((читати(с), с.версія), (код, попередня.версія + 1))
        # Н5, #4814. Плитка «Де» пише етап події, зберігаючи дорогу з її слів.
        пішки = ч1.з_json(dict(попередня.в_json(), сказала=dict(попередня.в_json()["сказала"], етапи=[
            {"уривок": "пішки 20 хвилин", "місце": "walk", "надворі": True,
             "частина_дня": "невідомо", "джерело": "її_слова"}])))
        for вхід in (пішки, ч1.правка(пішки, "місце", "офіс", ситуації.ДАТА)):
            в = json.loads(протокол.виклик(json.dumps({"дія": "правка", "вхід": {
                "ситуація": вхід.в_json(), "поле": "місце", "значення": "офіс", "дата": ситуації.ДАТА}},
                ensure_ascii=False)))
            с = ч1.з_json(в["ситуація"])
            дорога, подія = с.сказала["етапи"]
            self.assertEqual(дорога, пішки.сказала["етапи"][0])
            self.assertEqual((подія.місце, подія.надворі, подія.джерело), ("office", НЕВІДОМО, "форма"))
            self.assertEqual([р["значення"] for р in в["картка_сценарію"]["рядки"] if р["поле"] == "місце"], ["office"])

    def test_вікно_хмарної_моделі_з_джерелом(self):
        """П.12: вікно хмарної моделі приходить з показу разом із джерелом (`вікноМоделіП`), і розмір запиту каже, звідки
        межа; невідоме джерело — загальне `model_context`, вікна нема — `no_engine_window`."""
        from ядро import запит

        попередня = ситуації.ситуація("с8")
        репліки = її("а ще йду по асфальту")
        for модель, джерело in (({"вікно": 1_000_000, "джерело_вікна": "model_docs"}, "model_docs"),
                                ({"вікно": 32_768, "джерело_вікна": "engine_loaded_context"}, "engine_loaded_context"),
                                ({"вікно": 1_000_000, "джерело_вікна": "вигадане"}, "model_context"),
                                ({}, "no_engine_window")):
            with self.subTest(джерело=джерело):
                з = запит.запит_розмови(попередня, репліки, модель=модель)
                self.assertEqual((з.розмір["limit_source"], з.розмір["limit_tokens"]), (джерело, модель.get("вікно")))

    def test_її_речі_з_фото_в_руках_3_4(self):
        """17109: її річ з фото стоїть у промпті рук 3–4 байт у байт, як у чинному `промпт_руки` (без кадрів), а
        перелік позначає її своїм id («own») — картка знає, що річ її."""
        from unittest.mock import patch

        import руки_без_коду as Р
        from ядро import запит, розбір
        from ядро.тести.записи_проб import збережений
        from ядро.тести.тест_н2 import _ситуація
        from ядро.тести.тест_н3 import РукиБезКоду

        речі = [{"ід": "ф1", "назва": "спідниця", "слот": "низ", "закріплена": True, "фото": "ф1", "колір": "синій",
                 "запис": збережений("place bottom | kind skirt | material вовна")}]
        її = знання.її_речі(ч1.речі_з_фото(ч1.порожня(ситуації.ДАТА), речі, ситуації.ДАТА))
        self.assertEqual(її, ({"id": "її-ф1", "name": "спідниця", "color": "blue",
                              "record": "place bottom | kind skirt | material вовна", "photo": False},))
        for рука in (3, 4):
            with self.subTest(рука=рука):
                з = запит.запит_без_коду("образ", рука, 7, _ситуація(), РукиБезКоду.ПРОФІЛЬ,
                                         модель={"вікно": 200_000}, її_речі=її)
                текст = з.модель["messages"][0]["content"]
                дані = json.loads(текст)
                with patch.object(Р, "головний_колір", lambda _в, колір=дані.get("main_color"): колір):
                    чинний = Р.промпт_руки(str(рука), дані["case"], "", None, речі, дані.get("person"),
                                           без_кадрів=True)
                self.assertEqual(текст, чинний)
                self.assertEqual(дані["her_items"], [dict(її[0])])
        перелік = запит.запит_без_коду("перелік", 3, 7, _ситуація(), {}, опис="Синя вовняна спідниця, біла блуза.",
                                       модель={"вікно": 200_000}, її_речі=її)
        тіло = json.loads(перелік.модель["messages"][0]["content"])
        self.assertEqual(тіло["her_items"], [{"id": "її-ф1", "name": "спідниця"}])
        self.assertIn("own", json.dumps(тіло["task"]))
        образ = розбір.перелік({"текст": json.dumps({"is_outfit": "yes", "items": [
            {"name": "спідниця", "slot": "bottom", "own": "її-ф1"}, {"name": "блуза", "slot": "top", "own": None}]})},
            3, 1, її_ід=frozenset({"її-ф1"}))  # `own` — ід із her_items запиту (рішення менеджера 18.12, 7833326305)
        self.assertEqual([р.get("її") for р in образ.речі], ["її-ф1", None])
        # протокол несе її речі до рук 3–4 з Ситуації: запити рук 3 і 4 мають her_items
        # її речі з фото — у Ситуації (наряд Розмова-одне-розуміння): збирання бере їх лише звідти
        вхід = обвязка.вхід_с5(розмова="н4-її-речі")
        вхід["ситуація"] = ч1.речі_з_фото(ч1.з_json(вхід["ситуація"]), речі, ситуації.ДАТА).в_json()
        в = обвязка.почати(протокол, вхід)
        руки34 = [json.loads(з["модель"]["messages"][0]["content"]) for з in в["запити"] if з["рука"] in (3, 4)]
        self.assertEqual(len(руки34), 2)
        self.assertTrue(all(т["her_items"][0]["id"] == "її-ф1" for т in руки34))

    def test_вид_її_речі_з_фото_в_чаті_її_словом(self):
        """17749 (наряд #5651): прогін пачки 10.12 на Sonnet, ж1_робота_блуза_фото — «хочу на роботу образ із моєю
        блузою з фото…». Розмова записала її річ `{kind: blouse}`, hers yes, а шар фото описав річ на фото як shirt.
        Картка казала «блуза» (`знання.закріплені_речі`, #5691), а чат після першої репліки — «Твоя сорочка…»: вид
        її речі з фото брав шар фото. Вид і назву дає Ситуація тим самим визначенням для картки й чату; входи —
        записані відповіді розмови й шару фото."""
        import річ_з_фото

        обмін = json.loads((Path(__file__).with_name("фікстури") / "розмова_ж1_блуза_фото-1012.json")
                           .read_text(encoding="utf-8"))
        г = ч1.хід({"сказано": "Гаразд.", "репліки": [{"хто": "вона", "текст": обмін["її_слова"]}], "ситуація": None, "дата": "2026-12-10",
                    "модель": None, "фото": обмін["фото"]})
        next(г)
        try:
            г.send({"текст": обмін["розмова"]["відповідь"]})
        except StopIteration as кінець:
            с, збій, _ = кінець.value
        self.assertIsNone(збій)
        речі = річ_з_фото.речі_з_відповіді_фото(обмін["шар_фото"]["відповідь"],
                                                [{"ід": ф} for ф in обмін["фото"]])["речі_з_фото"]
        self.assertEqual([(р["ід"], р["вид"]) for р in речі], [("ф1", "shirt")])
        с = ч1.речі_з_фото(с, речі, "2026-12-10")

        картка = next(р for р in знання.закріплені_речі(с) if р.ід == "її-ф1")
        self.assertEqual((картка.підпис_її["record"]["kind"], картка.назва), (("blouse",), "блуза"))


if __name__ == "__main__":
    unittest.main()


class КрайБезПодолу(unittest.TestCase):
    """Ведуча каталогу (#6058, 25 180 речей, `суд.судити_річ`): пункт `excess.hem_off_widest_point` (K-FIT-03) давав
    «немає входу» взуттю й сумкам — місцям без подолу. Складу без місця краю пункт не судить: «нема чого»."""

    def test_взуття_й_сумка_без_подолу_нема_чого(self):
        from ядро import суд
        from ядро.поняття import Ситуація
        from ядро.тести.тест_н2 import _запис

        for слот, вид, стан in (("взуття", "tall boots", "нема_чого"), ("сумка", "bag", "нема_чого"),
                                ("низ", "skirt", "немає_входу")):
            with self.subTest(слот=слот):
                запис_ = збережений(f"place {місце_слота(слот)} | kind {вид}")
                річ_ = річ.читати(_запис("x", слот, запис=запис_))
                вирок = суд.судити_річ(річ_, Ситуація(1), {})
                self.assertEqual(вирок.чекліст["excess.hem_off_widest_point"]["стан"], стан)
