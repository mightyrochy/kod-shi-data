"""A partial mention of a wardrobe item must not erase its richer observations."""
import unittest

from ядро import знання as knowledge, ситуація as situation
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.поняття import НазванаРіч as Named, Ситуація as Scenario


DESCRIPTION = "Small, high-contrast flowers scattered over a black shirt dress."
FLORAL = "pattern what floral; size small; contrast sharp; where all over"


def her_photo(*lines):
    photo = {"ід": "f1", "фото": "f1", "слот": "сукня", "закріплена": True,
             "опис": DESCRIPTION,
             "запис": {"редакція": РЕДАКЦІЯ, "рядки": "\n".join(("place dress | kind dress", *lines))}}
    return situation.речі_з_фото(Scenario(1, {}), [photo], None)


def combine(lines, said_record, name="my dress"):
    state = her_photo(*lines)
    original, = knowledge.закріплені_речі(state)
    statement = Named(name, запис={"kind": ("dress",), **said_record}, її_річ=True)
    said = dict(state.сказала, названі_речі=(statement,))
    item, = knowledge.закріплені_речі(situation.скласти(2, said, None))
    return original, item


def patterns(item):
    return [{key: answer.слова for key, answer in row.сказане.items()} for row in item.запис.списки["pattern"]]


class WardrobeDetails(unittest.TestCase):
    def test_partial_confirmation(self):
        original, item = combine([FLORAL], {"pattern.what": ("floral",)})
        self.assertEqual(item.фото_ід, "f1")
        self.assertEqual(item.запис.списки["pattern"], original.запис.списки["pattern"])
        self.assertEqual(patterns(item), [{"pattern.what": ("floral",), "pattern.size": ("small",),
                                           "pattern.contrast": ("sharp",), "pattern.where": ("all over",)}])
        description = knowledge.опис_закріпленої(item)
        self.assertEqual(description["description"], DESCRIPTION)
        self.assertEqual(description["record"], original.запис.рядки)
        self.assertEqual(item.підпис_її["record"]["pattern.what"], ("floral",))

    def test_confirmation_does_not_move_details_between_motifs(self):
        for second in ("stripe", "floral"):
            with self.subTest(second=second):
                original, item = combine([f"pattern what {second}; size large", FLORAL], {"pattern.what": ("floral",)})
                self.assertEqual(len(patterns(item)), 2)
                self.assertEqual(item.запис.списки["pattern"], original.запис.списки["pattern"])
                self.assertEqual(knowledge.опис_закріпленої(item)["record"], original.запис.рядки)

    def test_replacement(self):
        _, item = combine([FLORAL], {"pattern.what": ("stripe",)})
        self.assertEqual(patterns(item), [{"pattern.what": ("stripe",)}])
        self.assertEqual(knowledge.опис_закріпленої(item)["she_says"]["pattern.what"], ("stripe",))

    def test_photo_settles_her_alternatives(self):
        """«Квіти чи смуга» — фото показує квіти: це одне з двох, які вона назвала."""
        original, item = combine([FLORAL], {"pattern.what": ("floral", "stripe")})
        self.assertEqual(item.запис.списки["pattern"], original.запис.списки["pattern"])

    def test_item_known_only_from_her_words(self):
        statement = Named("my striped dress", запис={"kind": ("dress",), "pattern.what": ("stripe",)}, її_річ=True)
        item, = knowledge.закріплені_речі(Scenario(1, {"названі_речі": (statement,)}))
        self.assertEqual(knowledge.опис_закріпленої(item)["record"], statement.запис)

    def test_her_item_is_not_named_in_the_case_of_her_sentence(self):
        for kinds, colour, name in ((("flat ankle boots", "chelsea boots"), ("black",), "чорні черевики"),
                                    (("flat ankle boots",), ("black",), "черевики")):
            statement = Named("моїми чорними черевиками", як_назвала="моїми чорними черевиками", її_річ=True,
                              запис={"kind": kinds, "colours.plain name": colour})
            item, = knowledge.закріплені_речі(Scenario(1, {"названі_речі": (statement,)}))
            self.assertEqual(item.назва, name)

    def test_bare_agreement_preserves_the_owners_words(self):
        original, item = combine(["pattern what floral"], {"pattern.what": ("floral",)})
        self.assertEqual(item.підпис_її["record"]["pattern.what"], ("floral",))
        self.assertEqual(item.запис.списки["pattern"], original.запис.списки["pattern"])

    def test_owner_can_supply_a_length_without_a_worn_photo(self):
        original, item = combine(["sleeve довгий"], {"hem": ("knee",)}, "my knee-length dress")
        self.assertFalse(original.запис["hem"].знаємо)
        self.assertEqual(item.запис["hem"].слова, ("knee",))


if __name__ == "__main__":
    unittest.main()
