"""Колір із дрес-коду судять за всіма помітними барвами речі, її власне бажання — за основою. Без моделі."""
from unittest import TestCase

from ядро import величини, річ, умови_речі
from ядро.величини.колір_дрес_коду import КОД
from ядро.поняття import НазванаРіч, Ситуація, Факт
from ядро.під_день import день as день_ситуації
from ядро.тести.записи_проб import збережений
from ядро.умови_речі import Збіг

ПАСТЕЛЬ = {"colours.lightness": ("very light", "light")}
СОРОЧКА = "place top | kind shirt"
У_КРАПКУ = ("c base, main, off-white, white, very light, , cool: white ground",
            "c pattern, noticeable, navy, blue, very dark, muted, cool: navy dots")
БІЛА = ("c base, main, white, white, very light, , neutral: white",)
ТЕМНА = ("c base, main, navy, blue, very dark, muted, cool: navy",)
НИТКА = (*БІЛА, "c trim, small, navy, blue, very dark, muted, cool: navy thread")


def _річ(ід, *барви, слот="верх", вид=СОРОЧКА):
    return річ.читати({"id": ід, "слот": слот, "запис": збережений("\n".join((*барви, вид)))})


def _ситуація(поле="бажання", слова="дрес-код пастельні тони"):
    названо = НазванаРіч(запис=ПАСТЕЛЬ, уривок=слова) if поле == "названі_речі" else None
    return Ситуація(1, {поле: (названо,) if названо else Факт((ПАСТЕЛЬ,), "її_слова", слова)})


def _заяви(речі, ситуація):
    адреси = {р.ід: р.ід for р in речі}
    return {код: tuple(номери) for _, код, номери, _ in величини.заяви(адреси, ситуація, речі) if код == КОД}


class КолірДресКоду(TestCase):
    def test_помітний_рисунок_поза_кольором(self):
        for барви, є in ((У_КРАПКУ, True), (БІЛА, False), (НИТКА, False), (ТЕМНА, False)):
            with self.subTest(барви=барви):
                self.assertEqual(_заяви([_річ("s", *барви)], _ситуація()), {КОД: ("s",)} if є else {})

    def test_її_власне_бажання_судить_основа(self):
        self.assertEqual(_заяви([_річ("s", *У_КРАПКУ)], _ситуація("названі_речі", "щось пастельне")), {})

    def test_комплект_усіма_своїми_речами(self):
        """Білий піджак із чорними штанами — не «усе біле», а для «білого верху» годиться."""
        запис = збережений("place set | kind suit\n+\nc base, main, white, white, very light, , neutral: white\nplace outer layer | kind suit jacket\n"
                           "+\nc base, main, black, black, very dark, , neutral: black\nplace bottom | kind trousers")
        костюм = річ.читати({"id": "k", "слот": "комплект", "запис": запис}).запис
        for умови, збіг in ((ПАСТЕЛЬ, Збіг.НІ), ({**ПАСТЕЛЬ, "place": ("outer layer",)}, Збіг.ТАК)):
            with self.subTest(умови=умови):
                self.assertIs(умови_речі.усіма_барвами(костюм, умови), збіг)

    def test_комплект_із_річчю_невідомого_кольору(self):
        """Піджак білий, а про колір штанів запис мовчить: такий комплект дрес-коду не порушує, та й заміною не стане."""
        рядки = "place set | kind suit\n+\nc base, main, white, white, very light, , neutral: white\nplace outer layer | kind suit jacket\n+\n"
        костюм = річ.читати({"id": "k", "слот": "комплект", "запис": збережений(рядки + "place bottom | kind trousers")})
        self.assertIs(умови_речі.усіма_барвами(костюм.запис, ПАСТЕЛЬ), Збіг.НЕ_ЗНАЄМО)
        день = день_ситуації(_ситуація())
        self.assertEqual(величини.ВЕЛИЧИНИ["колір_дрес_коду"].виміряти([костюм], день), {"k": None})

    def test_прохання_дрес_коду_про_річ(self):
        """«Білий верх» просить місце: сорочка в темні крапки його не виконує, а для її власного «білу сорочку» годиться."""
        from ядро.придатність import збіг_прохання
        умови = {"place": ("top",), "colours.family": ("white",)}
        for джерело, збіг in (("wishes", Збіг.НІ), ("named_items", Збіг.ТАК)):
            with self.subTest(джерело=джерело):
                self.assertIs(збіг_прохання(_річ("s", *У_КРАПКУ), {"source": джерело, "her_wish": умови}), збіг)

    def test_місце_просить_два_кольори_разом(self):
        """«Чорно-білий верх»: обидва є, а третій помітний — уже не він."""
        умови = {"place": ("top",), "colours.family": ("black",), "colours.second": ("white",)}
        чорні = "c pattern, noticeable, black, black, very dark, , neutral: black dots"
        червоний = "c collar, noticeable, red, red, medium, clear, warm: red collar"
        for барви, збіг in (((*БІЛА, чорні), Збіг.ТАК), (БІЛА, Збіг.НІ), ((*БІЛА, чорні, червоний), Збіг.НІ)):
            with self.subTest(барви=барви):
                self.assertIs(умови_речі.усіма_барвами(_річ("s", *барви).запис, умови), збіг)

    def test_річ_без_запису(self):
        from ядро.придатність import збіг_прохання
        гола = річ.читати({"id": "g", "слот": "верх"})
        for умови in (ПАСТЕЛЬ, {"place": ("top",), **ПАСТЕЛЬ}):
            self.assertIs(збіг_прохання(гола, {"source": "wishes", "her_wish": умови}), Збіг.НЕ_ЗНАЄМО)
        self.assertEqual(_заяви([гола], _ситуація()), {})

    def test_заміна_лише_в_кольорі_дрес_коду(self):
        день, стара = день_ситуації(_ситуація()), _річ("s", *У_КРАПКУ)
        до = величини.ВЕЛИЧИНИ["колір_дрес_коду"].виміряти([стара], день)
        for барви, годиться in ((БІЛА, True), (ТЕМНА, False), ((), False)):
            with self.subTest(барви=барви):
                після = величини.ВЕЛИЧИНИ["колір_дрес_коду"].виміряти([_річ("n", *барви)], день)
                self.assertIs(величини.ВЕЛИЧИНИ["колір_дрес_коду"].зберігає(до, після, "s", "n"), годиться)
