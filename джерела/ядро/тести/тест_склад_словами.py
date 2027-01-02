"""`склад` — слова крамниці чи жінки, переказані моделлю: волокна й частки стають даними крамниці (#6473)."""
import unittest

from параметри_складу import не_волокна, сказані_волокна
from читання_запису import зі_збереженого
from ядро import питання_речі as таблиця, рядок_запису, умови_речі
from ядро.записи_речей import вкласти
from ядро.річ_таблиці import КОДИ_КРАМНИЦІ, ПОЗА_ПЕРЕЛІКОМ, ПРОПУЩЕНО, Волокно, Крамниця
from ядро.тести.записи_проб import місце_слота


def _річ(склад, крамниця=None, місце="верх", редакція=5, доповнення=""):
    рядки = f"place {місце_слота(місце)}" + (f"\ncomposition {склад}" if склад else "")
    return зі_збереженого({"редакція": редакція, "рядки": рядки, "доповнення": доповнення}, крамниця)


def _волокна(річ):
    return [tuple(в) for в in річ.крамниця.склад]


def _вади(річ):
    return [(в.чому, в.слово) for в in річ.вади if в.ключ == "composition"]


class СкладСловами(unittest.TestCase):
    def test_частини_й_частки(self):
        річ = _річ("shell: wool 77,5%, polyester 22.5; lining: viscose; манжети: acrylic 100")
        self.assertEqual(_волокна(річ), [("shell", "wool", 77.5), ("shell", "polyester", 22.5),
                                         ("lining", "viscose", None), ("trim", "acrylic", 100)])
        self.assertEqual(_вади(річ), [])
        self.assertEqual(_волокна(_річ("cotton 95, elastane 5")), [("shell", "cotton", 95), ("shell", "elastane", 5)])

    def test_наповнювач(self):
        for склад, код in (("filling: down 80, feather 20", "down"), ("filling: polyester 100", "synthetic"),
                           ("filling: synthetic fill", "synthetic"), ("shell: polyester 100", None)):
            with self.subTest(склад=склад):
                self.assertEqual((_річ(склад).крамниця.наповнювач, _вади(_річ(склад))), (код, []))

    def test_волокно_поза_переліком_вада_а_не_запис(self):
        річ = _річ("shell: cotton 80, рогоза 20")
        self.assertEqual((_волокна(річ), _вади(річ)), ([("shell", "cotton", 80)], [(ПОЗА_ПЕРЕЛІКОМ, "рогоза")]))
        ще = _річ("shell: cotton 80, рогоза 20", доповнення="composition shell: cotton 80, linen 20")
        self.assertEqual((_волокна(ще), _вади(ще)), ([("shell", "cotton", 80), ("shell", "linen", 20)], []))
        self.assertEqual(_вади(_річ("shell: cotton 80, other 20")), [])

    def test_своя_назва_частини_верх_де_верху_не_названо(self):
        """rito, sunwin: «composition composition shell: …» і «yarn: …» ставали оздобою, і «без вовни» лишалось без відповіді."""
        верх, підкладка = ("shell", "wool", 50), ("lining", "viscose", 100)
        for склад, волокна in (("composition shell: wool 50", [верх]), ("composition: wool 50", [верх]), ("yarn: wool 50", [верх]),
                               ("composition yarn: wool 50; lining 2: viscose 100", [верх, підкладка]),
                               ("top: wool 50; skirt: linen 100", [верх, ("shell", "linen", 100)]),
                               ("shell: wool 50; lace: cotton 100", [верх, ("trim", "cotton", 100)]),
                               ("lace: cotton 100; knit: wool 50", [("trim", "cotton", 100), верх]), ("lace: wool 50", [верх]),
                               ("waistband: elastane 50", [("trim", "elastane", 50)])):
            with self.subTest(склад=склад):
                self.assertEqual((_волокна(_річ(склад)), _вади(_річ(склад))), (волокна, []))
        ще = _річ("composition none", доповнення="composition shell: wool 50")
        self.assertEqual(_волокна(ще), [верх])

    def test_параметр_крамниці_старший_за_слова(self):
        вовна = Крамниця(склад=(Волокно("shell", "wool", 60), Волокно("shell", "acrylic", 40)), наповнювач="down")
        річ = _річ("shell: wool 80, acrylic 20; lining: viscose 100; filling: synthetic fill", вовна)
        self.assertEqual(_волокна(річ), [("shell", "wool", 60), ("shell", "acrylic", 40), ("lining", "viscose", 100)])
        self.assertEqual(річ.крамниця.наповнювач, "down")

    def test_параметр_без_часток_бере_їх_зі_слів_коли_волокна_ті_самі(self):
        без_часток = Крамниця(склад=(Волокно("shell", "wool"),))
        self.assertEqual(_волокна(_річ("shell: wool 80, acrylic 20", без_часток)), [("shell", "wool", 80), ("shell", "acrylic", 20)])
        self.assertEqual(_волокна(_річ("shell: cotton 80, acrylic 20", без_часток)), [("shell", "wool", None)])

    def test_штучний_шовк_не_шовк(self):
        """wearme ж-16751: крамниця каже «Штучний шовк», модель переказала «silk», і жінці без синтетики радили шовкову блузу."""
        штучне = Крамниця(не_волокна=("silk",))
        for склад, волокна in (("shell: silk", []), ("shell: silk, viscose", []), ("shell: cotton", [("shell", "cotton", None)]),
                               ("shell: viscose 60, silk 40", [("shell", "viscose", 60)]),
                               ("shell: silk; lining: silk 100", [("lining", "silk", 100)])):
            with self.subTest(склад=склад):
                self.assertEqual(_волокна(_річ(склад, штучне)), волокна)
        self.assertEqual(_волокна(_річ("", Крамниця(склад=(Волокно("shell", "silk"),), не_волокна=("silk",)))), [])
        частками = Крамниця(склад=(Волокно("shell", "silk", 100),), не_волокна=("silk",))
        self.assertEqual(_волокна(_річ("shell: silk", частками)), [("shell", "silk", 100)])
        річ = _річ("shell: silk", штучне)
        self.assertEqual(_волокна(зі_збереженого(річ.в_json())), [])

    def test_назва_штучної_тканини_з_карток(self):
        for офер, волокна in (({"параметри": {"склад": "Штучний шовк"}}, ("silk",)),
                              ({"назва": "Сукня з шовку-армані", "параметри": {}}, ("silk",)),
                              ({"опис": "Пальто з матеріалу під кашемір."}, ("cashmere",)),
                              ({"опис": "Верх — шовк. Підкладка зі штучного шовку."}, ()),
                              ({"опис": "Верх — натуральний шовк. Підкладка: штучний шовк."}, ()),
                              ({"параметри": {"~Матеріал підкладки": "Штучний шовк", "~Матеріал": "Шовк"}}, ())):
            with self.subTest(офер=офер):
                self.assertEqual(не_волокна(офер), волокна)

    def test_крамниця_каже_штучний_шовк_і_запис_дня_теж(self):
        запис = {"редакція": 5, "рядки": "place top | kind blouse\ncomposition shell: silk"}
        офер = {"id": "ж-1", "назва": "Блуза шовкова", "параметри": {"склад": "Штучний шовк"}}
        рядок, = вкласти([{"id": "ж-1", "слот": "верх"}], {"ж-1": запис}, [офер])
        self.assertEqual(_волокна(зі_збереженого(рядок["запис"])), [])

    def test_нема_відповідь_а_мовчання_вада_лише_з_п_ятої_редакції(self):
        self.assertEqual((_волокна(_річ("none")), _вади(_річ("none"))), ([], []))
        self.assertEqual(_вади(_річ("")), [(ПРОПУЩЕНО, "")])
        self.assertEqual(_вади(_річ("", редакція=4)), [])
        self.assertEqual(_вади(_річ("", місце="взуття")), [])

    def test_річ_комплекту_має_свій_склад_або_спільний(self):
        річ = зі_збереженого({"редакція": 5, "рядки": "place set\ncomposition shell: linen 100\n+ 1\nplace top\n+ 2\nplace bottom\n"
                                                      "composition shell: cotton 100"})
        self.assertEqual([_волокна(р) for р in річ.речі], [[("shell", "linen", 100)], [("shell", "cotton", 100)]])
        self.assertEqual(_вади(річ), [])

    def test_кожне_слово_має_код_крамниці(self):
        питання = таблиця.ПИТАННЯ["composition"]
        self.assertEqual(list(питання["коди"]), питання["слова"])
        self.assertEqual(set(питання["коди"].values()), set(КОДИ_КРАМНИЦІ["волокно"]))
        self.assertLessEqual({*питання["наповнювачі"].values(), *питання["наповнювач_із_волокна"].values()},
                             set(КОДИ_КРАМНИЦІ["наповнювач"]))


class НазваНеСклад(unittest.TestCase):
    """Прогін 26.12 (#7448): «блуза з шовку» була штучним шовком — модель запису взяла волокно з назви «Блуза шовкова»."""

    def _каталог(self, склад, параметри=None, доповнення=""):
        запис = {"редакція": 5, "рядки": f"place {місце_слота('верх')}\nkind blouse | composition {склад} | thickness thin",
                 "доповнення": доповнення}
        рядок, = вкласти([{"id": "ж-1", "слот": "верх"}], {"ж-1": запис},
                         [{"id": "ж-1", "назва": "Блуза шовкова", "параметри": параметри or {}}])
        self.assertEqual(вкласти([рядок]), [рядок])
        return зі_збереженого(рядок["запис"])

    def _звірити(self, річ, волокно):
        умови = {"composition": [волокно]}
        return умови_речі.звірити(річ, умови), умови_речі.порушує(річ, "річ", умови)

    def test_без_складу_крамниці_шовк_лише_назва(self):
        річ, знак = self._каталог("shell: silk"), умови_речі.Збіг
        self.assertEqual((_волокна(річ), річ.крамниця.названо), ([], ("silk",)))
        self.assertIn("kind blouse | composition not stated | thickness thin", річ.рядки)
        self.assertEqual(рядок_запису.слова_крамниці(річ.крамниця), ["only called silk, composition not stated"])
        self.assertEqual(self._звірити(річ, "silk"), (знак.НЕ_ЗНАЄМО, знак.ТАК))
        self.assertEqual(self._звірити(річ, "polyester"), (знак.НЕ_ЗНАЄМО, знак.НЕ_ЗНАЄМО))

    def test_решта_частин_лишається(self):
        річ = self._каталог("front: silk; back: viscose; lining: polyester")
        self.assertEqual((_волокна(річ), річ.крамниця.названо), ([("lining", "polyester", None)], ("silk", "viscose")))
        self.assertIn("composition lining: polyester |", річ.рядки)

    def test_оздоба_не_стає_верхом(self):
        річ, знак = self._каталог("shell: silk; lace: polyester"), умови_речі.Збіг
        self.assertEqual((_волокна(річ), річ.крамниця.названо), ([("trim", "polyester", None)], ("silk",)))
        self.assertEqual(self._звірити(річ, "polyester"), (знак.НЕ_ЗНАЄМО, знак.НЕ_ЗНАЄМО))

    def test_склад_який_крамниця_дала_лишається(self):
        шовк = [("shell", "silk", None)]
        for склад, параметри, волокна in (
                ("shell: silk 100", {}, [("shell", "silk", 100)]), ("shell: silk", {"~Матеріал": "Шовк"}, шовк),
                ("shell: silk", {"склад": "шовк/трикотаж"}, шовк),
                ("shell: wool, polyester", {"склад": "вовна/поліестр, тенсел"}, [("shell", "wool", None), ("shell", "polyester", None)])):
            with self.subTest(склад=склад, параметри=параметри):
                річ = self._каталог(склад, параметри)
                self.assertEqual((_волокна(річ), річ.крамниця.названо), (волокна, ()))

    def test_назва_тканини_в_параметрі_не_волокно(self):
        self.assertEqual(self._каталог("shell: cotton", {"склад": "Кулір"}).крамниця.названо, ("cotton",))
        self.assertEqual(сказані_волокна({"параметри": {"склад": "Кулір", "~Підкладка": "віскоза"}}), ())

    def test_штучний_шовк_не_зветься_шовком(self):
        річ = self._каталог("shell: silk", {"склад": "Штучний шовк"})
        self.assertEqual((_волокна(річ), річ.крамниця.названо), ([], ()))
        self.assertIn("composition not stated", річ.рядки)

    def test_склад_її_речі_каже_вона(self):
        self.assertEqual(_волокна(_річ("shell: silk")), [("shell", "silk", None)])


if __name__ == "__main__":
    unittest.main()


class ОписКрамниці(unittest.TestCase):
    def _запит(self, опис, місце="сумка", склад="shell: linen", параметри=None):
        from ядро.пошук_покупки import рядок_речі

        ід = "ж53-87315b11f13621265e31"
        запис = {"редакція": 5, "рядки": f"place {місце_слота(місце)}\ncomposition {склад}"}
        офер = {"id": ід, "текст_картки": опис, "параметри": параметри or {}}
        рядок, = вкласти([{"id": ід, "слот": місце}], {ід: запис}, [офер])
        річ = зі_збереженого(рядок["запис"])
        return рядок_речі(річ, рядок=рядок), рядок_запису.слова_крамниці(річ.крамниця)

    def test_рита(self):
        опис = "Сумка виготовлена із натурального льону. Ідеальне поєднується із лляними картузами нашого бренду. Розмір: 40х30х10 см"
        for склад in ("shell: linen", "not stated"):
            запит, слова = self._запит(опис, склад=склад)
            self.assertIn("linen", str(запит["composition"]))
            self.assertNotIn("only called", str(запит))
            self.assertEqual(запит["shop_dimensions"], "40×30×10 cm")
            self.assertIn("40×30×10 cm", str(слова))

    def test_інші_місця(self):
        прикраса, _ = self._запит("Виготовлені зі срібла 925 проби , у двох покриттях: позолота, родій.", "сережки", "not stated")
        self.assertEqual(прикраса["shop_material"], "срібла 925 проби")
        for місце in ("взуття", "верх", "низ"):
            запит, _ = self._запит("Матеріал: натуральна шкіра. Габарити 12,5 x 8 мм", місце, "not stated")
            self.assertEqual(запит["shop_material"], "натуральна шкіра")
            self.assertEqual(запит["shop_dimensions"], "12.5×8 mm")
        запит, _ = self._запит("Склад: 70% бавовна, 30% льон.", "верх", "not stated")
        self.assertIn("70", str(запит["composition"]))
        self.assertIn("linen", str(запит["composition"]))

    def test_не_додумати(self):
        джинси, _ = self._запит("Розмір: S, M, L, XL, XXL Склад: 100% котон", "низ", параметри={"~Розміри": "5 × 5 × 5 см"})
        self.assertNotIn("shop_dimensions", джинси)
        for опис in ("Підкладка виготовлена з льону. Розмір коробки: 30х40 см", "Поєднуйте з сорочкою з льону.",
                     "Матеріал підкладки: льон. Розмір: 3х4", "Габарити: 3x4 см або 5x6 см"):
            запит, _ = self._запит(опис)
            self.assertIn("only called", str(запит["composition"]))
            self.assertNotIn("shop_dimensions", запит)

    def test_окремі_осі_та_матеріал_рюкзака(self):
        шопер, _ = self._запит("", параметри={"~висота": "28", "~ширина": "39", "~глибина": "10", "~ручка": "77"})
        self.assertEqual(шопер["shop_dimensions"], "height 28, width 39, depth 10 (units not stated)")
        рюкзак, _ = self._запит("Матеріал рюкзака - натуральна шкіра, яка дозволить рюкзаку прослужити довгий час.")
        self.assertEqual(рюкзак["shop_material"], "натуральна шкіра")
        хибне, _ = self._запит("Матеріал рюкзака - натуральна шкіра.", параметри={"~матеріал": "штучна шкіра"})
        self.assertNotIn("shop_material", хибне)

    def test_уточнення_з_опису_діє_і_в_пошуку(self):
        from ядро import умови_речі, пошук_покупки, факти_речі, річ
        for місце, деталі, опис in (
                ("верх", "d pocket at hips, up close: two slim welt pockets, one on each front",
                 "Піджак застібається на ґудзики і не має кишень."),
                ("верх", "material fine jersey; where outside", "Щільний трикотаж добре тримає форму та не просвічується.")):
            запис = {"редакція": 6, "рядки": f"place {місце_слота(місце)}\n{деталі}"}
            рядок, = вкласти([{"id": "р", "слот": місце}], {"р": запис}, [{"id": "р", "опис": опис}])
            виріб = річ.читати(рядок)
            запит = пошук_покупки.рядок_речі(виріб.запис, рядок=рядок, зблизька=True)
            if "pocket" in деталі:
                self.assertNotIn("d pocket", запит["record"])
                self.assertFalse(запит["shop_pockets"])
                self.assertNotEqual(умови_речі.звірити(виріб.запис, {"details.what": ["pocket"]}).name, "ТАК")
            else:
                self.assertNotIn("fine jersey", запит["record"])
                self.assertEqual(факти_речі.для_картки(виріб, погода=True)[0]["material"], "щільний трикотаж")

    def test_різні_речі_та_суперечності(self):
        for опис in ("Пальто поверх светрів, жакетів чи щільного трикотажу.",
                     "Штани мають гладкий передній бік без кишень.", "Гладкий перед без кишень."):
            дані, _ = self._запит(опис, "верх")
            self.assertNotIn("shop_pockets", дані)
            self.assertNotIn("shop_material", дані)
        дані, _ = self._запит("Піджак не має кишень.", "верх", параметри={"~кишені": "накладні"})
        self.assertNotIn("shop_pockets", дані)
        дані, _ = self._запит("Розмір: 10×15×18 см", параметри={"~висота": "28", "~ширина": "39", "~глибина": "10"})
        self.assertNotIn("shop_dimensions", дані)
        дані, _ = self._запит("", параметри={"~висота, см": "28", "~ширина": "i 39 cм"})
        self.assertEqual(дані["shop_dimensions"], "height 28 cm, width 39 cm")

    def test_розмірність_в_описі(self):
        запит, _ = self._запит("Маломірить на 0,5 розміру; в зоні підйому ремінець забезпечує щільну фіксацію.",
                              "взуття", "not stated")
        self.assertIn("runs small by 0.5", запит["shop_fit"])
        for опис in ("Деякі — маломірять або повномірять", "Не маломірить", "Маломірить або великомірить"):
            self.assertNotIn("shop_fit", self._запит(опис, "взуття", "not stated")[0])
