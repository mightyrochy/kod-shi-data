"""`склад` — слова крамниці чи жінки, переказані моделлю: волокна й частки стають даними крамниці (#6473)."""
import unittest

from параметри_складу import не_волокна
from читання_запису import зі_збереженого
from ядро import питання_речі as таблиця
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


if __name__ == "__main__":
    unittest.main()
