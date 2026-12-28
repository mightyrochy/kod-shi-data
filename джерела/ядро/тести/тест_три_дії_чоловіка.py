"""«Додай», «заміни», «прибери» — кожен вид чоловічої речі на кожній із чотирьох карток (#7601, випадок 4: на картці руки 3
«додай краватку» двічі дало «речі не знайшлось», хоч її й не шукали)."""
import json
import unittest
from unittest import mock

from ядро import картка, пул, розбір, руки, умови_речі
from ядро.місце_речі import місця_зміни
from ядро.поняття import Образ, Ситуація
from ядро.стать import ЧОЛОВІК
from ядро.тести.тест_зміна_образу_розмовою import МОДЕЛЬ
from ядро.тести.тест_місця_чоловіка import _рядок

ПРОФІЛЬ = {"sex": ЧОЛОВІК}
СЛОВА = "його слова"
# код місця → рядок запису двох різних речей
_ВИДИ = {
    "top": "place top | kind shirt", "bottom": "place bottom | kind trousers", "outerwear": "place outer layer | kind coat",
    "shoes": "place shoes | kind derbies", "bag": "place bag | kind briefcase", "scarf": "place scarf | kind scarf",
    "headwear": "place headwear | kind beanie", "belt": "place belt | kind belt", "gloves": "place gloves | kind gloves",
    "neckwear": "place neckwear | kind necktie", "waistcoat": "place waistcoat | kind waistcoat",
    "pocket square": "place pocket square | kind pocket square", "cufflinks": "place cufflinks | kind cufflinks",
    "tie clip": "place tie clip | kind tie clip"}
КАТАЛОГ = [_рядок(f"{код}-{н}", рядки) for код, рядки in _ВИДИ.items() for н in (1, 2)]
_КОД = {код: слот for слот, код in пул.СЛОТИ.items()}
_ОСНОВА = ("top", "bottom", "shoes")
_НЕЗНІМНІ = frozenset(_ОСНОВА)


def _опис(н, код):
    return {"н": f"{код}-{н}", "назва": f"{код}-{н}", "слот": _КОД[код], "деталі": None, "hex": None}


def _змінити(рука, коди, прибрати, *ще, **зміна):
    """Речі образу після зміни (або `Збій`) і запити, які отримала модель. Модель бере перше, що їй дали."""
    день, стало, запити = Ситуація(1), [], []
    if рука in (1, 2):
        склад = [f"{код}-1" for код in коди]
        добір = пул.зібрати(день, рука, 37, КАТАЛОГ, профіль=ПРОФІЛЬ, образу=dict.fromkeys(склад))
        номери = {р["ід"]: р["н"] for р in добір.речі}
        образ, = розбір.прочитати({"текст": json.dumps({"version": "1", "outfits": [
            {"id": "o1", "items": [номери[ід] for ід in склад]}]})}, "складання", добір)
        ключ, каталог, куди = "ід", КАТАЛОГ, (картка, "зібрати")
    else:
        образ = Образ(ід=f"р{рука}", рука=рука, джерело="модель_без_коду", версія_ситуації=1,
                      речі=tuple(_опис(1, код) for код in коди), номер=f"р{рука}")
        ключ, каталог, куди = "н", [], (картка, "без_коду")

    class Готово(Exception):
        """Образ уже зібрано; пояснення картки тут ні до чого."""

    def зібрано(новий, *а, **к):
        стало.append(новий)
        raise Готово

    with mock.patch.object(*куди, side_effect=зібрано):
        хід, відп = руки.заміна(образ, день, 37, каталог, ПРОФІЛЬ, МОДЕЛЬ | {"мова_картки": "uk"}, [], прибрати, (),
                                слова=СЛОВА, профіль_сирий=ПРОФІЛЬ, ще=ще, **зміна), None
        try:
            while True:
                запит = хід.send(відп)
                тіло = json.loads(запит.модель["messages"][0]["content"])
                запити.append(тіло)
                вид = тіло["replacement"]["kind"]
                відп = {"текст": json.dumps({"item": запит.номери[0]} if рука in (1, 2) else
                                            {"is_outfit": "yes", "items": [{"name": f"{вид}-2", "slot": вид}]})}
        except StopIteration as кінець:
            return кінець.value.збій, запити
        except Готово:
            return {р[ключ] if рука in (1, 2) else р["назва"] for р in стало[-1].речі}, запити


class ТриДії(unittest.TestCase):
    def test_переліку_видів_вистачає(self):
        """Решта місць — прикраси й комплект: вони спільні з жінкою і йдуть тим самим шляхом."""
        self.assertEqual(set(місця_зміни(ЧОЛОВІК)) - set(_ВИДИ),
                         {"set", "jewelry", "earrings", "collar_necklace", "necklace", "brooch", "bracelet", "ring"})

    def _кожен(self, дія):
        for рука in (1, 2, 3, 4):
            for код in _ВИДИ:
                with self.subTest(рука=рука, код=код):
                    дія(рука, код, [к for к in _ОСНОВА if к != код])

    def test_додати(self):
        def дія(рука, код, решта):
            if код in _НЕЗНІМНІ:
                return      # без верху, низу й взуття образу нема, тож додавати їх нема куди: це заміна
            стало, запити = _змінити(рука, решта, "top-1", слот_нової=_КОД[код], до_решти=True)
            self.assertEqual({р.rpartition("-")[0] for р in стало}, {*_ОСНОВА, код})
            self.assertLessEqual({f"{к}-1" for к in _ОСНОВА}, стало)
            self.assertEqual(запити[0]["replacement"]["wish"], СЛОВА)

        self._кожен(дія)

    def test_замінити(self):
        def дія(рука, код, решта):
            стало, _ = _змінити(рука, [*решта, код], f"{код}-1")
            self.assertEqual(стало, {*(f"{к}-1" for к in решта), f"{код}-2"})

        self._кожен(дія)

    def test_прибрати(self):
        def дія(рука, код, решта):
            стало, запити = _змінити(рука, [*решта, код], f"{код}-1", зняти=True)
            self.assertEqual(запити, [])
            if код in _НЕЗНІМНІ:
                self.assertEqual(стало.вид, "зняття_неповне")
            else:
                self.assertEqual(стало, {f"{к}-1" for к in решта})

        self._кожен(дія)

    def test_додати_разом_із_заміною_яка_для_цього_потрібна(self):
        """До светра краватки не вдягнеш: те саме прохання міняє й верх, і краватку добирають уже до нового."""
        сорочка, краватка = ({"record": умови_речі.з_місцем({"kind": [вид]}, ЧОЛОВІК)} for вид in ("shirt", "necktie"))
        for рука in (1, 2, 3, 4):
            with self.subTest(рука=рука):
                верх = {"прибрати": "top-1", "зняти": False, "слот_нової": "верх", "нове": сорочка}
                стало, запити = _змінити(рука, _ОСНОВА, "top-1", верх, слот_нової="краватка_метелик", до_решти=True,
                                         нове=краватка)
                self.assertLessEqual({"top-2", "bottom-1", "shoes-1"}, стало)
                self.assertEqual({р.rpartition("-")[0] for р in стало}, {*_ОСНОВА, "neckwear"})
                self.assertEqual([з["replacement"]["kind"] for з in запити], ["top", "neckwear"])
                if рука > 2:
                    self.assertEqual([з["replacement"]["asked"] for з in запити], [сорочка, краватка])
                    self.assertIn("top-2", json.dumps(запити[1]["outfit"]))
                    self.assertTrue(any("even where you would not have chosen" in п for п in запити[1]["task"]["rules"]))


    def test_сорочка_під_светр_іде_перед_краваткою(self):
        """Модель лишає светр і додає під нього сорочку: краватку добирають уже до неї."""
        сорочка = {"прибрати": "top-1", "зняти": False, "до_решти": True, "слот_нової": "верх", "нове": None}
        for рука in (1, 2, 3, 4):
            with self.subTest(рука=рука):
                стало, запити = _змінити(рука, _ОСНОВА, "top-1", сорочка, слот_нової="краватка_метелик", до_решти=True)
                self.assertEqual([з["replacement"]["kind"] for з in запити], ["top", "neckwear"])
                self.assertLessEqual({"top-1", "top-2", "bottom-1", "shoes-1"}, стало)
                self.assertEqual(len(стало), 5)


if __name__ == "__main__":
    unittest.main()
