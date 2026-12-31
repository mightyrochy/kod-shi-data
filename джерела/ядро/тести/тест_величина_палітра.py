"""Межі перевірки видимого принту й порада про акцент у кольорі очей."""
from unittest import TestCase

from ядро import величини, суд
from ядро.величини.палітра import повторює
from ядро.поняття import Збій
from ядро.річ import читати
from ядро.тести.записи_проб import барва, вимір, рядок_запису
from ядро.тести.тест_величина_обіцянка_схеми import _ситуація, одяг, скласти
from ядро.тести.тест_палітра_рисунка import _ПРИНТ
from ядро.її_барви import її_риси


def _річ(ід, *коди, рядки=""):
    """Річ верху з барвами `коди` від найбільшої: перша основна й виміряна, решта помітні."""
    барви = "".join(барва(код, скільки="noticeable" if номер else "main") for номер, код in enumerate(коди))
    return рядок_запису(ід, f"place top\n{рядки}\n{барви}", **вимір(коди[0]))


def _рисунчаста(*коди):
    return _річ("а", *коди, рядки=f"{_ПРИНТ}\nsurface ribbed | relief visible")


def _склад():
    день = _ситуація()
    пул, образ = скласти(день, (_рисунчаста("vivid_red", "white"), одяг("б", "низ", "black")), "а", "б")
    return день, пул, образ


class ВідПалітриДоКартки(TestCase):
    def test_яскрава_домінанта_поза_схемою_дня(self):
        """Суд образу й речі мають відомості про принт, але не про персональну палітру й контраст людини."""
        день, пул, образ = _склад()
        верх = next(р for р in пул.записи.values() if р.ід == "а")
        for вирок in (суд.судити(образ, день, пул, {}), суд.судити_річ(верх, день, {})):
            self.assertNotIsInstance(вирок, Збій)
            self.assertFalse(any(з.правило == "K-PAL-10" for з in вирок.заяви))
            пункт = вирок.чекліст["palette.print_dominant_hers"]
            self.assertEqual(пункт["стан"], "немає_входу")
            self.assertTrue({"персональна палітра", "контраст рис обличчя"} <= set(пункт["поле"].split(", ")))

    def test_колір_очей_додаткова_можливість_для_акценту(self):
        день = _ситуація(місце_акценту="clothing")
        пул, образ = скласти(день, (одяг("а", "верх", "vivid_yellow"), одяг("б", "низ", "black")), "а", "б")
        до = суд.судити(образ, день, пул, {})
        день.план_палітри["особа"] = {"eyes": {"families": ["blue"]}}
        після = суд.судити(образ, день, пул, {})
        self.assertNotIsInstance(після, Збій)
        self.assertEqual({з.код for з in після.заяви} - {з.код for з in до.заяви}, {"accent_not_from_eyes"})
        self.assertNotIn("loud_accent_on_low_contrast", {з.код for з in після.заяви})
        self.assertFalse(величини.порівняти(до, після)[2])
        self.assertFalse(величини.порівняти(після, до)[0])
        день.план_палітри["особа"]["eyes"]["families"].append("yellow")
        збіг = суд.судити(образ, день, пул, {})
        self.assertNotIn("accent_not_from_eyes", {з.код for з in збіг.заяви})

    def test_повторює_рису_лише_головна_барва_речі_з_тією_самою_назвою(self):
        """Прогін #7048: ж7 із блакитними очима картка казала про коричневий капелюх «повторює колір твоїх очей» (синя
        смужка), про блакитні штани — «колір твого волосся». Карим очам рожеве — теж не їхнє (#7072, дошка 18077)."""
        def особа(очі, сім_ї, волосся=()):
            return {"eyes": {"family": очі, "families": сім_ї}, "hair": {"families": list(волосся)}}

        блакитні, карі, оливкові = (її_риси(особа(*о))["eyes"] for о in (
            ("blue", ["blue"]), ("brown", ["orange"]), ("olive", ["yellow"])))
        for риса, барви, так in (
                (блакитні, ("pale_blue",), True),
                (блакитні, ("dark_yellowish_brown", "vivid_blue", "light_bluish_gray"), False),
                (карі, ("deep_yellowish_pink",), False), (карі, ("deep_reddish_brown",), False),
                (оливкові, ("moderate_yellow",), False), (оливкові, ("dark_olive",), True)):
            self.assertEqual(повторює(читати(_річ("р", *барви)), риса), так, (риса, барви))
        русяве = {"волосся": {"L": 42.0, "a": 4.0, "b": 11.0, "C": 11.7, "h": 70.0}}
        волосся = її_риси(особа("blue", ["blue"], ("orange", "yellow")), русяве)["hair"]
        self.assertEqual(волосся[0], "brown")
        for барви, так in ((("pale_blue", "light_grayish_yellowish_brown"), False), (("deep_yellowish_pink",), False),
                           (("moderate_brown",), True)):
            self.assertIs(повторює(читати(_річ("р", *барви)), волосся), так, барви)
        self.assertNotIn("eyes", її_риси(особа("grey", [])), "світлоти не знаємо")
        сірі = особа("grey", [])
        сірі["eyes"]["lightness"] = 74
        self.assertEqual(її_риси(сірі)["eyes"], ("light_gray", frozenset()))


class РисунокІЇїБарви(TestCase):
    """K-PAL-10 у суді образу: з портретом рисунок судиться, а розбіжність називається зауваженням без заміни."""

    def test_з_портретом_суд_має_вхід_і_називає_розбіжність(self):
        from ядро.тести.тест_палітра_рисунка import _з_портретом

        день = _з_портретом()
        пул, образ = скласти(день, (_рисунчаста("vivid_red"), одяг("б", "низ", "black")), "а", "б")
        вирок = суд.судити(образ, день, пул, {})
        self.assertNotIsInstance(вирок, Збій)
        self.assertEqual(вирок.чекліст["palette.print_dominant_hers"]["стан"], "суджено")
        коди = {з.код for з in вирок.заяви if з.правило == "K-PAL-10"}
        self.assertEqual(коди, {"print_colour_not_hers", "print_sharper_than_face"})
        self.assertEqual(вирок.чекліст["palette.print_dominant_hers"]["результат"], 2)
