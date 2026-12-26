"""Рядок кандидата за новою таблицею: запис моделі стисло, але відновно до знака, без окремих колонок тепла, рівня й
стилю."""
import unittest
from dataclasses import replace

import стислий_запис
from стислий_запис import розгорнути, стиснути
from читання_запису import прочитати

from ядро import запит, пул, рядок_запису
from ядро import питання_речі as таблиця
from ядро.поняття import НЕВІДОМО
from ядро.річ_таблиці import НЕ_ПИТАЛИ, СПИСКИ, Волокно, Крамниця
from ядро.тести.записи_проб import речі_проб, річ_запису

_КАНДИДАТ = {"за": None}


def _за_легендою(текст, доповнення=""):
    """Рядок так, як його читає стилістка: чого в речі нема — те звичне, що назвала легенда. Відповіді доповнення стоять
    у кінці рядка; кожна — про свою річ."""
    рядки = текст.removesuffix(доповнення)
    (цілого, речі), (ще, ще_речі) = map(стислий_запис._за_речами, (рядки, доповнення))
    вихід = []
    for номер, (знак, річ) in {0: ("", цілого), **речі}.items():
        сказане = стислий_запис._відповіді([*річ, *(ще_речі.get(номер, ("", ()))[1] if номер else ще)])
        місця = стислий_запис._місця(сказане)
        for р in річ:
            п = next((в for в in р.split(" | ") if в.startswith("presence")), None)
            вихід.append(р if п is None or any("eye goes to" in в for в in сказане) else р.replace(п, f"{п}; eye goes to whole item"))
        вихід.insert(len(вихід) - len(річ), знак)
        вихід.append(" | ".join(
            f"{п} {в}" for п, в in рядок_запису._ЧАСТЕ.items() if not any(в.startswith(п) for в in сказане)
            and (not номер if п == "photos show" else місця & set(таблиця.ПИТАННЯ[п]["місця"]) - {"set"})))
    return "\n".join(filter(None, вихід))


def _інші_відповіді(було, стало):
    """Питання, на які запис відповідає, а рядок за легендою каже інше або нічого."""
    for ціле, рядок in zip((було, *було.речі), (стало, *стало.речі), strict=True):
        for ключ, опис in таблиця.ВІДПОВІДІ.items():
            if опис["питання"] in СПИСКИ or (в := ціле[ключ]).стан == НЕ_ПИТАЛИ:
                continue
            нове = рядок[ключ]
            мовчазне = нове.стан == НЕ_ПИТАЛИ and в.слова == (опис.get("звичне"),)
            if (в.знаємо, в.слова, в.своє) != (нове.знаємо, нове.слова, нове.своє) and not мовчазне:
                yield ключ
        for питання in СПИСКИ:
            частини = [к for к, о in таблиця.ВІДПОВІДІ.items() if о["питання"] == питання]
            if any([[р[к.partition(".")[2]].слова for к in частини if "." in к] for р in річ.списки.get(питання, ())]
                   != [[р[к.partition(".")[2]].слова for к in частини if "." in к]
                       for р in ціле.списки.get(питання, ())] for річ in (рядок,)):
                yield питання


class РядокЗапису(unittest.TestCase):
    def test_кожна_відповідь_проб_читається_з_рядка_такою_як_у_записі(self):
        речі = речі_проб()
        # Білизна й інше поза місцями добору рядком кандидата не стають.
        кандидати = {ід: р for ід, р in речі.items() if р.слот in пул.СЛОТИ}
        інші, повні, було, стало = [], [], 0, 0
        for ід, р in кандидати.items():
            рядок = запит._рядок(1, р, _КАНДИДАТ)
            ще = р.запис.доповнення
            прочитане = _за_легендою(розгорнути(рядок["record"], рядок["kind"]), ще)
            інші += ((ід, *_інші_відповіді(р.запис, прочитати(прочитане, р.запис.редакція, доповнення=ще))),)
            if рядок["record"].startswith("\n"):
                повні.append(ід)
            було += len(рядок_запису.опис(р.запис))
            стало += len(рядок["record"])
        self.assertEqual([і for і in інші if len(і) > 1], [])
        self.assertEqual(повні, [])
        self.assertGreater(len(кандидати), 300)
        self.assertLess(стало, було * 0.88)

    def test_стислий_рядок_не_повторює_місця_й_пише_коротко(self):
        запис = ("d pocket at bust, at once: two pockets | see more\nc base, main, black, black, very dark, -, warm: jet"
                 "\nplace outer layer | kind coat | hem knee\nwarms slightly")
        стисле = стиснути(запис, "outerwear")
        self.assertEqual(стисле, "d pocket@bust,2:two pockets | see more¦c base, main, black, =, very dark, -, warm: jet"
                                 "¦|kind coat|hem knee¦warms slightly")
        self.assertEqual(розгорнути(стисле, "outerwear"), запис)
        for запис, вид in (("place dress", "dress"), ("place top | kind shirt\nplace bottom | kind jeans", "set")):
            self.assertEqual(розгорнути(стиснути(запис, вид), вид), запис)

    def test_знаки_стиснення_в_самому_записі_не_ламають_відновлення(self):
        for запис in ("more: a ¦ sign", "d logo at back, main: a @ sign\nkind top", "d logo@back, main: a logo",
                      "d other: a@b at front, main: a tag", "place top|kind top", "|kind top",
                      "c base, main, black, =, dark, -, warm: black", "d x at y, main: ends ,2: here"):
            with self.subTest(запис=запис):
                self.assertEqual(розгорнути(стиснути(запис, "top"), "top"), запис)

    def test_невідоме_в_колонках_порожньою_клітинкою(self):
        річ = replace(річ_запису("place dress | kind dress"), запис=None, ціна=НЕВІДОМО)
        рядок = запит._рядок(1, річ, _КАНДИДАТ)
        колонки = ("price", "record", "scheme_colour", "palette_colour", "shop")
        self.assertEqual({к: рядок[к] for к in колонки}, dict.fromkeys(колонки, ""))
        self.assertEqual(запит._рядок(1, replace(річ, ціна=1850.0), _КАНДИДАТ)["price"], 1850)
        ключі = запит._ключі_пулу(запит._КОЛОНКИ)
        for колонка in (*колонки, "notes"):
            self.assertIn("empty", ключі[колонка], колонка)

    def test_відповідь_на_повторне_питання_теж_видно(self):
        річ = replace(річ_запису("place dress | kind dress"),
                      запис=прочитати("place dress | kind dress", 1, доповнення="warms slightly"))
        self.assertEqual(запит._рядок(7, річ, _КАНДИДАТ)["record"], "|kind dress¦back ?|adds width ?¦warms slightly")

    def test_звичного_рядок_не_повторює_а_без_відповіді_каже_знак_питання(self):
        запис = прочитати(
            "photos show this item\nplace set | kind matching set | presence strength lead; eye goes to whole item\n+\n"
            "place outer layer | kind blazer | back ? | metal gold | pattern none | logo none | season any\n"
            "closure front does not open | skin shown none | adds width nowhere | material tweed; where outside\n+\n"
            "place bottom | kind skirt | metal none | pattern check; name tartan | season any / winter | waistline none\n"
            "character ordinary | skin shown none | adds width hips", 6, доповнення="+1\nmetal none")
        self.assertEqual(рядок_запису.коротко(запис), (
            "place set | kind matching set | presence strength lead\n+\n"
            "place outer layer | kind blazer | back ? | metal gold\nclosure front does not open | material tweed\n+\n"
            "place bottom | kind skirt | pattern check; name tartan | season any / winter | waistline none\n"
            "character ordinary | adds width hips\n+1\nmetal none"))

    def test_доповнення_однієї_речі_комплекту_не_відповідає_за_іншу(self):
        """Рецензія #7444: «+1 metal silver» знімало «metal ?» з другої речі, і стилістка читала «металу нема»."""
        річ = "\n+\nplace {} | kind {} | back closed | skin shown none | adds width nowhere | pattern none | season any"
        запис = "place set | kind matching set | metal gold" + річ.format("top", "vest") + річ.format("bottom", "skirt")
        коротко = рядок_запису.коротко(прочитати(запис, 6, доповнення="+ 1\nmetal silver"))
        цілого, перша, друга, доповнення = коротко.split("\n+")
        self.assertIn("metal gold", цілого)
        self.assertNotIn("metal", перша)
        self.assertIn("metal ?", друга)
        self.assertEqual(доповнення, " 1\nmetal silver")

    def test_легенда_каже_про_які_речі_питання(self):
        """#6704: мовчання про спину й відкриту шкіру босоніжок читалось як «закрито»."""
        легенда = рядок_запису.легенда()
        for питання, місця in ((("skin shown",), таблиця.ПИТАННЯ["skin shown"]["місця"]),
                               (("collar type", "closure front"), таблиця.ПИТАННЯ["closure"]["місця"])):
            self.assertIn(f"{', '.join(питання)} — {', '.join(місця)}", легенда)
        перелік = легенда.partition("asked only about some items: ")[2].partition(". About any other")[0]
        названі = {п for гурт in перелік.split("; ") for п in гурт.partition(" — ")[0].split(", ")}
        for питання in рядок_запису._ЧАСТЕ:
            про_всі = "watch" in таблиця.ПИТАННЯ.get(питання, {"місця": ["watch"]})["місця"]
            self.assertEqual(питання in названі, not про_всі, питання)

    def test_слова_крамниці_з_точних_даних(self):
        крамниця = Крамниця(склад=(Волокно("shell", "wool", 80), Волокно("shell", "polyester", 20),
                                   Волокно("lining", "viscose")),
                            наповнювач="none", підкладка="full", сезон=("winter",), водостійкість="not_protected",
                            підбор_до_см=4, підошва=("rubber",), ден=40)
        річ = річ_запису("place dress | kind dress", дані_крамниці=крамниця)
        self.assertEqual(запит._рядок(1, річ, _КАНДИДАТ)["shop"],
                         "80% wool, 20% polyester; lining: viscose; fully lined; rubber sole; season winter; "
                         "no insulation; not protected from water; heel up to 4 cm; 40 den")

    def test_другу_тканину_верху_названо_окремо(self):
        склад = (Волокно("shell", "cotton", 100), Волокно("shell", "polyester", 100))
        self.assertEqual(рядок_запису.слова_крамниці(Крамниця(склад=склад)),
                         ["100% cotton", "other fabric: 100% polyester"])
        self.assertEqual(рядок_запису.слова_крамниці(Крамниця()), [])

    def test_ключ_пояснює_шкали_й_звичне(self):
        ключ = запит._ключі_пулу(запит._КОЛОНКИ)["record"]
        self.assertIn("dressiness: home < everyday < neat < smart < formal < evening < ceremonial", ключ)
        self.assertIn("see-through — no", ключ)
        self.assertIn("collar type — none", ключ)
        self.assertIn("pattern — none", ключ)
        self.assertNotIn("character — ", ключ)
        self.assertNotIn("waistline — ", ключ)
        self.assertNotIn("shoulder — ", ключ)  # у нинішній редакції пропуск уже не звичне


if __name__ == "__main__":
    unittest.main()
