"""Товар із кількома кольорами в одній галереї: справжні відповіді моделі → річ кожного кольору (#6473)."""
import json
import unittest
from pathlib import Path

import запит_запису
from запит_запису import Річ, записати
from читання_запису import зі_збереженого, накласти
from читання_товару import НЕ_РОЗРІЗНИТИ, НЕМА, Є, за_кольорами

ТОВАРИ = json.loads((Path(__file__).parent / "фікстури/товари_з_кольорами.json").read_text(encoding="utf-8"))
ФОТО = {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": ""}}
СПІЛЬНЕ = "place bottom | kind skirt\nother photos none"


def товар(номер, котре=0):
    т = ТОВАРИ[номер]
    return за_кольорами({"редакція": 3, "рядки": т["відповіді"][котре]}, т["кольори"], т["фото"])


def розкладка(рядки, кольори, скільки, **ще):
    return за_кольорами({"редакція": 3, "рядки": рядки, **ще}, кольори, скільки)


class ЗаКольорами(unittest.TestCase):
    def test_колір_дістає_спільне_і_своє(self):
        спідниця = товар("8", 1)
        сірий, леопард = (зі_збереженого(спідниця.кольори[с].запис) for с in ("Сірий", "Леопард"))
        self.assertEqual(сірий.номери_фото, (1, 5, 13))
        self.assertEqual(леопард.номери_фото, (4, 12, 19))
        self.assertEqual(сірий["kind"].слова, леопард["kind"].слова)
        self.assertEqual([len(р.рисунки) for р in (сірий, леопард)], [1, 1])
        self.assertNotEqual(сірий.рисунки, леопард.рисунки)
        self.assertEqual((len(спідниця.чужі), спідниця.вади), (17, ()))

    def test_деталь_кольору_лишається_в_нього(self):
        майка = товар("14", 1)
        смужка, чорна = (зі_збереженого(к.запис) for к in майка.кольори.values())
        self.assertEqual(len(чорна.деталі), len(смужка.деталі) + 1)
        self.assertEqual((смужка["metal"].слова, чорна["metal"].слова), ((), ("silver", "dark")))

    def test_те_саме_слово_двічі_один_колір(self):
        фото = {к.номери for к in товар("18", 1).кольори.values()}
        self.assertEqual(len(фото), 2)
        самі = розкладка(f"{СПІЛЬНЕ}\n~ Синій\nphotos 1 / 2\n~ синій \nphotos ?", ("Синій", "синій"), 2)
        self.assertEqual([к.номери for к in самі.кольори.values()], [(1, 2)] * 2)
        self.assertEqual(самі.вади, ())

    def test_не_розрізнила_і_нема_окремі_стани(self):
        різні = розкладка(f"{СПІЛЬНЕ}\n~ Синій\nphotos ?\n~ Волошка\nphotos ?\n~ Білий\nphotos none\n~ Чорний\nphotos 1",
                          ("Синій", "Волошка", "Білий", "Чорний"), 2)
        self.assertEqual([к.стан for к in різні.кольори.values()], [НЕ_РОЗРІЗНИТИ, НЕ_РОЗРІЗНИТИ, НЕМА, Є])
        self.assertIsNone(різні.кольори["Білий"].запис)
        self.assertEqual(різні.вади, ())

    def test_чужі_фото_речі_не_дають(self):
        чужа = товар("21")
        self.assertEqual({к.стан for к in чужа.кольори.values()}, {НЕМА})
        self.assertEqual((len(чужа.чужі), чужа.вади), (ТОВАРИ["21"]["фото"], ()))

    def test_номери_фото_звичайної_речі(self):
        річ = зі_збереженого({"редакція": 3, "рядки": ТОВАРИ["461"]["відповіді"][0]})
        self.assertEqual((річ["photos show"].слова, річ.номери_фото), (("this item",), (2, 3, 4, 5, 6, 7, 8)))


class Розкладка(unittest.TestCase):
    def test_номер_у_двох_місцях_і_ніде(self):
        вади = розкладка(f"{СПІЛЬНЕ}\n~ Синій\nphotos 1 / 2\n~ Білий\nphotos 2 / 9", ("Синій", "Білий", "Чорний"), 3).вади
        self.assertEqual(вади, ("the colour «Чорний» is missing", "photos 9 are not in the gallery", "photos 2 stand in two places",
                                "photos 3 are neither under a colour nor in `other photos`"))

    def test_два_слова_про_той_самий_колір(self):
        self.assertEqual(товар("12", 1).вади, ())

    def test_повторна_відповідь_виправляє_розкладку(self):
        рядки = f"{СПІЛЬНЕ}\n~ Синій\nphotos 1 / 2\npresence strength noticeable\n~ Білий\nphotos 2"
        стало = розкладка(рядки, ("Синій", "Білий"), 2, доповнення="dressiness everyday\n~ Синій\nphotos 1")
        self.assertEqual([к.номери for к in стало.кольори.values()], [(1,), (2,)])
        синій = зі_збереженого(стало.кольори["Синій"].запис)
        self.assertEqual((синій["dressiness"].слова, синій["presence.strength"].слова), (("everyday",), ("noticeable",)))


class Накласти(unittest.TestCase):
    def test_частина_відповіді_заступає_лише_себе(self):
        self.assertEqual(накласти("dressiness everyday | presence strength noticeable; eye goes to back", "presence strength lead"),
                         "dressiness everyday | presence eye goes to back\npresence strength lead")

    def test_річ_комплекту_міняється_окремо(self):
        self.assertEqual(накласти("place set\n+ 1\nmetal none\n+ 2\nmetal none", "+ 2\nmetal silver"),
                         "place set\n+ 1\nmetal none\n+ 2\nmetal silver")


class ЗапитТовару(unittest.TestCase):
    ТОВАР = Річ("7", "Спідниця", (ФОТО, ФОТО), кольори=("Синій", "Білий"))

    def test_питаємо_раз_про_спільне_і_про_свій_колір(self):
        виклики = []

        def модель(_, блоки):
            виклики.append("\n".join(б["text"] for б in блоки if б["type"] == "text"))
            if len(виклики) > 1:
                return "= 7\n~ Білий\nphotos 2"
            return f"= 7\n{СПІЛЬНЕ}\n~ Синій\nphotos 1\nmetal вигаданий\n~ Білий\nphotos none"

        записи = записати([self.ТОВАР], модель)
        self.assertIn('Colours of the product: ["Синій", "Білий"]', виклики[0])
        self.assertIn("Product 7, photo 2:", виклики[0])
        self.assertIn("photos 2 are neither", виклики[1])
        self.assertEqual(виклики[1].count("`dressiness` — no answer"), 1)
        self.assertEqual(за_кольорами(записи["7"], self.ТОВАР.кольори, 2).кольори["Білий"].номери, (2,))

    def test_чогобракує_одному_кольору(self):
        запис = {"редакція": 3, "рядки": f"{СПІЛЬНЕ}\n~ Синій\nphotos 1\nmetal вигаданий\n~ Білий\nphotos 2\nmetal none"}
        self.assertIn("colour «Синій»: `metal` — the word «вигаданий» is not in the list", запит_запису.бракує(self.ТОВАР, запис))

    def test_номер_якого_в_речі_нема(self):
        запис = {"редакція": 3, "рядки": "photos show this item; numbers 2 / 5"}
        self.assertIn("this item has no photo 5", запит_запису.бракує(Річ("1", "Мюлі", (ФОТО, ФОТО)), запис))


if __name__ == "__main__":
    unittest.main()
