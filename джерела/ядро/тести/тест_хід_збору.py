"""#7847. Події справжньої руки видно тільки показові."""
import json
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from ядро import протокол, руки
from ядро.тести.тест_н2 import _запис
from ядро.тести import обвязка
from ядро.тести.тест_н3 import _складач, _турнірний_каталог


class ХідЗбору(TestCase):
    def test_показ_дістає_лише_готове_і_не_міняє_запитів(self):
        каталог = _турнірний_каталог()
        вхід = обвязка.вхід_с5(каталог=каталог)

        def прогін(показ):
            в = json.loads(протокол.виклик({"дія": "почати", "показ": показ, "вхід": вхід}))
            кінець, журнал = обвязка.довезти(протокол, в, _складач)
            if показ:
                збір = next(з for з in журнал["запити"] if з["вид"] == "складання" and з["рука"] == 1)
                рядки = json.loads(збір["модель"]["messages"][0]["content"])["pool"]["rows"]
                подія = next(п for х in журнал["відповіді"] for п in х.get("хід_збору", []) if "розглядає" in п)
                self.assertEqual(подія["розглядає"], len(рядки))
            return (кінець["картки"], [з["модель"] for з in журнал["запити"]],
                    [п for х in журнал["відповіді"] for п in х.get("хід_збору", [])])

        було, запити, порожньо = прогін(False)
        стало, нові, події = прогін(True)
        self.assertEqual((стало, нові, порожньо), (було, запити, []))
        self.assertEqual([п["крок"] for п in події], ["відсів", "начерки", "вибір"])
        self.assertEqual(події[0]["каталог"], len(каталог))
        self.assertEqual(len(події[1]["образи"]), 1)
        self.assertTrue(події[2]["образ"]["речі"])
        self.assertTrue(all(р["слот"] for о in події[1]["образи"] for р in о["речі"]))

    def test_причина_саме_для_цієї_погоди(self):
        верх = SimpleNamespace(слот="верх")
        with patch.object(руки.придатність, "смуги_запису", return_value={"warmth": ("cool", "mild")}):
            for погода, очікую in [("deep_frost", {"тепло": "cold"}), ("hot", {"тепло": "hot"}), (None, {})]:
                self.assertEqual(руки._погода_прикладу(верх, "K-WEA-04", "warmth_off_temperature",
                                                       SimpleNamespace(погода=погода)), очікую)
        for опади, замша in [("snow", True), ("rain", False)]:
            with patch("ядро.правила_речі.основа.замшева", return_value=замша):
                self.assertEqual(руки._погода_прикладу(верх, "K-WEA-08", "pile_on_wet_road",
                                                       SimpleNamespace(опади=опади)),
                                 {"опади": опади, "замша": замша})

    def test_приклади_за_жеребом(self):
        рядки = {str(і): _запис(str(і), "верх" if і < 30 else "низ", фото=[f"https://example.org/{і}"])
                 for і in range(60)}
        відкинуто = [{"ід": ід, "межа": "її_розмір", "причина": "not_in_her_size" if int(ід) < 30 else "size_now_out"}
                     for ід in рядки]
        відкинуто.extend({"ід": "1", "межа": м, "причина": м} for м in ("K-WEA-04-M", "K-OCC-01-M"))

        def показ(сід):
            return руки._приклади_відсіву(рядки, відкинуто, сід)

        self.assertEqual(показ(7), показ(7))
        self.assertNotEqual(показ(7), показ(19))
        self.assertEqual([р["причина"] for р in показ(7)], ["not_in_her_size", "size_now_out"] * 20)
        self.assertEqual(len({р["ід"] for р in показ(7)}), 40)
        self.assertTrue(all(р["фото"] for р in показ(7)))

    def test_повтори_та_речі_без_фото_не_займають_чергу(self):
        рядки = {"а": _запис("а", "верх", фото=["https://example.org/a"]),
                 "б": _запис("б", "низ", фото=[])}
        відкинуто = [{"ід": ід, "межа": причина, "причина": причина}
                     for ід in ("а", "б", "в") for причина in ("K-OCC-01", "K-WEA-04")]
        приклад, = руки._приклади_відсіву(рядки, відкинуто, 7)
        self.assertEqual((приклад["ід"], приклад["фото"]), ("а", "https://example.org/a"))

    def test_для_голосу_всі_речі_й_вид_без_назви_крамниці(self):
        from ядро.тести.тест_н2 import _таблиця

        рядки = {str(і): dict(_запис(str(і), "сукня", запис=_таблиця("place dress | kind dress")),
                              назва="Товар крамниці") for і in range(47)}
        відкинуто = [{"ід": ід, "межа": "її_розмір", "причина": "not_in_her_size"} for ід in рядки]
        відкинуто.extend([відкинуто[0], dict(відкинуто[0], ід="інший"), dict(відкинуто[0], межа="купівля")])
        self.assertEqual(руки._причини_відсіву(рядки, відкинуто), [
            {"межа": "її_розмір", "причина": "not_in_her_size", "кількість": 47, "приклад": "сукня"}])
