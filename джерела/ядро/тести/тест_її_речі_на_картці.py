"""Картка каже, чого серед її речей бракує й чому її речі тут нема (#7033).

Прохід «Її власні речі» 23.12: Вікторія просила не купувати всього нового, а картка купувала сім речей із дев'яти й мовчала
про її кардиган і кросівки. Кардиган вона вписала у форму як «Верх», і код судив його блузою на голе тіло."""
import json
from dataclasses import replace
from unittest import TestCase

from ядро import додатки, докупити, картка, запит, пул, річ_гардероба, розбір, руки, ситуація, суд
from ядро.поняття import Збій, Факт
from ядро.тести.записи_проб import ЗВИЧАЙНІ, збережений, звичайна, річ_запису
from ядро.тести.тест_гардероб_у_доборі import _річ
from ядро.тести.тест_н2 import _відповідь, _запис, _облік

_КАТАЛОГ = (("ж-1", "сукня", "dress"), ("ж-2", "взуття", "boots"), ("ж-3", "верхній_шар", "coat"), ("ж-4", "сумка", "bag"))
# Запис таблиці за видом старого коду: з ним звіряють її прохання.
_ЗАПИСИ = {"dress": "place dress | kind dress", "boots": "place shoes | kind tall boots",
           "coat": "place outer layer | kind coat", "bag": "place bag | kind bag",
           "blouse": "place top | kind blouse", "trousers": "place bottom | kind trousers",
           "jacket": "place outer layer | kind blazer", "cardigan": "place outer layer | kind cardigan",
           "beanie": "place headwear | kind knit hat", "brooch": "place brooch | kind brooch", "belt": "place belt | kind buckle belt",
           "watch": "place watch | kind watch", "tights": "place hosiery | kind tights"}


def _товар(ід, слот, вид, **поля):
    запис = {"запис": звичайна(вид) if вид in ЗВИЧАЙНІ else збережений(_ЗАПИСИ[вид])}
    return _запис(ід, слот, назва=вид, мітки_речі={"місце": слот, "код": {"kind": вид}}, **запис, **поля)


def _її_за_таблицею(ід, вид, місце):
    """Її річ із записом за таблицею — таким його пише й читає її гардероб."""
    return {**_річ(ід, вид, місце), "record": звичайна(вид)}


class МісцеРечі(TestCase):
    def _місце(self, сказала, місце, вид):
        річ = _річ("own-1", вид, місце)
        return річ_гардероба.для_розмови({**річ, "slot": сказала}, "own-1", True)["слот"]

    def test_верх_чи_верхній_шар_каже_запис(self):
        self.assertEqual(self._місце("top", "outerwear", "cardigan"), "верхній_шар")
        self.assertEqual(self._місце("coat", "top", "shirt"), "верх")

    def test_решту_місць_каже_вона(self):
        self.assertEqual(self._місце("dress", "top", "shirt"), "сукня")
        self.assertEqual(self._місце("jewels", "top", "shirt"), "верх")


class ЇїРечіНаКартці(TestCase):
    def _добір(self, *її, купівля="own_first"):
        факти = {"смуга_погоди": Факт("frost", "форма")}
        if купівля:
            факти["купівля"] = Факт(купівля, "форма")
        self.день = ситуація.скласти(1, факти, None)
        self.каталог = [_товар(*річ) for річ in _КАТАЛОГ]
        речі, відпали = річ_гардероба.для_добору(її, пул.рядки_за_ід(self.каталог))
        self.assertEqual(відпали, {})
        self.добір = пул.зібрати(self.день, 1, 37, self.каталог, гардероб=речі)
        self.адреси = _облік(self.добір)

    def _образ(self, *іди, поза=()):
        return розбір.прочитати(_відповідь(outfits=[{
            "id": "o1", "items": [self.адреси[ід] for ід in іди], "left_out": list(поза)}]), "складання", self.добір)[0]

    def _картка(self, образ):
        вирок = суд.судити(образ, self.день, self.добір, {}, каталог=self.каталог)
        self.assertNotIsInstance(вирок, Збій, вирок)
        self.вирок = вирок
        return картка.зібрати(образ, вирок, None, self.добір, (), ситуація=self.день)

    def _факти(self, образ, склад):
        self.обмін = руки._обмін("опис", self.добір, self.день, {}, {"мова_картки": "uk"}, [], образи=(образ,),
                                 вироки={образ.ід: self.вирок}, склад_картки=склад)
        звернення = next(self.обмін)
        self.assertNotIsInstance(звернення, Збій, звернення)
        return json.loads(звернення.модель["messages"][0]["content"])["facts"]

    def test_перелік_докупити_збігається_з_карткою(self):
        self._добір(_річ("own-1", "dress", "dress"), _річ("own-2", "bag", "bag"))
        склад = self._картка(образ := self._образ("own-1", "ж-2", "ж-3", "own-2"))
        self.assertEqual({р["н"] for р in склад.речі if р["н"] in склад.докуплене}, {self.адреси["ж-2"], self.адреси["ж-3"]})
        факти, межа = self._факти(образ, склад), запит.межа_картки(склад, self.день, записи=self.добір.записи)
        рядок, = межа.рядок_докупленого()
        self.assertEqual({факти[н]["slot"] for н in рядок["about"]}, {"shoes", "outerwear"})
        self.assertEqual(рядок["says"], "Доведеться докупити: чоботи, пальто.")

    def test_без_її_слова_переліку_нема(self):
        for купівля in (None, "new_welcome"):
            with self.subTest(купівля=купівля):
                self._добір(_річ("own-1", "bag", "bag"), купівля=купівля)
                self.assertEqual(self._картка(self._образ("ж-1", "ж-2", "ж-3", "ж-4")).докуплене, ())

    def test_річ_яку_зняв_день_має_причину_від_коду(self):
        self._добір(_її_за_таблицею("own-1", "sneakers", "shoes"), купівля=None)
        self.assertEqual([з["слот"] for з in self.добір.знято_її], ["взуття"])
        склад = self._картка(образ := self._образ("ж-1", "ж-2", "ж-3", "ж-4"))
        факт, = [ф for ф in self._факти(образ, склад).values() if ф["state"] == "left_out"]
        self.assertEqual((факт["what"], факт["hers"], факт["why"]),
                         ("Моя річ own-1", True, "it is not warm enough for that day"))

    def _невзяті(self, *іди, поза=()):
        склад = self._картка(self._образ(*іди, поза=поза))
        return {з["що"]: з["чому_en"] for з in склад.поза if з.get("її")}

    def test_про_штани_сказано_хоч_образ_із_сукнею(self):
        """Прохід 23.12 учетверте: її штани до ремонту не дійшли, бо всі образи були із сукнею, і картка мовчала."""
        штани = _річ("own-2", "trousers", "bottom")
        for купівля in ("own_first", None):
            with self.subTest(купівля=купівля):
                self._добір(_річ("own-1", "dress", "dress"), штани, _річ("own-3", "bag", "bag"), купівля=купівля)
                self.assertEqual(self._невзяті("own-1", "ж-2", "ж-3", "own-3"),
                                 {"Моя річ own-2": "in this outfit its place is taken by the dress"})
                self.assertEqual(self._невзяті("own-1", "ж-2", "ж-3", "ж-4"), {
                    "Моя річ own-2": "in this outfit its place is taken by the dress",
                    "Моя річ own-3": "another one like it is worn in its place"})
        # що сказала сама стилістка, код не повторює
        рядок = {"what": "штани", "why": "під сукню не пасують", "item": self.адреси["own-2"]}
        self.assertEqual(self._невзяті("own-1", "ж-2", "ж-3", "own-3", поза=[рядок]),
                         {"Моя річ own-2": "під сукню не пасують"})

    def test_кардиган_місця_пальта_не_займає(self):
        self._добір(_її_за_таблицею("own-1", "cardigan", "outerwear"))
        self.assertEqual(self._невзяті("ж-1", "ж-2", "ж-3", "ж-4"), {"Моя річ own-1": "this outfit is complete without it"})

    def test_великий_гардероб_картки_не_заливає(self):
        self._добір(*(_річ(f"own-{і}", "trousers", "bottom") for і in range(1, 7)))
        (що, _), = self._невзяті("ж-1", "ж-2", "ж-3", "ж-4").items()
        self.assertRegex(що, r"^Моя річ own-\d, Моя річ own-\d, Моя річ own-\d and 3 more of hers$")

    def test_річ_яку_бачила_стилістка_йде_з_її_назвою(self):
        self._добір(_річ("own-1", "bag", "bag"), купівля=None)
        н = self.адреси["own-1"]
        рядок = {"what": "her bag", "why": "замала на цілий день", "item": н}
        образ = self._образ("ж-1", "ж-2", "ж-3", "ж-4", поза=[рядок, {**рядок, "item": "#1·99"}])
        self.assertEqual(образ.поза, ({"що": "Моя річ own-1", "чому_en": "замала на цілий день", "її": True},
                                      {"що": "her bag", "чому_en": "замала на цілий день"}))
        # річ, що стоїть у складі, пропущеною не є
        self.assertEqual(self._образ("ж-1", "ж-2", "ж-3", "own-1", поза=[рядок]).поза, ())

    def test_речення_про_її_річ_лишається_хоч_вид_у_складі_є(self):
        self._добір(_річ("own-1", "sneakers", "shoes"))
        склад = self._картка(образ := self._образ("ж-1", "ж-2", "ж-3", "ж-4"))
        факти = self._факти(образ, склад)
        за_станом = {}
        for н, ф in факти.items():
            за_станом.setdefault(ф["state"], []).append(н)
        місце = {факти[н]["slot"]: н for н in за_станом["item"]}
        каже = "Твоїх кросівок не взяла: у мороз вони не досить теплі."
        with self.assertRaises(StopIteration) as стоп:
            self.обмін.send({"текст": json.dumps({
                "text": [{"about": [*місце.values(), *за_станом["known"]], "says": "Сукня з пальтом закривають тебе в мороз."},
                         *({"about": [н], "says": "Верхній одяг тут важить найбільше."} for стан, номери in за_станом.items()
                           if стан not in ("item", "known", "held", "left_out") for н in номери)],
                "advice": [{"about": [місце["outerwear"]], "says": "Застебни пальто перед виходом."}],
                "unknown": [{"about": [н], "says": "Цього я не змогла перевірити."} for н in за_станом.get("held", ())],
                "left_out": [{"about": [за_станом["left_out"][0]], "kinds": ["shoes"], "says": каже}]}, ensure_ascii=False)})
        опис, *_ = стоп.exception.value
        self.assertNotIsInstance(опис, Збій, опис)
        self.assertEqual([р["says"] for р in опис.речення["left_out"]], [каже])
        # Що доведеться купити, код дописує останнім реченням пояснення.
        self.assertEqual(опис.речення["text"][-1]["says"], "Доведеться докупити: сукню, чоботи, пальто, сумку.")


class ЛишеПотрібне(TestCase):
    """Тричі (проходи 23.12) стилістка на «не хочу все нове купувати» брала товар: сумку й жакет замість її речей,
    брошку. Що йде з крамниць, вирішує код."""
    _КАТАЛОГ = (*_КАТАЛОГ, ("ж-5", "верх", "blouse"), ("ж-6", "низ", "trousers"), ("ж-7", "верхній_шар", "jacket"),
                ("ж-8", "головний_убір", "beanie"), ("ж-9", "брошка", "brooch"), ("ж-10", "пояс", "belt"),
                ("ж-11", "інше", "watch"), ("ж-12", "інше", "tights"))

    def _добір(self, *її, купівля="own_first", погода="frost", **факти):
        факти = {"смуга_погоди": Факт(погода, "форма")} | факти
        if купівля:
            факти["купівля"] = Факт(купівля, "форма")
        self.день = ситуація.скласти(1, факти, None)
        каталог = [_товар(f"{ід}-{і}", слот, вид, url="https://example.com/i", фото=["https://example.com/i"])
                   for ід, слот, вид in self._КАТАЛОГ for і in range(25)]
        речі, відпали = річ_гардероба.для_добору(її, пул.рядки_за_ід(каталог))
        self.assertEqual(відпали, {})
        речі = tuple((рядок, р if р.запис else replace(р, запис=річ_запису(_ЗАПИСИ[р.код["kind"].значення]).запис))
                     for рядок, р in речі)
        return пул.будівник(self.день, каталог, {}, речі)(1, 37)

    def _з_крамниць(self, добір):
        за_ід = {ід: вид for ід, _, вид in self._КАТАЛОГ}
        іди = [*(р.ід for н, р in добір.записи.items() if н not in добір.гардероб), *добір.резерв_доповнень]
        return {за_ід[ід.rpartition("-")[0]] for ід in іди}

    def test_з_крамниць_лише_потрібне_дню_чого_в_неї_нема(self):
        сукня, сумка = _річ("own-1", "dress", "dress"), _річ("own-2", "bag", "bag")
        кардиган = _її_за_таблицею("own-3", "cardigan", "outerwear")
        self.assertEqual(self._з_крамниць(self._добір(сукня, сумка, кардиган)), {"coat", "boots", "beanie", "tights"})
        self.assertEqual(self._з_крамниць(self._добір(сукня)), {"coat", "boots", "beanie", "tights", "bag"})
        # у м'яку погоду кардиган — її верхній одяг, а на холод нічого не треба
        self.assertEqual(self._з_крамниць(self._добір(сукня, сумка, кардиган, погода="mild")), {"boots"})

    def test_основу_докуповують_лише_до_цілої(self):
        холодне = {"coat", "boots", "beanie", "tights", "bag"}
        низ = _річ("own-1", "trousers", "bottom")
        self.assertEqual(self._з_крамниць(self._добір(низ)), {*холодне, "blouse"})
        self.assertEqual(self._з_крамниць(self._добір()), {*холодне, "blouse", "trousers", "dress"})

    def test_річ_яку_просить_сама_йде_з_крамниці_доки_такої_не_має(self):
        просить = {"бажання": Факт(({"kind": ("blazer",)},), "її_слова", "хочу жакет")}
        сукня = _річ("own-1", "dress", "dress")
        self.assertIn("jacket", self._з_крамниць(self._добір(сукня, **просить)))
        self.assertNotIn("jacket", self._з_крамниць(self._добір(сукня, _річ("own-2", "jacket", "outerwear"), **просить)))
        # просить штани, а своє в неї — сукня: до штанів потрібен верх
        штани = {"бажання": Факт(({"kind": ("trousers",)},), "її_слова", "хочу штани")}
        self.assertLessEqual({"trousers", "blouse"}, self._з_крамниць(self._добір(сукня, **штани)))

    def test_без_її_слова_добір_той_самий(self):
        for купівля in ("new_welcome", None):
            with self.subTest(купівля=купівля):
                добір = self._добір(_річ("own-1", "dress", "dress"), купівля=купівля)
                self.assertIsNone(добір.види_докупити)
                self.assertLessEqual({"dress", "brooch", "jacket", "belt", "watch"}, self._з_крамниць(добір))

    def test_зайвого_доповнення_не_додає_й_за_назвою(self):
        добір = self._добір(_річ("own-1", "dress", "dress"))
        тіло = json.loads(запит.запит("складання", добір, self.день, {}).модель["messages"][0]["content"])
        self.assertIn("tights", тіло["addition_kinds"])
        self.assertTrue({"brooch", "watch", "blazer", "buckle belt", "other"}.isdisjoint(тіло["addition_kinds"]))
        групи = додатки.потреби(добір, [{"kind": вид, "name": вид} for вид in ("tights", "brooch", "ring", "other")])
        self.assertEqual([г.стан for г in групи], ["pending", *["no_pool_match"] * 3])
        дощ = self._добір(опади=Факт("rain", "форма"))
        self.assertIn("other", докупити.види_для_стилістки(дощ))  # парасолька

    def test_закрите_місце_нестачею_каталогу_не_є(self):
        self.assertFalse({"сукня", "брошка", "сумка"} & {
            з["слот"] for з in self._добір(_річ("own-1", "dress", "dress"), _річ("own-2", "bag", "bag")).нестача})


class ЇїРечіВДоборі(TestCase):
    """Прохід 23.12 удруге: кардиган із мотивом на животі у добір не дійшов, хоч купувати вона не хотіла."""
    def _добір(self, купівля, *, мета=True):
        факти = {"смуга_погоди": Факт("frost", "форма")}
        if купівля:
            факти["купівля"] = Факт(купівля, "форма")
        if мета:
            факти |= {"мета": Факт("conceal", "форма"), "мета_зони": Факт(("belly",), "форма")}
        каталог = [_товар(f"{ід}-{і}", слот, вид)
                   for ід, слот, вид in _КАТАЛОГ for і in range(25)]
        річ = _річ("own-1", "cardigan", "outerwear")
        річ["record"] = збережений("place outer layer | kind cardigan | warms moderately | pattern what floral; size large; "
                                   "where one spot; spot waist")
        речі, відпали = річ_гардероба.для_добору([річ, _річ("own-2", "bag", "bag")], пул.рядки_за_ід(каталог))
        self.assertEqual(відпали, {})
        return пул.зібрати(ситуація.скласти(1, факти, None), 1, 37, каталог, гардероб=речі)

    def test_мотив_на_животі_не_ховає_її_кардигана_коли_купувати_не_хоче(self):
        self.assertIn("own-1", _облік(self._добір("own_first")))
        # Без цього слова вистачає каталогу, і картка каже причину.
        добір = self._добір(None)
        self.assertNotIn("own-1", _облік(добір))
        self.assertEqual([(з["слот"], з["чому"]) for з in добір.знято_її],
                         [("верхній_шар", "its pattern sits right where she wants no attention")])
        self.assertIn("own-1", _облік(self._добір(None, мета=False)))
