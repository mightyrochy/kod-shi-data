"""A partial mention of a wardrobe item must not erase its richer observations."""
import unittest

from ядро.item_record import encode
from ядро import знання as knowledge, ситуація as situation
from ядро.поняття import НазванаРіч as Named, Ситуація as Scenario, НЕ_ПЕВНИЙ as UNCERTAIN
from ядро.рисунок import мотив as pattern_label


DESCRIPTION = "Small, high-contrast flowers scattered over a black shirt dress."
FLORAL = {"motif": "floral", "scale": "small", "contrast": "high", "placement": "all_over"}


def her_photo(code):
    photo = {"ід": "f1", "фото": "f1", "слот": "сукня", "закріплена": True,
             "мітки_речі": encode({"місце": "сукня", "опис": DESCRIPTION, "код": code})}
    return situation.речі_з_фото(Scenario(1, {}), [photo], None)


def combine(patterns, motifs):
    state = her_photo({"kind": "dress", "print": patterns})
    original, = knowledge.закріплені_речі(state)
    statement = Named("my dress", запис={"kind": ("dress",), "print": motifs}, її_річ=True)
    said = dict(state.сказала, названі_речі=(statement,))
    item, = knowledge.закріплені_речі(situation.скласти(2, said, None))
    return original, item


class WardrobeDetails(unittest.TestCase):
    def test_partial_confirmation(self):
        original, item = combine([FLORAL], ("floral",))
        self.assertEqual(item.фото_ід, "f1")
        self.assertEqual(item.код["print"], original.код["print"])
        self.assertEqual(item.код["print"].значення, (FLORAL,))
        self.assertEqual(item.код["print"].джерело, "фото")
        description = knowledge.опис_закріпленої(item)
        self.assertEqual(description["description"], DESCRIPTION)
        self.assertEqual(description["record"]["print"], ("floral",))

    def test_confirmation_does_not_move_details_between_motifs(self):
        for second in ("stripes", "floral"):
            with self.subTest(second=second):
                patterns = [{"motif": second, "scale": "large"}, FLORAL]
                original, item = combine(patterns, ("floral",))
                self.assertEqual(item.код["print"].значення, tuple(patterns))
                self.assertEqual(item.поля["візерунок"], original.поля["візерунок"])

    def test_replacement_and_alternatives(self):
        for motifs, expected in [(("stripes",), ({"motif": "stripes"},)),
                                 (("floral", "stripes"), UNCERTAIN)]:
            with self.subTest(motifs=motifs):
                _, item = combine([FLORAL], motifs)
                self.assertEqual(item.код["print"].значення, expected)
                self.assertEqual(item.код["print"].джерело, "її_слова")
                self.assertEqual(item.поля["візерунок"], pattern_label(item.код, None))

    def test_bare_agreement_preserves_the_owners_words(self):
        _, item = combine([{"motif": "floral"}], ("floral",))
        self.assertEqual(item.код["print"].джерело, "її_слова")

    def test_owner_can_supply_a_length_without_a_worn_photo(self):
        state = her_photo({"kind": "dress", "sleeve_length": "wrist"})
        statement = Named("my knee-length dress", запис={"kind": ("dress",), "length": ("knee",)}, її_річ=True)
        said = dict(state.сказала, названі_речі=(statement,))
        item, = knowledge.закріплені_речі(situation.скласти(2, said, None))
        self.assertEqual(item.код["length"].значення, "knee")
        self.assertEqual(item.код["length"].джерело, "її_слова")
