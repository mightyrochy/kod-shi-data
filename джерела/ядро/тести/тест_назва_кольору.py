"""Колір у назві та фактах картки за записом з фото (#7698)."""
from unittest import TestCase

from ядро import записи_речей, назва_речі, пошук_покупки, річ, факти_речі
from ядро.тести.записи_проб import річ_запису


_ІД = "ж53-9479cd01ba17b519ee05@legendaclass.com"
_ФОТО = "https://legendaclass.com/wp-content/uploads/2026/04/dscf9277_75dfc94d9e_d2db410ca8.webp"
_ОСНОВА = "c base, main, camel / beige, beige, medium, muted, warm: light tan beige"
_ҐУДЗИКИ = "c trim, small, chocolate, brown, very dark, muted, warm: dark brown buttons"


def _піджак(ід=_ІД, фото=_ФОТО, основа=_ОСНОВА):
    """Запис Legendaclass через той самий збирач, що й чоловічий каталог."""
    рядки = f"photos show this item\n{основа}\n{_ҐУДЗИКИ}\nplace outer layer | kind suit jacket / tailored jacket"
    запис = {"редакція": 7, "рядки": рядки, "кадри": [_ФОТО]}
    рядок, = записи_речей.вкласти([{"id": ід, "фото": [фото], "назва": "Піджак чоловічий бежевий однотонний"}],
                                   записи={ід: запис})
    return річ.читати(рядок)


class НазваКольору(TestCase):
    def test_перевірений_колір_тканини_доходить_до_назви_й_запиту_картки(self):
        піджак = _піджак()
        self.assertEqual(назва_речі.назвати(піджак)["н"], "сіро-коричневий костюмний піджак")
        self.assertEqual(назва_речі.назвати(піджак)["о"], "сіро-коричневим костюмним піджаком")
        self.assertEqual(факти_речі.кольори(піджак.запис), "сіро-коричневий")
        self.assertEqual(піджак.запис.кольори[0]["family"].слова, ("brown",))
        self.assertIn(_ҐУДЗИКИ, піджак.запис.рядки)

    def test_огляд_не_переходить_на_іншу_річ_кадр_чи_запис(self):
        for піджак, слово in ((_піджак(ід="інша"), "бежевий"), (_піджак(фото="https://example.org/new.jpg"), "бежевий"),
                               (_піджак(основа="c base, main, camel, brown, medium, muted, warm: camel"), "кемел")):
            self.assertEqual(назва_речі.колір(піджак.запис), слово)

    def test_оглянуто_обидві_частини_костюма(self):
        ід = "ж53-de4af545f977a625872f@legendaclass.com"
        фото = ["https://legendaclass.com/wp-content/uploads/2026/03/dscf9268-2-scaled.webp"]
        основа = "c base, main, beige / camel, beige, medium, muted, warm: warm tan beige"
        рядки = (f"place set | kind suit\n+\n{основа}\nplace outer layer | kind suit jacket\n"
                 f"+\n{основа}\nplace bottom | kind trousers")
        for вхід, колір in ((рядки, "сіро-коричневий"), (рядки.replace("warm tan beige", "beige", 1), "бежевий")):
            з = {"редакція": 7, "рядки": вхід, "кадри": фото}
            рядок, = записи_речей.вкласти([{"id": ід, "фото": фото}], записи={ід: з})
            костюм = річ.читати(рядок)
            self.assertEqual(назва_речі.назвати(костюм)["н"], f"{колір} костюм")
            self.assertEqual(з["рядки"], вхід)

    def test_із_двох_відтінків_назва_бере_той_що_належить_до_родини_запису(self):
        for відтінки, решта, назва in (("camel / beige", "beige, medium", "бежева сорочка"),
                                       ("beige / camel", "beige, medium", "бежева сорочка"),
                                       ("camel / beige", "brown, medium", "сорочка кольору кемел"),
                                       ("chocolate / brown", "brown, medium", "шоколадна сорочка"),
                                       ("burgundy / marsala", "red, dark", "бордова сорочка"),
                                       # родина теж між двома — перше слово, а не річ без кольору
                                       ("black / charcoal", "black / grey, very dark", "чорна сорочка"),
                                       ("cream / off-white", "white / beige, very light", "кремова сорочка"),
                                       ("other: taupe", "brown / grey, medium, muted", "коричнева сорочка"),
                                       ("other: taupe", "brown / grey, medium, greyish", "сіро-коричнева сорочка"),
                                       ("?", "?, medium", "сорочка")):
            with self.subTest(відтінки, решта=решта):
                сорочка = річ_запису(f"place top | kind shirt\nc base, main, {відтінки}, {решта}: sample")
                self.assertEqual(назва_речі.назвати(сорочка)["н"], назва)

    def test_пошук_за_кольором_бере_те_саме_слово_що_й_назва(self):
        запис = річ_запису("place top | kind shirt\nc base, main, camel / beige, beige, medium: sample").запис
        self.assertTrue(пошук_покупки._зветься(запис, {пошук_покупки._НАЗВА: ["beige"]}, {}))
        self.assertFalse(пошук_покупки._зветься(запис, {пошук_покупки._НАЗВА: ["camel"]}, {}))

    def test_друга_частина_зветься_своїм_відтінком(self):
        кепка = річ_запису("place headwear | kind cap\nc base, main, black, black: black\n"
                           "c second base, noticeable, charcoal / grey, grey, dark: dark grey")
        self.assertEqual(назва_речі.назвати(кепка)["н"], "чорна кепка з графітовим")

    def test_подвійні_відтінки_різних_барв_не_тон_у_тон(self):
        сукня = річ_запису("place dress | kind dress\npattern floral; size small; contrast quiet; where all over\n"
                           "c base, main, black / navy, black / blue, very dark: ink\n"
                           "c pattern, noticeable, red / pink, red / pink, medium: berry")
        self.assertEqual(назва_речі.назвати(сукня)["н"], "чорна сукня з квітковим візерунком")
