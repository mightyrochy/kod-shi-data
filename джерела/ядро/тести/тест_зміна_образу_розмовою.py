"""Розмова над готовим образом (#5651): кілька змін за одне прохання, річ за її словами — з усього каталогу, саме та річ,
яку вона показала, і «додай», що нічого не знімає. Модель сюди не дивиться: її відповідь тут — номер кандидата."""
import json
import unittest
from dataclasses import replace
from types import SimpleNamespace
from unittest import mock

import conversation_tools
from запис_покупки import Знайдена
from ядро import (зміна_образу, картка, пошук_покупки, протокол, пул, річ_гардероба, розбір, руки, ситуація,
                  інструменти_розмови)
from ядро.поняття import Ситуація
from ядро.річ import читати
from ядро.річ_таблиці import Волокно, Крамниця
from ядро.тести.записи_проб import ЗВИЧАЙНІ, барва, збережений, звичайна
from ядро.тести.тест_вимоги_дня import _рядок
from ядро.тести.тест_н2 import _відповідь
from ядро.тести.тест_склад_вимог import _номери

МОДЕЛЬ = {"вікно": 100_000, "джерело_вікна": "model_docs", "вихід": 4_000, "мова_картки": "uk"}


def _річ(ід, слот, вид, колір=None, ціна=1000, далі=""):
    return {**_рядок(ід, слот, вид), "ціна": ціна,
            "запис": збережений(ЗВИЧАЙНІ[вид] + ("\n" + барва(колір) if колір else "") + далі)}


КАТАЛОГ = [_річ("dress-1", "сукня", "dress"), _річ("trousers-1", "низ", "trousers", "black", 2000), _річ("jeans-1", "низ", "jeans", "moderate_blue"),
           _річ("trousers-2", "низ", "trousers", "vivid_red"), _річ("blouse-1", "верх", "blouse", "white"),
           _річ("blouse-2", "верх", "blouse", "black", 500), _річ("shoes-1", "взуття", "shoes"),
           _річ("boots-1", "взуття", "boots"), _річ("coat-1", "верхній_шар", "coat", далі="\nmaterial wool coating; where outside"),
           _річ("bag-1", "сумка", "bag", далі="\nmaterial leather; where outside\norigin leather natural")]


class ЗмінаОбразуРозмовою(unittest.TestCase):
    def _образ(self, *речі):
        добір = пул.зібрати(Ситуація(1), 1, 37, КАТАЛОГ)
        номери = _номери(добір)
        образ, = розбір.прочитати(_відповідь(outfits=[{"id": "o1", "items": [номери[ід] for ід in речі]}]), "складання", добір)
        return образ

    def _змінити(self, образ, прибрати, день=None, **ключі):
        """(ід речей образу чи `Збій`, вибори моделі) після змін: у кожному виборі модель бере першого кандидата."""
        вибори, стало = [], []
        складено, картка.зібрати = картка.зібрати, lambda образ, *а, **к: стало.append(образ) or складено(образ, *а, **к)
        try:
            хід = руки.заміна(образ, день or Ситуація(1), 37, КАТАЛОГ, {}, МОДЕЛЬ, [], прибрати, (), слова="її слова", **ключі)
            відп = None
            while True:
                запит = хід.send(відп)
                if запит.вид != "заміна":
                    return {р["ід"] for р in стало[-1].речі}, вибори
                вибори.append(json.loads(запит.модель["messages"][0]["content"]))
                відп = {"текст": json.dumps({"item": запит.номери[0]})}
        except StopIteration as кінець:
            return кінець.value.збій, вибори
        finally:
            картка.зібрати = складено

    def test_одне_прохання_міняє_всі_названі_речі(self):
        образ = self._образ("trousers-1", "blouse-1", "shoes-1", "bag-1")
        стало, _ = self._змінити(образ, "blouse-1", нове={"record": {"colours.family": ["black"]}},
                                 ще=({"прибрати": "bag-1", "зняти": True},))
        self.assertEqual(стало, {"trousers-1", "blouse-2", "shoes-1"})

    def test_зміна_що_не_вийшла_решти_не_спиняє(self):
        образ = self._образ("trousers-1", "blouse-1", "shoes-1", "bag-1")
        стало, _ = self._змінити(образ, "shoes-1", зняти=True, ще=({"прибрати": "bag-1", "зняти": True},))
        self.assertEqual(стало, {"trousers-1", "blouse-1", "shoes-1"}, "без взуття образ не стоїть, а сумку знято")

    def test_зняте_разом_зі_старою_вдруге_не_шукають(self):
        """«Сукню замість штанів»: верх іде разом зі штанами, і прохання зняти його вже виконано."""
        образ = self._образ("trousers-1", "blouse-1", "shoes-1")
        стало, _ = self._змінити(образ, "trousers-1", слот_нової="сукня", ще=({"прибрати": "blouse-1", "зняти": True},))
        self.assertEqual(стало, {"dress-1", "shoes-1"})

    def test_кандидати_лише_ті_що_вона_назвала(self):
        образ = self._образ("trousers-1", "blouse-1", "shoes-1")
        for нове, чекаємо in (({"record": {"colours.family": ["red"]}}, "trousers-2"), ({"max_price": 1500, "record": {"kind": ["jeans"]}}, "jeans-1")):
            with self.subTest(нове=нове):
                стало, (вибір,) = self._змінити(образ, "trousers-1", нове=нове)
                self.assertEqual((стало, len(вибір["candidates"]["rows"])), ({чекаємо, "blouse-1", "shoes-1"}, 1))

    def test_виключеного_серед_кандидатів_нема(self):
        """«Не червоні» — умова нової речі, а не перелік усіх інших кольорів."""
        образ = self._образ("trousers-1", "blouse-1", "shoes-1")
        стало, (вибір,) = self._змінити(образ, "trousers-1", нове={"without": [{"colours.family": ["red"]}]})
        self.assertEqual((стало, len(вибір["candidates"]["rows"])), ({"jeans-1", "blouse-1", "shoes-1"}, 1))
        опис = {"record": {"place": ["bottom"]}, "without": [{"colours.family": ["black"]}, {"kind": ["jeans"]}]}
        точні, ближчі, лічба = пошук_покупки.знайти(КАТАЛОГ, опис)
        self.assertEqual(([з.рядок["id"] for з in точні], ближчі, лічба["of_kind"]), (["trousers-2"], [], 3))

    def test_частка_виключеного_волокна_теж_виключає(self):
        блуза = читати(КАТАЛОГ[4]).запис
        запис = lambda *ч: replace(блуза, крамниця=Крамниця(склад=tuple(Волокно("shell", в, к) for в, к in ч)))
        без = {"without": [{"composition": ["acrylic"]}]}
        речі = {"a": запис(("wool", 100)), "b": запис(("wool", 70), ("acrylic", 30)), "c": запис()}
        with mock.patch.object(пошук_покупки.річ, "читати", side_effect=lambda р: SimpleNamespace(запис=речі[р["id"]])):
            точні, ближчі, _ = пошук_покупки.знайти([{"id": ід, "слот": "верх"} for ід in речі], без)
        self.assertEqual(([з.рядок["id"] for з in точні], [(з.рядок["id"], з.не_сказано) for з in ближчі]),
                         (["a"], [("c", ("without",))]))

    def test_такої_в_каталозі_нема_кажемо_саме_це(self):
        образ = self._образ("trousers-1", "blouse-1", "shoes-1")
        збій, вибори = self._змінити(образ, "trousers-1", нове={"record": {"colours.family": ["green"]}})
        self.assertEqual((збій.вид, збій.дані, вибори), ("заміни_нема", {"просила_таку": True}, []))

    def test_першою_йде_найближча_до_старої(self):
        """Просить дешевше — решта лишається: з двох дешевших ближчі ті самі чорні штани, а не джинси."""
        стара = читати(КАТАЛОГ[1])
        дешеві = [_річ("trousers-3", "низ", "trousers", "black", 900), _річ("jeans-3", "низ", "jeans", "moderate_blue", 900)]
        черга = зміна_образу.просимі(дешеві, "низ", {"max_price": 1000}, стара, Ситуація(1), {}, (), ()).черга
        self.assertLess(черга["trousers-3"], черга["jeans-3"])

    def test_показану_річ_ставить_код(self):
        образ = self._образ("trousers-1", "blouse-1", "shoes-1")
        for прибрати in ("shoes-1", "blouse-1"):   # місце каже сама річ, а не те, що назвав виклик
            стало, вибори = self._змінити(образ, прибрати, нове={"id": "boots-1"})
            self.assertEqual((стало, вибори), ({"trousers-1", "blouse-1", "boots-1"}, []))

    def test_додай_нічого_не_знімає_а_зайняте_місце_міняє(self):
        образ = self._образ("trousers-1", "blouse-1", "shoes-1")
        self.assertEqual(self._змінити(образ, "blouse-1", до_решти=True, слот_нової="сумка")[0],
                         {"trousers-1", "blouse-1", "shoes-1", "bag-1"})
        self.assertEqual(self._змінити(образ, "blouse-1", до_решти=True, нове={"id": "boots-1"})[0],
                         {"trousers-1", "blouse-1", "boots-1"})

    def test_річ_із_фото_розмови_стає_в_образ(self):
        річ = {"ід": "ф1·1", "фото": "ф1", "кадри": ["ф1"], "назва": "Замшева сумка", "слот": "сумка", "запис": звичайна("bag")}
        день, своя = річ_гардероба.поставити(Ситуація(1), річ_гардероба.з_фото_розмови(річ), None, "постав її")
        self.assertEqual((своя.слот, своя.фото_ід, своя.назва), ("сумка", "ф1", "Замшева сумка"))
        стало, вибори = self._змінити(self._образ("trousers-1", "blouse-1", "shoes-1", "bag-1"), "bag-1", день=день, своя=своя,
                                      день_до=Ситуація(1))
        self.assertEqual((стало, вибори), ({"trousers-1", "blouse-1", "shoes-1", "ф1·1"}, []))

    def test_вхід_із_чужим_словом_чи_двома_діями_не_береться(self):
        for вхід in ({"прибрати": "а", "зняти": True, "додати": True}, {"прибрати": ""},
                     {"прибрати": "а", "нове": {"record": {"colours.family": ["нема такого"]}}}):
            with self.subTest(вхід=вхід), self.assertRaises(ValueError):
                протокол._одна_зміна(вхід)


class ТакаСама(unittest.TestCase):
    def test_новий_колір_не_тягне_старого(self):
        опис = пошук_покупки.схожа(читати(КАТАЛОГ[1]).запис, {"record": {"colours.family": ["red"]}, "max_price": 900})
        self.assertEqual(опис["record"]["colours.family"], ["red"])
        self.assertEqual((опис["record"]["kind"], опис["max_price"]), (["trousers"], 900))
        self.assertNotIn("colours.lightness", опис["record"])


НА_ЕКРАНІ = [{"ід": "0·bag-1", "образ": 1, "слот": "сумка", "назва": "сумка", "річ": "bag-1", "перед_нею": True, "ціна": 1500},
             {"ід": "0·trousers-1", "образ": 1, "слот": "низ", "назва": "штани", "річ": "trousers-1", "перед_нею": True, "ціна": 2000},
             {"ід": "1·coat-1", "образ": 2, "слот": "верхній_шар", "назва": "пальто", "річ": "coat-1", "ціна": 900}]


class ПроОбразУРозмові(unittest.TestCase):
    """Виклик `change_look` крізь хід розмови: що бачить модель і що дістає показ."""

    def _хід(self, *аргументи, слова="постав цю сумку", фото=None, на_екрані=НА_ЕКРАНІ):
        """Хід, де модель по черзі відповідає викликами `change_look` з `аргументи` (далі — останнім)."""
        екран = {"на_екрані": на_екрані, "знайдене": [{"ід": "1", "річ": "jeans-1", "назва": "джинси", "ціна": 1000}]}
        хід = ситуація.хід({"дата": "2026-12-24", "репліки": [{"хто": "вона", "текст": слова, **({"фото": [фото]} if фото else {})}],
                            "ситуація": None, "каталог": КАТАЛОГ, "інструменти": conversation_tools.для_ядра(екран)})
        запити, відп = [], None
        try:
            while True:
                запит = хід.send(відп)
                зміст = запит.модель["messages"][0]["content"]
                запити.append(зміст if isinstance(зміст, str) else "".join(б.get("text", "") for б in зміст))
                арг = аргументи[min(len(запити), len(аргументи)) - 1]
                відп = {"текст": арг if isinstance(арг, str) else json.dumps({
                    "reply": "Добре.", "need": "none", "facts": {}, "app_action": {
                        "intent": "requested", "words": [1], "tool": {"name": "change_look", "args": {"wish": слова, **арг}}}})}
        except StopIteration as кінець:
            return (*кінець.value, запити)

    def test_модель_бачить_ціни_тепло_й_суму_кожного_образу(self):
        *_, запити = self._хід({"item": "0·bag-1"})
        for видно in ('"look_totals"', '3500', '"warms"', '"price"'):
            self.assertIn(видно, запити[0])

    def test_модель_бачить_з_чого_річ_образу_перед_нею(self):
        """Здогад «чоботи промокнуть», «це шкіра?» модель звіряє із записом; про образ, якого зараз не видно, — ні."""
        *_, запити = self._хід({"item": "0·bag-1"})
        речі = {р["id"]: р for р in json.loads(запити[0])["looks_on_screen"]}
        self.assertEqual(речі["0·bag-1"]["made_of"], ["leather natural"])
        self.assertNotIn("made_of", речі["1·coat-1"])
        self.assertIn("made_of (seen in the photos)", запити[0])

    def test_знайдену_річ_показ_дістає_адресою_каталогу(self):
        _, збій, частини, запити = self._хід({"item": "0·trousers-1", "new_item": "1"})
        self.assertEqual((збій, частини["tool"]["річ"]["каталог"], len(запити)), (None, "jeans-1", 1))

    def test_річ_із_фото_спершу_читають(self):
        запис = "place bag | kind bag\nc base, main, brown, brown, dark, muted, warm: коричнева"
        with mock.patch.object(інструменти_розмови, "_прочитати_порцію", side_effect=lambda *_: _дати({1: Знайдена("Замшева сумка", збережений(запис))})):
            день, збій, частини, запити = self._хід({"item": "0·bag-1", "new_item": "ф1"}, фото="ф1")
        річ = частини["tool"]["річ"]["з_фото"]
        self.assertEqual((збій, річ["фото"], річ["слот"], len(запити)), (None, "ф1", "сумка", 1))
        self.assertEqual(день.сказала["речі_з_фото"].значення[0]["ід"], річ["ід"], "вдруге те саме фото не читають")

    def test_нечитне_фото_образу_не_міняє_і_вона_це_знає(self):
        with mock.patch.object(інструменти_розмови, "_прочитати_порцію", side_effect=lambda *_: _дати({})):
            _, _, частини, запити = self._хід({"item": "0·bag-1", "new_item": "ф1"}, "На фото сумки не видно.", фото="ф1")
        self.assertEqual((частини["результат"]["done"], частини["reply"]), (False, "На фото сумки не видно."))
        self.assertIn("no_item_read", запити[1])

    def test_описана_річ_ціни_не_має_і_модель_це_знає(self):
        описані = [{к: в for к, в in р.items() if к != "ціна"} for р in НА_ЕКРАНІ]
        for на_екрані, каже in ((описані, True), (НА_ЕКРАНІ, False)):
            *_, запити = self._хід({"item": "0·bag-1"}, на_екрані=на_екрані)
            self.assertEqual("without price has no shop" in запити[0], каже)

    def test_річ_навколо_якої_складено_образи_заміна_не_чіпає(self):
        """Її джинси тримають образ: «сукню замість джинсів» — нові образи, а не обіцянка замінити."""
        її = [НА_ЕКРАНІ[0], {**НА_ЕКРАНІ[1], "лише": "new_looks"}]
        for арг in ({"item": "0·trousers-1"}, {"item": "0·bag-1", "action": "add", "slot": "bottom"},
                    {"item": "0·bag-1", "also": [{"item": "0·trousers-1", "action": "remove"}]}):
            with self.subTest(арг=арг):
                *_, запити = self._хід(арг, {"item": "0·bag-1"}, на_екрані=її)
                self.assertEqual(len(запити), 2)
                self.assertIn("need is build", запити[1])
        self.assertEqual(len(self._хід({"item": "0·bag-1", "action": "add", "slot": "scarf"}, на_екрані=її)[-1]), 1)

    def test_її_знімну_річ_розмова_знімає_а_не_міняє(self):
        """«Зніми моє пальто» словами робить те саме, що дотик: річ сходить з цього образу; «інше замість нього» — нові."""
        її = [НА_ЕКРАНІ[0], {**НА_ЕКРАНІ[1], "лише": "remove_or_new_looks"}]
        *_, частини, запити = self._хід({"item": "0·trousers-1", "action": "remove"}, на_екрані=її)
        self.assertEqual((частини["tool"]["args"]["action"], len(запити)), ("remove", 1))
        self.assertIn("action remove takes it off", запити[0])
        self.assertIn("need is build", self._хід({"item": "0·trousers-1"}, {"item": "0·bag-1"}, на_екрані=її)[-1][1])
        сама = [НА_ЕКРАНІ[0], {**НА_ЕКРАНІ[1], "лише": "new_looks"}]
        self.assertIn("or take it out", self._хід({"item": "0·bag-1"}, на_екрані=сама)[-1][0])

    def test_місця_нової_речі_ті_що_має_складання(self):
        for код in conversation_tools._НОВЕ_МІСЦЕ["enum"]:
            self.assertIn(протокол._одна_зміна({"прибрати": "а", "слот_нової": код})["слот_нової"], пул.СЛОТИ)
        self.assertEqual(протокол._одна_зміна({"прибрати": "а", "слот_нової": "necklace"})["слот_нової"], "намисто")

    def test_хибний_виклик_іде_на_повтор(self):
        for чому, арг in (("нема такої знайденої", {"item": "0·bag-1", "new_item": "7"}),
                          ("річ іншого образу", {"item": "0·bag-1", "also": [{"item": "1·coat-1", "action": "remove"}]}),
                          ("та сама річ двічі", {"item": "0·bag-1", "also": [{"item": "0·bag-1", "action": "remove"}]}),
                          ("додати невідомо що", {"item": "0·bag-1", "action": "add"})):
            with self.subTest(чому):
                _, збій, частини, запити = self._хід(арг, {"item": "0·bag-1"})
                self.assertEqual((збій, частини["tool"]["args"]["item"], len(запити)), (None, "0·bag-1", 2))


def _дати(знайдені):
    return знайдені, [], None
    yield


if __name__ == "__main__":
    unittest.main()
