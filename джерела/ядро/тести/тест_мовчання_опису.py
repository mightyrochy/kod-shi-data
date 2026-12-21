"""Мовчання опису (наряд #6626, корінь `Річ-запис-речі`): що означає мовчання опису про ознаку, каже таблиця
(`дані/мітки_речі.json`: `мовчання`, `умова`), а ставить відповідь код (`запис.застосувати_мовчання`). Що поставила таблиця,
читачі бачать як «невідомо» (`запис.код_читача`).
Моделей тест не кличе: відповіді моделі й описи — записаний текст; файл записів каталогу читає прямо."""
import copy
import gzip
import json
import unittest
from pathlib import Path

from ядро import записи_речей, запис, пошук_покупки, річ
from ядро.величини import метали
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ, НЕ_СТОСУЄТЬСЯ

ФАЙЛ = Path(__file__).resolve().parents[2] / "каталог_записи_речей_v2.jsonl.gz"
ОПИС = "A plain black item. It sits close to the body and is made of a smooth, matte fabric."


def _запис(код, опис=ОПИС, місце="верх", **решта):
    return {"місце": місце, "код": dict(код), "опис": опис, **решта}


def _після(код, опис=ОПИС, місце="верх", **решта):
    річ = _запис(код, опис, місце, **решта)
    запис.застосувати_мовчання(річ)
    return річ


class Таблиця(unittest.TestCase):
    def test_кожне_поле_моделі_має_відповідь_на_мовчання(self):
        for поле, о in запис.ПОЛЯ.items():
            with self.subTest(поле):
                if поле in запис.ВИВЕДЕНІ or "речі" in о["значення"]:
                    self.assertNotIn("мовчання", о)
                else:
                    self.assertIn(о["мовчання"], ("none", НЕВІДОМО))

    def test_none_лише_там_де_none_є_відповіддю_поля(self):
        for поле, о in запис.ПОЛЯ.items():
            if о.get("мовчання") == "none":
                with self.subTest(поле):
                    self.assertEqual(запис.поле_запису(поле, "none", о["де"][0], повний=True), ("none", None))
                    self.assertNotIn("умова", о)

    def test_умова_читає_наявне_поле_за_його_кодами(self):
        for поле, о in запис.ПОЛЯ.items():
            if "умова" not in о:
                continue
            умова = о["умова"]
            with self.subTest(поле):
                self.assertEqual(set(умова), {"поле", "коди"})
                сп = запис.ПОЛЯ[умова["поле"]]["значення"]
                коди = set(сп.get("коди", ())) | {к for з in sp_групи(сп) for к in з["коди"]}
                self.assertTrue(умова["коди"] and set(умова["коди"]) <= коди)
                self.assertEqual(о["мовчання"], НЕВІДОМО)

    def test_у_таблиці_нема_слів_опису(self):
        """Код слів опису не читає (п.12): що опис мовчав, каже підстава моделі, а не словник у таблиці."""
        for поле, о in запис.ПОЛЯ.items():
            with self.subTest(поле):
                self.assertNotIn("слова_опису", о)


def sp_групи(сп):
    return (сп.get("за_місцем") or {}).values()


ТИША = {"basis": {}}


def _тиша(*поля):
    """Підстава моделі: на ці поля опис мовчав."""
    return {"basis": {п: "silence" for п in поля}}


class Правило(unittest.TestCase):
    def test_none_там_де_таблиця_каже_none_а_модель_сказала_невідомо(self):
        р = _після({"hood": НЕВІДОМО})
        self.assertEqual(р["код"]["hood"], "none")
        self.assertEqual(р["з_мовчання"], ["hood"])

    def test_невідомо_там_де_таблиця_каже_невідомо_а_модель_сказала_none_з_мовчання(self):
        р = _після({"fastening": "none", "sleeve_shape": "none"}, слова=_тиша("fastening", "sleeve_shape"))
        self.assertEqual((р["код"]["fastening"], р["код"]["sleeve_shape"]), (НЕВІДОМО, НЕВІДОМО))
        self.assertNotIn("з_мовчання", р)  # «невідомо» нічого не припускає
        self.assertNotIn("basis", р.get("слова", {}))  # підстави в не-відповіді нема

    def test_none_з_підставою_словами_опису_таблиця_не_стирає(self):
        р = _після({"fastening": "none", "extras": "none"}, слова={"basis": {"fastening": "no buttons or zips"}})
        self.assertEqual((р["код"]["fastening"], р["код"]["extras"]), ("none", "none"))

    def test_none_без_підстави_таблиця_не_стирає(self):
        """Запис, якого підстав не писали (чинний архів): що опис казав «нема» чи мовчав, код слів не читає — «none» лишається."""
        р = _після({"fastening": "none"})
        self.assertEqual(р["код"]["fastening"], "none")

    def test_значення_моделі_лишається_завжди(self):
        код = {"hood": "yes", "lining": "full", "pockets": [{"kind": "patch", "where": "front"}],
               "sleeve_shape": {НЕ_ПЕВНИЙ: ["slim", "straight"]}}
        р = _після(код, слова=_тиша(*код))
        self.assertEqual(р["код"], код)

    def test_слово_моделі_поза_кодами_значення_і_лишається(self):
        код = {"condition": "none noted; the description reports no pilling", "closure_point": "none visible"}
        р = _після(код, слова=_тиша("condition", "closure_point"))
        self.assertEqual(р["код"], код)
        self.assertNotIn("з_мовчання", р)

    def test_різні_відповіді_на_ту_саму_тишу_стають_однією(self):
        """Та сама річ в іншому кольорі: «none» в одної, «невідомо» в другої — тиша опису одна й відповідь одна."""
        одна = _після({"pockets": "none", "hood": "none", "fastening": "none"},
                      слова=_тиша("pockets", "hood", "fastening"))
        друга = _після({"pockets": НЕВІДОМО, "hood": НЕВІДОМО, "fastening": НЕВІДОМО})
        self.assertEqual(одна["код"], друга["код"])
        self.assertEqual(одна["код"], {"pockets": НЕВІДОМО, "hood": "none", "fastening": НЕВІДОМО})
        self.assertEqual(одна["з_мовчання"], друга["з_мовчання"])  # і позначка та сама: «none» з тиші — припущення

    def test_кишені_мовчання_не_стає_нема(self):
        """Бічних кишень на фото часто не видно: таблиця каже про кишені «невідомо» (рішення ведучої #6626)."""
        р = _після({"pockets": НЕВІДОМО})
        self.assertEqual(р["код"]["pockets"], НЕВІДОМО)
        self.assertNotIn("з_мовчання", р)

    def test_причина_hidden_й_not_applicable_лишаються(self):
        р = _після({"hood": НЕВІДОМО, "pockets": НЕВІДОМО, "fastening": НЕВІДОМО},
                   причини={"hood": "hidden", "pockets": "not_applicable", "fastening": "not_said"})
        self.assertEqual((р["код"]["hood"], р["код"]["pockets"]), (НЕВІДОМО, НЕВІДОМО))
        self.assertEqual(р["причини"], {"hood": "hidden", "pockets": "not_applicable", "fastening": "not_said"})

    def test_причина_not_said_відпадає_коли_таблиця_ставить_none(self):
        р = _після({"hood": НЕВІДОМО}, причини={"hood": "not_said"})
        self.assertEqual(р["код"]["hood"], "none")
        self.assertNotIn("причини", р)

    def test_поле_якого_нема_в_коді_не_з_являється(self):
        р = _після({"fastening": "none"})
        self.assertNotIn("hood", р["код"])

    def test_поле_не_для_місця_речі_не_чіпає(self):
        р = _після({"hood": НЕВІДОМО}, місце="взуття")
        self.assertEqual(р["код"]["hood"], НЕВІДОМО)

    def test_комплект_кожна_частина_за_своїм_місцем(self):
        р = _запис({"parts": [{"slot": "верх", "kind": "jacket", "hood": НЕВІДОМО, "fastening": "none"},
                              {"slot": "низ", "kind": "trousers", "hood": НЕВІДОМО}]}, місце="комплект",
                   слова={"parts": {"1": {"basis": {"fastening": "silence"}}}})
        запис.застосувати_мовчання(р)
        перша, друга = р["код"]["parts"]
        self.assertEqual((перша["hood"], перша["fastening"]), ("none", НЕВІДОМО))
        self.assertEqual(друга["hood"], НЕВІДОМО)  # каптура в низу нема в таблиці
        self.assertEqual(р["з_мовчання"], [[1, "hood"]])
        self.assertNotIn("basis", р["слова"]["parts"]["1"])

    def test_комплект_причини_частини_тримають_і_в_файлі(self):
        р = _запис({"parts": [{"slot": "верх", "kind": "jacket", "hood": НЕВІДОМО}]}, місце="комплект",
                   частини_запису=[{"причини": {"hood": "hidden"}}])
        запис.застосувати_мовчання(р)
        self.assertEqual(р["код"]["parts"][0]["hood"], НЕВІДОМО)
        self.assertNotIn("з_мовчання", р)

    def test_комплект_закодовані_частини_несуть_свої_позначки(self):
        перша = json.dumps({"code": {"kind": "set", "parts": [{"kind": "jacket", "slot": "верх", "hood": "unknown"},
                                                             {"kind": "trousers", "slot": "низ"}]}})
        частини = [json.dumps({"code": {"kind": "jacket", "hood": "unknown", "print": "unknown"}}),
                   json.dumps({"code": {"kind": "trousers", "print": "striped"}})]
        р, чекає = запис.record_description("A jacket and trousers.", перша, "комплект", part_answers=частини)
        self.assertEqual(чекає, ())
        self.assertEqual(sorted(п for п in р["з_мовчання"] if isinstance(п, list)), [[1, "hood"], [1, "print"]])

    def test_правило_нерухома_точка(self):
        один = _після({"hood": НЕВІДОМО, "fastening": "none", "lapel_type": "none", "collar": "band",
                       "knit_gauge": НЕВІДОМО, "construction": "woven", "closure_point": НЕВІДОМО},
                      слова=_тиша("fastening"))
        два = copy.deepcopy(один)
        запис.застосувати_мовчання(два)
        self.assertEqual(один, два)

    def test_позначка_живе_й_після_повторного_проходу_без_підстав(self):
        один = _після({"hood": НЕВІДОМО})
        самі_клітинки = {"код": один["код"], "місце": "верх", "з_мовчання": один["з_мовчання"]}
        запис.застосувати_мовчання(самі_клітинки)
        self.assertEqual(самі_клітинки["з_мовчання"], ["hood"])


class НеСтосується(unittest.TestCase):
    """Питання стоїть лише за певної відповіді іншої клітинки; «не стосується», «none» й «невідомо» — три різні відповіді."""

    def test_лацкани(self):
        for комір, чекаємо in (("lapels", НЕВІДОМО), ({НЕ_ПЕВНИЙ: ["lapels", "shawl"]}, НЕВІДОМО), ("band", НЕ_СТОСУЄТЬСЯ),
                               ("none", НЕВІДОМО), (НЕВІДОМО, НЕВІДОМО), ({НЕ_ПЕВНИЙ: ["lapels", "band"]}, НЕВІДОМО)):
            with self.subTest(комір=комір):
                р = _після({"collar": комір, "lapel_type": "none"}, слова=_тиша("collar", "lapel_type"))
                self.assertEqual(р["код"]["lapel_type"], чекаємо)

    def test_не_стосується_не_плутається_з_none_й_невідомо(self):
        р = _після({"collar": "band", "lapel_type": НЕВІДОМО, "hood": НЕВІДОМО, "fastening": НЕВІДОМО})
        self.assertEqual({р["код"]["lapel_type"], р["код"]["hood"], р["код"]["fastening"]},
                         {НЕ_СТОСУЄТЬСЯ, "none", НЕВІДОМО})
        self.assertEqual(р["з_мовчання"], ["lapel_type", "hood"])

    def test_не_стосується_і_без_підстав_бо_умову_читає_клітинка_а_не_слово(self):
        р = _після({"collar": "band", "lapel_type": "none"})
        self.assertEqual(р["код"]["lapel_type"], НЕ_СТОСУЄТЬСЯ)

    def test_в_язаний_верх_має_питання_про_в_язку_а_ткана_річ_ні(self):
        for конструкція, чекаємо in (("knit", НЕВІДОМО), ("jersey", НЕВІДОМО), ("woven", НЕ_СТОСУЄТЬСЯ),
                                     (НЕВІДОМО, НЕВІДОМО)):
            with self.subTest(конструкція):
                р = _після({"construction": конструкція, "knit_gauge": "none"}, слова=_тиша("knit_gauge"))
                self.assertEqual(р["код"]["knit_gauge"], чекаємо)

    def test_значення_поля_з_умовою_лишається_навіть_коли_умова_не_виконана(self):
        р = _після({"collar": "band", "lapel_type": "notch"})
        self.assertEqual(р["код"]["lapel_type"], "notch")

    def test_умова_читає_відповідь_таблиці_а_не_слово_моделі(self):
        """Комір «none» модель сказала з тиші; таблиця каже про комір «невідомо» — отже, про лацкани теж невідомо."""
        р = _після({"collar": "none", "lapel_type": "none"}, слова=_тиша("collar", "lapel_type"))
        self.assertEqual((р["код"]["collar"], р["код"]["lapel_type"]), (НЕВІДОМО, НЕВІДОМО))

    def test_окуляри_мають_питання_про_лінзи_а_купальник_ні(self):
        for вид, чекаємо in (("glasses", НЕВІДОМО), ("swimsuit", НЕ_СТОСУЄТЬСЯ)):
            р = _після({"kind": вид, "lens_use": "none"}, місце="інше", слова=_тиша("lens_use"))
            self.assertEqual(р["код"]["lens_use"], чекаємо)


class Читачі(unittest.TestCase):
    def test_розбір_лишає_стан(self):
        р = запис.розібрати(json.dumps({"code": {"lapel_type": НЕ_СТОСУЄТЬСЯ, "kind": "blouse"}}), "верх")
        self.assertEqual(р["код"]["lapel_type"], НЕ_СТОСУЄТЬСЯ)
        self.assertEqual(р["збої"], [])

    def test_читач_бачить_не_стосується_як_невідомо_а_не_як_значення(self):
        self.assertEqual(запис.поле_факту("lapel_type", НЕ_СТОСУЄТЬСЯ, "верх"), (НЕВІДОМО, None))
        факти = запис.факти({"код": {"lapel_type": НЕ_СТОСУЄТЬСЯ, "hood": "none", "collar": "band"}, "крамниця": []})
        self.assertEqual(set(факти), {"hood", "collar"})

    def test_запис_за_описом_дістає_відповідь_таблиці(self):
        відповідь = json.dumps({"code": {"kind": "blouse", "collar": "band", "lapel_type": "none", "hood": "unknown",
                                         "fastening": "none"},
                                "basis": {"collar": "a band collar", "lapel_type": "silence", "fastening": "silence"}})
        р = запис.з_опису("A cream blouse with a band collar and a smooth, matte finish.", відповідь, "верх")
        код = р["код"]
        self.assertEqual((код["lapel_type"], код["hood"], код["fastening"]), (НЕ_СТОСУЄТЬСЯ, "none", НЕВІДОМО))
        self.assertEqual(р["з_мовчання"], ["lapel_type", "hood"])
        self.assertEqual(р["слова"]["basis"], {"collar": "a band collar"})

    def test_none_словами_опису_з_відповіді_моделі_лишається(self):
        відповідь = json.dumps({"code": {"kind": "blouse", "fastening": "none", "print": "none"},
                                "basis": {"fastening": "pulls on over the head, no buttons", "print": "solid black"}})
        р = запис.з_опису("A blouse that pulls on over the head, no buttons.", відповідь, "верх")
        self.assertEqual(р["код"]["fastening"], "none")
        self.assertNotIn("з_мовчання", р)


def _річ(код, слот="верх", **решта):
    return річ.читати({"id": "т", "слот": слот, "мітки_речі": {"місце": слот, "код": код, "повний_запис": True,
                                                            "крамниця": [], **решта}})


class Припущення(unittest.TestCase):
    """«none», який поставила таблиця (`з_мовчання`), — не доказ: жоден читач не робить із нього ні «без візерунка» для
    неї, ні підстави відмовити речі чи відсіяти її. «none», який сказала модель словами опису, читають, як і досі."""

    ПОЛЯ = {"print": "none", "hood": "none", "waistline": "none", "metal_tone": "none"}

    def test_річ_не_знає_того_чого_опис_не_казав(self):
        р = _річ({"kind": "blouse", **self.ПОЛЯ}, з_мовчання=list(self.ПОЛЯ))
        self.assertEqual(set(self.ПОЛЯ) & set(р.код), set())
        self.assertNotEqual(р.поля["візерунок"].значення, "solid")
        self.assertNotEqual(метали.тони_металу(р), {"none"})

    def test_none_словами_опису_лишається_нема(self):
        р = _річ({"kind": "blouse", **self.ПОЛЯ})
        self.assertEqual({п: р.код[п].значення for п in ("hood", "waistline", "metal_tone")},
                         {"hood": "none", "waistline": "none", "metal_tone": "none"})
        self.assertEqual(р.поля["візерунок"].значення, "solid")

    def test_стилістці_й_судді_припущення_не_їде(self):
        збережене = {"ід": "т", "слот": "верх", "мітки_речі": {
            "місце": "верх", "код": {"kind": "blouse", "print": "none", "hood": "none"}, "з_мовчання": ["print"]}}
        код = річ.запис_фото(збережене)["код"]
        self.assertEqual((код["print"], код["hood"]), (НЕВІДОМО, "none"))
        self.assertEqual(збережене["мітки_речі"]["код"]["print"], "none")  # збережене не міняється

    def test_пошук_однотонної_не_бере_припущення_за_доказ(self):
        def рядок(ід, **решта):
            return {"id": ід, "слот": "верх", "мітки_речі": {"місце": "верх", "код": {"kind": "blouse", "print": "none"},
                                                           **решта}}
        варіанти, без_коду = пошук_покупки.знайти([рядок("сказано"), рядок("припущено", з_мовчання=["print"])],
                                                 {"pattern": "none"})
        self.assertEqual([в["id"] for в in варіанти], ["сказано"])
        self.assertEqual(без_коду, {"pattern": 1})

    def test_комплект_припущення_в_частині_теж_невідомо(self):
        р = _річ({"kind": "set", "parts": [{"slot": "верх", "kind": "jacket", "hood": "none", "print": "none"}]},
                 слот="комплект", з_мовчання=[[1, "hood"]])
        частина = річ.частини(р)[0]
        self.assertNotIn("hood", частина.код)
        self.assertIn("print", частина.код)

    def test_позначка_доїжджає_з_файла_до_рядка_каталогу(self):
        джерело = {"т": {"місце": "верх", "код": {"kind": "blouse", "print": "none"}, "крамниця": [], "повний_запис": True,
                         "з_мовчання": ["print"]}}
        [рядок] = записи_речей.вкласти([{"id": "т", "слот": "верх"}], джерело)
        self.assertEqual(рядок["мітки_речі"].get("з_мовчання"), ["print"])
        self.assertNotEqual(річ.читати(рядок).поля["візерунок"].значення, "solid")


class Архів(unittest.TestCase):
    def test_чинний_файл_уже_має_відповідь_таблиці_у_кожного_сьомого_запису(self):
        """Файл переписано тим самим кодом (`аудит/проби/запис-речі-з-описів/мовчання-таблиці/переписати.py`): повторний
        прохід нічого не міняє. Усі записи проганяє лічба в README проби, тут — кожен сьомий."""
        перевірено = 0
        with gzip.open(ФАЙЛ, "rt", encoding="utf-8") as потік:
            for номер, рядок in enumerate(потік):
                if номер % 7:
                    continue
                ід, річ = json.loads(рядок)
                if not isinstance(річ.get("код"), dict):
                    continue
                ще_раз = copy.deepcopy(річ)
                запис.застосувати_мовчання(ще_раз)
                with self.subTest(ід):
                    self.assertEqual(річ, ще_раз)
                перевірено += 1
        self.assertGreater(перевірено, 3000)


if __name__ == "__main__":
    unittest.main()
