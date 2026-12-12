"""R-PRN-04 на полях записів v2 і на межах певності форми й видимості."""
import unittest
from types import SimpleNamespace

from ядро import величини, запит, річ
from ядро.величини import перегук_рисунків as перегук
from ядро.поняття import Заява, Ситуація

_КОД = "print_shapes_echo_keep"
# fit-09, ж2_йога_зранку. Поля print з каталог_записи_речей_v2.jsonl.gz.
_ШАР = "ж-14821@wearme.ua"
_СУКНЯ = "ж53-36e965184e1a1da8b595@theoriginals.com.ua"
_ГЕОМЕТРІЯ = dict(motif="geometric", geometry="angles", placement="all_over", contrast="tonal")
_КЛІТИНКА = dict(motif="check", geometry="angles", placement="all_over", contrast="high")


def _річ(ід, принт, слот="верх"):
    запис = {"місце": слот, "код": {"print": принт}}
    return річ.читати({"id": ід, "слот": слот, "мітки_речі": запис})


def _заяви(*речі, як=None):
    return list(перегук.заяви(перегук.виміряти(речі, None, вдягнено=як)))


class ПерегукРисунків(unittest.TestCase):
    def test_пара_під_шаром(self):
        """Указуємо видимість окремо, бо в самому записі сукні її немає."""
        шар = _річ(_ШАР, [_ГЕОМЕТРІЯ], "верхній_шар")
        сукня = _річ(_СУКНЯ, [_КЛІТИНКА], "сукня")
        self.assertFalse(_заяви(шар, сукня))
        self.assertFalse(_заяви(шар, сукня, як={_СУКНЯ: {"visible_under_coat": "no"}}))
        як = {_ШАР: {"unbuttoned": "yes"}}
        self.assertTrue(_заяви(шар, сукня, як=як))
        край = _річ(_СУКНЯ, [dict(_КЛІТИНКА, placement="border")], "сукня")
        self.assertFalse(_заяви(шар, край, як=як))
        адреси = {_ШАР: "#6·05", _СУКНЯ: "#1·03"}
        носіння = ({"item": "#1·03", "visible_under_coat": "yes"},)
        сирі = величини.заяви(адреси, Ситуація(1), [сукня, шар], носіння=носіння)
        (правило, код, пара, дані), = [з for з in сирі if з[1] == _КОД]
        self.assertEqual((правило, пара), ("R-PRN-04", ("#6·05", "#1·03")))
        self.assertEqual(дані["факти"], {"shape": "angular", "prints": ["geometric", "check"]})
        заява = Заява("пара", код, дані, речі=пара, правило=правило)
        зауваження, опори = запит._заяви(SimpleNamespace(заяви=(заява,)), адреси)
        self.assertFalse(зауваження)
        опора, = опори
        self.assertEqual(опора["roles"], [{"item": н, "role": "echo"} for н in пара])
        self.assertIsNone(дані["регістр"])
        self.assertIsNone(дані["ремонт"])
        self.assertIn(код, величини.ПІДКАЗКИ)
        self.assertNotIn(код, величини.З_РЕМОНТОМ)
        self.assertIn("кутасті", величини.слова(код, дані["факти"]))
        self.assertEqual(перегук.причини([шар, сукня], None, вдягнено=як), ((), frozenset()))

    def test_окремі_пари(self):
        """Певний збіг стосується лише своїх адрес. Два мотиви однієї речі не утворюють пару."""
        кола = dict(_ГЕОМЕТРІЯ, geometry="curves")
        горох = dict(кола, motif="polka_dot")
        а = _річ("а", [кола, _КЛІТИНКА])
        б = _річ("б", [горох, горох])
        в = _річ("в", [_ГЕОМЕТРІЯ])
        self.assertFalse(_заяви(_річ("одна", [кола, горох])))
        перша, друга = _заяви(в, а, б)
        self.assertEqual(перша[1:3], ({"shape": "angular", "prints": ["check", "geometric"]}, ("а", "в")))
        self.assertEqual(друга[1:3], ({"shape": "curved", "prints": ["geometric", "polka_dot"]}, ("а", "б")))
        self.assertIn("округлі", величини.слова(_КОД, друга[1]))

    def test_не_вгадує_форму(self):
        """Сам мотив, непевний запис або інша форма не доводять перегуку."""
        а = _річ("а", [_КЛІТИНКА])
        for принт in ("none", "невідомо", [_КЛІТИНКА], [{"motif": "geometric"}],
                      [dict(_ГЕОМЕТРІЯ, motif="невідомо")], {"не_певний": [[_ГЕОМЕТРІЯ], [_КЛІТИНКА]]},
                      *([dict(_ГЕОМЕТРІЯ, geometry=ф)] for ф in
                        ("mixed", "curves", "невідомо", {"не_певний": ["angles", "curves"]}))):
            with self.subTest(принт=принт):
                self.assertFalse(_заяви(а, _річ("б", принт)))
