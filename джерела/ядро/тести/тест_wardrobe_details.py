"""A partial mention of a wardrobe item must not erase its richer observations."""
import unittest

from ядро.item_record import encode
from ядро import знання as knowledge, ситуація as situation
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.поняття import НазванаРіч as Named, Ситуація as Scenario


DESCRIPTION = "Small, high-contrast flowers scattered over a black shirt dress."
FLORAL = "рисунок що квіти; розмір дрібний; контраст різкий; де по всій речі"


def her_photo(*lines):
    photo = {"ід": "f1", "фото": "f1", "слот": "сукня", "закріплена": True,
             "мітки_речі": encode({"місце": "сукня", "опис": DESCRIPTION, "код": {"kind": "dress"}}),
             "запис": {"редакція": РЕДАКЦІЯ, "рядки": "\n".join(("місце сукня | вид сукня", *lines))}}
    return situation.речі_з_фото(Scenario(1, {}), [photo], None)


def combine(lines, said_record, name="my dress"):
    state = her_photo(*lines)
    original, = knowledge.закріплені_речі(state)
    statement = Named(name, запис={"вид": ("сукня",), **said_record}, її_річ=True)
    said = dict(state.сказала, названі_речі=(statement,))
    item, = knowledge.закріплені_речі(situation.скласти(2, said, None))
    return original, item


def patterns(item):
    return [{key: answer.слова for key, answer in row.сказане.items()} for row in item.запис.списки["рисунок"]]


class WardrobeDetails(unittest.TestCase):
    def test_partial_confirmation(self):
        original, item = combine([FLORAL], {"рисунок.що": ("квіти",)})
        self.assertEqual(item.фото_ід, "f1")
        self.assertEqual(item.запис.списки["рисунок"], original.запис.списки["рисунок"])
        self.assertEqual(patterns(item), [{"рисунок.що": ("квіти",), "рисунок.розмір": ("дрібний",),
                                           "рисунок.контраст": ("різкий",), "рисунок.де": ("по всій речі",)}])
        description = knowledge.опис_закріпленої(item)
        self.assertEqual(description["description"], DESCRIPTION)
        self.assertEqual(description["record"], original.запис.рядки)
        self.assertEqual(item.підпис_її["record"]["рисунок.що"], ("квіти",))

    def test_confirmation_does_not_move_details_between_motifs(self):
        for second in ("смуга", "квіти"):
            with self.subTest(second=second):
                original, item = combine([f"рисунок що {second}; розмір великий", FLORAL], {"рисунок.що": ("квіти",)})
                self.assertEqual(len(patterns(item)), 2)
                self.assertEqual(item.запис.списки["рисунок"], original.запис.списки["рисунок"])
                self.assertEqual(knowledge.опис_закріпленої(item)["record"], original.запис.рядки)

    def test_replacement(self):
        _, item = combine([FLORAL], {"рисунок.що": ("смуга",)})
        self.assertEqual(patterns(item), [{"рисунок.що": ("смуга",)}])
        self.assertEqual(knowledge.опис_закріпленої(item)["she_says"]["рисунок.що"], ("смуга",))

    def test_photo_settles_her_alternatives(self):
        """«Квіти чи смуга» — фото показує квіти: це одне з двох, які вона назвала."""
        original, item = combine([FLORAL], {"рисунок.що": ("квіти", "смуга")})
        self.assertEqual(item.запис.списки["рисунок"], original.запис.списки["рисунок"])

    def test_item_known_only_from_her_words(self):
        statement = Named("my striped dress", запис={"вид": ("сукня",), "рисунок.що": ("смуга",)}, її_річ=True)
        item, = knowledge.закріплені_речі(Scenario(1, {"названі_речі": (statement,)}))
        self.assertEqual(knowledge.опис_закріпленої(item)["record"], statement.запис)

    def test_bare_agreement_preserves_the_owners_words(self):
        original, item = combine(["рисунок що квіти"], {"рисунок.що": ("квіти",)})
        self.assertEqual(item.підпис_її["record"]["рисунок.що"], ("квіти",))
        self.assertEqual(item.запис.списки["рисунок"], original.запис.списки["рисунок"])

    def test_owner_can_supply_a_length_without_a_worn_photo(self):
        original, item = combine(["рукав довгий"], {"край": ("коліно",)}, "my knee-length dress")
        self.assertFalse(original.запис["край"].знаємо)
        self.assertEqual(item.запис["край"].слова, ("коліно",))


if __name__ == "__main__":
    unittest.main()
