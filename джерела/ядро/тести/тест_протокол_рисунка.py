"""Видимість рисунка і задум стилістки від відповіді моделі до суду."""
import json
from unittest import TestCase
from unittest.mock import patch

from міст_оцінка import оцінка
from річ_з_фото import промпт_фото
from ядро import оцінка_фото, поверхні, пул, розбір, суд, запит
from ядро.поняття import Ситуація
from ядро.тести.тест_н2 import _відповідь, _запис, _облік


def _річ(ід, слот, вид, рисунок):
    """Запис речі з відомою ознакою рисунка."""
    return _запис(ід, слот, мітки_речі={"місце": слот, "код": {"kind": вид, "print": рисунок}})


class ПротоколРисунка(TestCase):
    def setUp(self):
        """Готує склад із локальним рисунком і трьома видами замін."""
        self.день = Ситуація(1)
        self.пул = пул.зібрати(self.день, 1, 37, [
            _річ("верх", "верх", "shirt", [{"motif": "floral", "placement": "placed", "where": "cuffs"}]),
            _річ("низ", "низ", "skirt", [{"motif": "stripes", "placement": "all_over"}]),
            _річ("інший_низ", "низ", "skirt", "none"),
            _річ("шар", "верхній_шар", "coat", "none"),
            _річ("інший_шар", "верхній_шар", "coat", "none"),
            _річ("сумка", "сумка", "bag", "none"),
            _річ("інша_сумка", "сумка", "bag", "none"),
        ])
        self.адреси = _облік(self.пул)
        self.склад = [self.адреси[р] for р in ("верх", "низ", "шар", "сумка")]
        self.як = {"item": self.адреси["верх"], "print_visible": "yes", "print_role": "lead", "hem_visible": "yes"}

    def _образ(self, *, носіння=None, склад=None, старий=None):
        """Читає відповідь складання або ремонту в дротовій формі."""
        рядок = {"id": "o1", "items": склад or self.склад}
        if носіння is not None:
            рядок["worn"] = носіння
        образ, = розбір.прочитати(_відповідь(outfits=[рядок]), "ремонт" if старий else "складання", self.пул,
                                  образи=(старий,) if старий else ())
        return образ

    def test_видимість_і_задум_дістаються_суду_складу(self):
        """Локальний рисунок можна підтвердити навіть під шаром."""
        промпт = запит.запит("складання", self.пул, self.день, {})
        схема = json.loads(промпт.модель["messages"][0]["content"])["answer_schema"]
        носіння = схема["properties"]["outfits"]["items"]["properties"]["worn"]["items"]
        self.assertEqual(носіння["required"], ["item"])
        self.assertEqual(носіння["properties"]["print_visible"]["enum"], ["yes", "no", None])
        self.assertEqual(носіння["properties"]["print_role"]["enum"], ["lead", "support", "background", None])

        образ = self._образ(носіння=[self.як])
        self.assertEqual(образ.носіння, (self.як,))
        with patch.object(поверхні, "на_виду", wraps=поверхні.на_виду) as рисунки:
            суд.судити(образ, self.день, self.пул, {})
        носії, видимість, як = рисунки.call_args_list[0].args
        верх = next(р for р in поверхні.на_виду(носії, видимість, як) if р.ід == "верх")
        self.assertEqual((верх.видно, верх.роль), ("так", "lead"))

    def test_рисунок_частини_за_адресою_комплекту_в_суді(self):
        комплект = _запис("к", "комплект", тип="костюм", мітки_речі={"місце": "комплект", "код": {"parts": [
            {"slot": "верх", "kind": "shirt", "print": [{"motif": "floral", "placement": "placed", "where": "cuffs"}]},
            {"slot": "низ", "kind": "trousers", "print": "none"},
        ]}})
        добір = пул.зібрати(self.день, 1, 37, [комплект])
        адреса = _облік(добір)["к"]
        for видно, стан in (("no", "нема_чого"), ("yes", "немає_входу")):
            рядок = {"id": "o1", "items": [адреса], "worn": [{"item": адреса, "print_visible": видно}]}
            образ, = розбір.прочитати(_відповідь(outfits=[рядок]), "складання", добір)
            пункт = суд.судити(образ, self.день, добір, {}).чекліст["palette.print_dominant_hers"]
            self.assertEqual(пункт["стан"], стан)
            if видно == "yes":
                self.assertIn("персональна палітра", пункт["поле"])
                self.assertNotIn("видимість рисунка", пункт["поле"])

    def test_оновлення_і_конфлікт_мають_власний_стан(self):
        """Явне оновлення замінює носіння, а суперечність гасить лише свою ознаку."""
        образ = self._образ(носіння=[self.як])
        self.assertIs(self._образ(старий=образ), образ)
        оновлення = {"item": self.як["item"], "print_visible": "no", "print_role": None}
        self.assertEqual(self._образ(носіння=[оновлення], старий=образ).носіння, (оновлення,))
        for рядки in ([оновлення, self.як], [self.як, оновлення]):
            спір = self._образ(носіння=рядки)
            спільне = розбір.носіння_за_номером(спір.носіння)[self.як["item"]]
            self.assertEqual(спільне, dict(self.як, print_visible=None, print_role=None))
        інший_склад = [self.адреси["інший_низ"] if н == self.адреси["низ"] else н for н in self.склад]
        # Зміна сусіднього рисунка скасовує роль. Укладка верху під тим самим шаром чинна.
        чинне = {к: в for к, в in self.як.items() if к != "print_role"}
        self.assertEqual(self._образ(склад=інший_склад, старий=образ).носіння, (чинне,))
        # Порожній перелік змін нічого не каже про решту речей: ремонт повертає лише змінене.
        self.assertEqual(self._образ(склад=інший_склад, старий=образ, носіння=[]).носіння, (чинне,))

    def test_заміна_очищає_залежні_від_неї_свідчення(self):
        """Новий шар змінює видимість краю й рисунка. Задум самої тканини лишається."""
        як_вдягнено = dict(self.як, visible_under_coat="yes", material_role="flow")
        образ = self._образ(носіння=[як_вдягнено])
        for стара, нова, як in (
            ("шар", "інший_шар", {"item": self.як["item"], "material_role": "flow"}),
            ("низ", "інший_низ", {к: в for к, в in як_вдягнено.items() if к != "print_role"}),
            ("сумка", "інша_сумка", як_вдягнено),
        ):
            with self.subTest(стара=стара):
                новий = розбір.замінити(образ, self.пул, self.адреси[стара], self.адреси[нова], "примірка")
                self.assertEqual(новий.носіння, (як,))


    def test_чинне_носіння_одне_для_опису_і_суду(self):
        н = self.як["item"]
        запис = ({"item": н, "near_face": "no", "words": "On the bag"},
                 {"item": н, "near_face": "yes", "words": "At the neck", "hem_visible": "yes"})
        рядок, = розбір.записане_носіння(запис)
        self.assertEqual(рядок, розбір.носіння_за_номером(запис)[н])
        self.assertEqual(рядок, {"item": н, "near_face": None, "words": None, "hem_visible": "yes"})
        self.assertEqual(розбір.записане_носіння(({"item": н}, {"item": н, "near_face": None})), ())


ФОТО = [{"ід": "ф1"}, {"ід": "ф2"}]
ВЕРХ = {"photo": "ф1", "slot": "top", "kind": "shirt", "description": "A top with a printed cuff.",
        "in_outfit": True, "frame": [100, 100, 900, 500]}
НИЗ = {"photo": "ф1", "slot": "bottom", "description": "A skirt.", "in_outfit": True,
       "frame": [100, 500, 900, 900]}


class ПротоколРисункаФото(TestCase):
    def _речі(self, *items):
        """Читає модельну відповідь тим самим кроком моста, що й оцінка фото."""
        вихід = json.loads(оцінка({"крок": "речі", "фото": ФОТО, "відповідь_моделі": json.dumps({"items": items})}))
        self.assertIsNone(вихід["причина"], вихід)
        return вихід["речі"]

    def _суд(self, речі):
        """Повертає спостереження, з якими міст викликав справжній суд."""
        with patch.object(оцінка_фото, "судити_фото", wraps=оцінка_фото.судити_фото) as виклик:
            json.loads(оцінка({"крок": "суд", "дата": "2026-12-12", "речі": речі}))
        виклик.assert_called_once()
        return {з["item"]: з for з in виклик.call_args.kwargs["носіння"]}

    def test_фото_передає_видимість_без_задуму(self):
        """З кадру доходить спостереження, а запит про роль належить складанню."""
        промпт = json.loads(json.loads(оцінка({"крок": "речі_промпт", "фото": ФОТО}))["промпт"])
        схема = промпт["answer_schema"]["items"][0]
        self.assertEqual(схема["print_visible"], "<yes | no | null>")
        self.assertNotIn("print_role", схема)
        self.assertNotIn("print_visible", промпт_фото(ФОТО))
        for видно in ("yes", "no"):
            речі = self._речі(dict(ВЕРХ, print_visible=видно, print_role="lead"), НИЗ)
            self.assertEqual(self._суд(речі)["ф1"], {"item": "ф1", "print_visible": видно})

    def test_старий_кадр_і_конфлікт_не_дають_свідчення(self):
        """Виправлення кадру або виду потребує нового спостереження рисунка."""
        верх = dict(ВЕРХ, print_visible="yes")
        for речі in (self._речі(ВЕРХ, НИЗ), self._речі(верх, dict(верх, print_visible="no"), НИЗ),
                     self._речі(верх, ВЕРХ, НИЗ), self._речі(dict(верх, in_outfit="unknown"), НИЗ)):
            self.assertNotIn("print_visible", self._суд(речі).get("ф1", {}))
        речі = self._речі(верх, НИЗ)
        for зміна in ({"photo": "ф2", "frame": ВЕРХ["frame"]}, {"kind": "blouse"}):
            запит = {"крок": "виправити", "речі": речі, "дії": [dict(зміна, item="ф1", op="set")]}
            виправлені = json.loads(оцінка(запит))["речі"]
            self.assertNotIn("print_visible", self._суд(виправлені).get("ф1", {}))
