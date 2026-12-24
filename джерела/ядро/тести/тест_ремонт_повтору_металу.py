"""Неповторений тон на каталожних записах руки 1 ж2 та в контрольних примірках. Без виклику моделі."""
import json
from dataclasses import replace
from pathlib import Path
from unittest import TestCase

from ядро import картка, пул, розбір, суд, запит
from ядро.поняття import Ситуація, Збій
from ядро.тести import ситуації
from ядро.тести.записи_проб import барва, деталь, збережений
from ядро.тести.тест_н2 import _запис, _збір

_ФІКСТУРИ = Path(__file__).with_name("фікстури")
_КОД = "outfit_metal_tone_unrepeated"
_ПРЯЖКА = "ж53-fcca880d0b7aafec4711@welfare.ua"
_ЖОВТІ = "ж-13265@nyni.shop"


def _вхід(назва):
    """Читає записані в репозиторії каталожні дані."""
    return json.loads((_ФІКСТУРИ / назва).read_text(encoding="utf-8"))


def _б(*кольори):
    """Рядки кольору запису: основний, а далі — `(блок, скільки)`."""
    перший, *решта = кольори
    return барва(перший) + "".join(барва(код, скільки=скільки) for код, скільки in решта)


_СЕРЕЖКИ = "place earrings | surface smooth | material metal; where outside"
# Записи речей фікстур за ід; метал дописує `_тон`: (запис без металу, його тон).
_ЗАПИСИ = {
    "ж53-966f9172413225a20210@morandi.ua":
        ("place dress | kind dress | surface smooth | shine amount matte | warms moderately | dressiness neat / smart"
         " | pattern none\n" + _б("dark_grayish_yellow"), "none"),
    _ПРЯЖКА:
        ("place belt | kind buckle belt | surface smooth | material leather; where outside | shine amount matte"
         " | dressiness neat | pattern none\n" + _б("black"), "white"),
    "ж-10389@giardini-shoes.com":
        ("place shoes | kind moccasins | surface smooth | material patent leather; where outside | shine amount shiny"
         " | dressiness evening | pattern none\n" + _б("white"), "none"),
    _ЖОВТІ: (f"{_СЕРЕЖКИ} | kind drops | shine amount shiny | dressiness everyday\n" + _б("strong_yellow"), "yellow"),
    "ж-11669@theoriginals.com.ua":
        (f"{_СЕРЕЖКИ} | kind studs | shine amount shiny; sparkles yes | dressiness smart\n"
         + _б("light_bluish_gray", ("white", "noticeable")), "white"),
    "ж-05054@wearme.ua":
        ("place outer layer | kind coat | hem floor | sleeve wrist | surface smooth | shine amount matte | warms well"
         " | dressiness neat / smart | pattern none\n" + _б("black"), "copper"),
    "ж-09880@emmeliedelage.com":
        ("place shoes | kind flat ankle boots | surface short pile | material suede; where outside"
         " | shine amount matte | dressiness everyday | pattern none\n" + _б("dark_brown", ("black", "small")),
         "none"),
    "ж-06269@cultboutique.com.ua":
        ("place bottom | kind skirt | surface smooth | shine amount faint | dressiness everyday / neat"
         " | pattern none\n" + _б("moderate_brown", ("dark_brown", "small")), "yellow"),
    "ж53-ca97c86a61df404a9161@theoriginals.com.ua":
        ("place set | kind matching set | surface smooth | shine amount shiny; sparkles yes | warms slightly"
         " | dressiness smart | pattern none\n" + _б("black"), "none"),
    "ж-07614@natalibolgar.com":
        (f"{_СЕРЕЖКИ} | kind studs | shine amount mirror | dressiness neat / smart\n"
         + _б("deep_green", ("dark_yellow", "noticeable")), "yellow"),
    "ж53-918c3baa60555a1f5675@theoriginals.com.ua":
        (f"{_СЕРЕЖКИ} | kind hoops | shine amount mirror | dressiness smart\n"
         + _б("light_yellowish_pink", ("pale_yellowish_pink", "small")), "rose"),
    "ж-11775@theoriginals.com.ua": (f"{_СЕРЕЖКИ} | kind drops | shine amount mirror\n", "?"),
}
_МЕТАЛ = {"yellow": "gold", "white": "silver", "rose": "rose gold", "copper": "copper or bronze", "none": "none", "?": "?"}


def _каталожний_рядок(запис):
    """Вкладає запис і показні поля в рядок пулу."""
    рядки, тон = _ЗАПИСИ[запис["id"]]
    ціна = {"ціна": запис["ціна"]} if "ціна" in запис else {}
    рядок = _запис(запис["id"], запис["слот"], тип=запис["тип"], назва=запис["назва"], фото=запис["фото"],
                   запис=збережений(рядки), **ціна)
    return _тон(рядок, тон)


def _тон(рядок, тон, *, видно=True):
    """Той самий рядок з іншим металом. Прикрасу видно й так, фурнітуру — лише з деталлю: `видно=False` лишає
    видимість металу незнаною, тож його може бути й не видно."""
    рядки = [р for р in рядок["запис"]["рядки"].split("\n") if р and not р.startswith(("metal ", "d buckle "))]
    рядки.append(f"metal {_МЕТАЛ[тон]}")
    if видно and тон not in ("none", "?") and рядок["слот"] != "сережки":
        рядки.append(деталь("buckle", "closure"))
    return {**рядок, "запис": збережений("\n".join(рядки))}


class ПовторМеталуВШтатномуСуді(TestCase):
    def setUp(self):
        """Бере записаний склад і відомі каталожні заміни для сережок."""
        вхід = _вхід("метал_прохання_ж2.json")
        self.речі = [_каталожний_рядок(запис) for запис in вхід["речі"]]
        self.білі = _каталожний_рядок(вхід["срібні"])
        додаткові = {р["id"]: р for р in _вхід("колір_метал_прикрас.json")}
        self.рожеві = _каталожний_рядок(додаткові["ж53-918c3baa60555a1f5675@theoriginals.com.ua"])
        self.змішані = _каталожний_рядок(додаткові["ж-11775@theoriginals.com.ua"])
        self.день = Ситуація(1)

    def _склад(self, тон_взуття, заміна, додаткові=(), *, видно=True):
        """Будує склад і лишає в пулі рівно одну заміну для примірки."""
        сукня, пояс, взуття, сережки = self.речі
        рядки = [сукня, пояс, _тон(взуття, тон_взуття, видно=видно), сережки, *додаткові]
        кандидати = пул.зібрати(self.день, 1, 37, [*рядки, заміна])
        образи = розбір.прочитати(_збір(кандидати, *(р["id"] for р in рядки)), "складання", кандидати)
        self.assertNotIsInstance(образи, Збій)
        образ, = образи
        номери = {р["ід"]: р["н"] for р in кандидати.речі}
        return образ, кандидати, номери

    def _вихід(self, образ, кандидати):
        """Звіряє адресу й причину від суду через запит ремонту до речення картки."""
        вирок = суд.судити(образ, self.день, кандидати, {})
        self.assertNotIsInstance(вирок, Збій)
        ремонт = запит.запит("ремонт", кандидати, self.день, {}, образи=(образ,),
                            вироки={образ.ід: вирок}, без_фото=True)
        self.assertNotIsInstance(ремонт, Збій)
        вхід = json.loads(ремонт.модель["messages"][0]["content"])
        показ = картка.зібрати(образ, вирок, None, кандидати, (), ситуація=self.день)
        межа = запит.межа_картки(показ, self.день, записи=кандидати.записи)
        знахідки = [з for з in вирок.заяви if з.код == _КОД]
        подано = [з for з in вхід["verdict"][0]["findings"] if з["code"] == _КОД]
        карткові = [з for з in показ.заяви_картки if з["код"] == _КОД]
        self.assertEqual(len(знахідки), len(подано))
        self.assertEqual(len(знахідки), len(карткові))
        if not знахідки:
            return (), ()
        заява, = знахідки
        дані, = подано
        карткова, = карткові
        self.assertEqual((заява.правило, заява.адресат), ("K-CRA-07", "картка"))
        self.assertEqual((дані["rule"], дані["id"], tuple(дані["items"])), ("K-CRA-07", заява.ід, заява.речі))
        self.assertEqual(дані["values"], заява.значення["факти"])
        self.assertEqual(карткова["речі"], tuple(кандидати.записи[н].ід for н in заява.речі))
        # суд і ремонт знахідку мають, а картка про неї мовчить: оцінка складу без дії (#6778)
        self.assertNotIn("для_неї", карткова)
        self.assertNotIn(заява.ід, межа.реєстр)
        рядки = вхід["fixes"][дані["repair_ref"]] if "repair_ref" in дані else дані.get("repair")
        return заява.речі, tuple((р["item"], tuple(р["options"])) for р in рядки or ())

    def test_відрізняє_певний_повтор_від_можливого_неповтореного_тону(self):
        """Певний білий повтор підходить лише якщо залишок образу не може мати сироти."""
        for тон, видно, адреси, пропонує in (
                ("none", True, (_ПРЯЖКА, _ЖОВТІ), True),
                ("white", False, (_ЖОВТІ,), True),
                ("rose", False, (_ПРЯЖКА, _ЖОВТІ), False)):
            with self.subTest(тон=тон):
                образ, кандидати, номери = self._склад(тон, self.білі, видно=видно)
                знайдено, ремонт = self._вихід(образ, кандидати)
                self.assertEqual(set(знайдено), {номери[ід] for ід in адреси})
                нова = номери[self.білі["id"]]
                self.assertEqual(ремонт, ((номери[_ЖОВТІ], (нова,)),) if пропонує else ())
                приміряний = розбір.замінити(образ, кандидати, номери[_ЖОВТІ], нова, "ремонт")
                self.assertNotIsInstance(приміряний, Збій)
                self.assertEqual(self._вихід(приміряний, кандидати), ((), ()))

    def test_можлива_сирота_не_є_частковим_ремонтом(self):
        """Один певний і один можливий неповторені тони можуть лишити ті самі дві сироти."""
        # Мідні ґудзики сукні, чию видимість запис не каже: друга можлива сирота, якої рожеві сережки не знімають.
        self.речі[0] = _тон(self.речі[0], "copper", видно=False)
        образ, кандидати, номери = self._склад("rose", self.рожеві, видно=False)
        знайдено, ремонт = self._вихід(образ, кандидати)
        self.assertEqual(set(знайдено), {номери[_ПРЯЖКА], номери[_ЖОВТІ]})
        self.assertEqual(ремонт, ())
        приміряний = розбір.замінити(образ, кандидати, номери[_ЖОВТІ], номери[self.рожеві["id"]], "ремонт")
        self.assertNotIsInstance(приміряний, Збій)
        self.assertEqual(self._вихід(приміряний, кандидати), ((номери[_ПРЯЖКА],), ()))

    def test_двотонний_запис_без_тонів_не_підтверджує_заміну(self):
        """Метал, чиїх тонів запис не називає, не дає певного повтору."""
        образ, кандидати, номери = self._склад("none", self.змішані)
        знайдено, ремонт = self._вихід(образ, кандидати)
        self.assertEqual(set(знайдено), {номери[_ПРЯЖКА], номери[_ЖОВТІ]})
        self.assertEqual(ремонт, ())
        приміряний = розбір.замінити(образ, кандидати, номери[_ЖОВТІ], номери[self.змішані["id"]], "ремонт")
        self.assertNotIsInstance(приміряний, Збій)
        self.assertEqual(self._вихід(приміряний, кандидати), ((), ()))

    def test_певне_зменшення_лишає_блиск_зі_свого_запису(self):
        """Заміна знімає два неповторені тони, а блиск комплекту читається незалежно."""
        пальто, _, _, комплект, _ = map(_каталожний_рядок, _вхід("блиск_удень_ж8.json")["речі"])
        self.речі[0] = комплект
        # Дня без дати й погоди: з датою він узяв би одну погоду з норми місяця (#6433) і зняв би пальто чи комплект,
        # а тест не про погоду.
        факти = {"occasion": ситуації._ф("work", "на роботу")}
        відповідь = ситуації._в(факти, stages=[{"place": "office", "part_of_day": "day", "quote": "вдень"}])
        self.день, збій, _ = ситуації.прогнати([{"хто": "вона", "текст": "іду на роботу вдень"}],
                                               [{"текст": відповідь}], дата=None)
        self.assertIsNone(збій)
        образ, кандидати, номери = self._склад("none", self.білі, [пальто])
        # Видимість комплекту не доводить, чи видно пояс і прикраси під верхнім шаром.
        образ = replace(образ, носіння=({"item": номери[комплект["id"]], "visible_under_coat": "yes"},))
        self.assertEqual(self._вихід(образ, кандидати), ((), ()))
        образ = replace(образ, носіння=образ.носіння + tuple(
            {"item": номери[ід], "visible_under_coat": "yes"} for ід in (_ПРЯЖКА, _ЖОВТІ)))
        знайдено, ремонт = self._вихід(образ, кандидати)
        self.assertEqual(set(знайдено), {номери[ід] for ід in (_ПРЯЖКА, _ЖОВТІ, пальто["id"])})
        нова = номери[self.білі["id"]]
        self.assertEqual(ремонт, ((номери[_ЖОВТІ], (нова,)),))
        приміряний = розбір.замінити(образ, кандидати, номери[_ЖОВТІ], нова, "ремонт")
        self.assertNotIsInstance(приміряний, Збій)
        self.assertEqual(self._вихід(приміряний, кандидати), ((номери[пальто["id"]],), ()))
        пояснення_блиску = []
        for склад in (образ, приміряний):
            вирок = суд.судити(склад, self.день, кандидати, {})
            блиск, = [з for з in вирок.заяви if з.код == "daytime_shine"]
            self.assertEqual(блиск.правило, "K-KOH-06")
            self.assertEqual(блиск.речі, (номери[комплект["id"]],))
            self.assertEqual(блиск.значення["факти"], {"slot": "set"})
            пояснення_блиску.append(блиск.значення["ремонт"])
        до, після = пояснення_блиску
        self.assertIsInstance(до, str)
        self.assertEqual(до, "not_a_ban_her_choice")
        self.assertEqual(після, до)
