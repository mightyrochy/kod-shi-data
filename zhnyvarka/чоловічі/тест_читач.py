"""Скорочені фрагменти семи вітрин і зліпків 27.12.2026. Прогін без мережі."""

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

import виконавець as в
import жниварка as ж
from чоловічі.читач import РЕЦЕПТИ, Читач, доповнення, доповнити_факти


РЕЦЕПТ = {р["домен"]: р for р in в.читати_рецепти(РЕЦЕПТИ)}
КОСТЮМ = """<div id="product-1"><h1>Костюм-трійка зі 100% шерсті чорного кольору</h1>
<div class="prod-accordion__content">Колір: Чорний<br><br>Крій: Slim Fit<br>
Склад: 98 вовна / 2% еластан<br>Підкладка: 100% віскоза</div>
<div class="grid-size__wrapper"><select name="attribute_pa_rozmir-vzuttya">
<option value="1">38</option></select></div>
<select name="attribute_pa_rozmir-kostyumiv"><option value="">Виберіть варіант</option>
<option value="2">44</option><option value="3">46</option></select><button>Купити</button></div>"""
ТАБЛИЦЯ = """<main><div class="grid gap-10"><h1>Джемпер чоловічий</h1><button>Купити</button>
<details><summary>Заміри виробу, см <span>+</span></summary><table>
<thead><tr><th></th><th>M</th><th>L</th><th>XL</th><th>XXL</th></tr></thead>
<tbody><tr><th>Ширина виробу</th><td>46-48</td><td>48-50</td><td>50-52</td><td>52-54</td></tr>
</tbody></table></details></div></main>"""
КУРТКА = """<div id="product-2" class="product"><h1>Куртка K‑299 сафарі</h1>
<p class="price"><span class="woocommerce-Price-amount"><bdi>3200 <span>грн</span></bdi></span></p>
<div class="woocommerce-product-details__short-description"><p>Чоловіча куртка штормовка.</p>
<p>Колір : <strong>сафарі</strong>, <a href="/buy/k-299-black">чорний</a>.</p></div>
<input type="radio" name="attribute_pa_size" id="sz50"><label for="sz50">50</label>
<button>Купити</button></div>"""
КЕДИ = """<div class="product"><h1>Чоловічі кеди у коньячному кольорі</h1>
<ul class="colors"><li><label class="product__color active"><input type="radio" checked>
<span><img alt="Коньячний "></span></label></li><li><a href="/other"><img alt="Білий"></a></li></ul>
<label class="sizes-list__label"><input type="radio"><span class="sizes-list__size">40</span></label>
<button>Купити</button></div>"""


async def прочитати(домен, html, **зліпок):
    """Зіставляє двох читачів на тому самому HTML і відповіді браузера."""
    url = "https://" + домен + "/product/test/"
    dom = dict(imgs=["/image/1.jpg", "/image/2.jpg"], crumbs=["Каталог", "Чоловічий одяг"], **зліпок)
    вкладка = SimpleNamespace(url=url, evaluate=AsyncMock(return_value=dom))
    арг = вкладка, РЕЦЕПТ[домен], url, html, ж
    до = await в.Виконавець._розібрати(None, *арг)
    після = await Читач.__new__(Читач)._розібрати(*арг)
    return до, після


class Читання(unittest.IsolatedAsyncioTestCase):
    async def test_begentle_склад_дослівно_без_спільної_сітки(self):
        до, після = await прочитати("begentle.ua", КОСТЮМ, has_table=True, sizes=[{"р": "44"}, {"р": "46"}])
        self.assertEqual((до["стан"], після["стан"]), ("неповна_розбірка", "картка"))
        з = після["записи"][0]
        self.assertEqual(з["розміри"], ["44", "46"])
        self.assertFalse(з["розміри_в_наявності"])
        self.assertEqual(з["склад"], "98 вовна / 2% еластан")
        self.assertIn("сума_не_100", з["склад_непевний"])

    async def test_begentle_назва_і_опис_суперечать_одне_одному(self):
        html = """<div id="product-3"><h1>Бежеві замшеві кросівки</h1><button>Купити</button>
        <div class="prod-accordion__content">Колір: Чорний<br>Склад: Шкіра</div></div>"""
        _, після = await прочитати("begentle.ua", html, has_table=True, sizes=[{"р": "40"}])
        self.assertIsNone(після["записи"][0]["колір"])
        self.assertIn("Чорний", після["картка"]["застереження"][0])
        self.assertNotIn("колір", після["поля_є"])
        self.assertEqual(після["бал"], в.бал_інформації(після["картка"])[0])

    async def test_diko_рядок_заміру_не_є_залишком(self):
        рядки = [["Колір", "Мокрий пісок"], ["Склад", "30% вовна, 70% акрил"],
                 ["В'язка", "Об'ємна в'язка"], ["Сезон", "Осінь — зима"]]
        до, після = await прочитати("diko.com.ua", ТАБЛИЦЯ, rows=рядки, has_table=True)
        self.assertEqual((до["стан"], після["стан"]), ("нижче_порогу", "картка"))
        з = після["записи"][0]
        self.assertEqual(dict(з["характеристики_сирі"])["Ширина виробу, см"],
                         "M — 46-48, L — 48-50, XL — 50-52, XXL — 52-54")
        self.assertFalse(з["розміри"] or з["розміри_в_наявності"])
        _, хибна = await прочитати("diko.com.ua", ТАБЛИЦЯ.replace("<td>48-50</td>", ""), rows=рядки)
        self.assertEqual(хибна["стан"], "нижче_порогу")

    async def test_nvbrand_тільки_позначений_зразок(self):
        до, після = await прочитати("nvbrand.ua", КЕДИ, sizes=[{"р": "40"}])
        self.assertEqual((до["стан"], після["стан"]), ("нижче_порогу", "картка"))
        self.assertEqual(після["записи"][0]["колір"], "коньячний")
        self.assertEqual(після["записи"][0]["розміри"], ["40"])
        for html in (КЕДИ.replace(" checked", ""), КЕДИ.replace(" active", ""), КЕДИ + КЕДИ):
            self.assertNotIn("Колір", доповнення(html, РЕЦЕПТ["nvbrand.ua"]).пари)

    def test_danstar_варіант_ціна_і_стать_опису(self):
        поля = доповнення(КУРТКА, РЕЦЕПТ["danstar.com.ua"])
        self.assertEqual(поля.пари["Колір"], "сафарі")
        self.assertEqual(поля.розміри, ["50"])
        for сума in (3200, 2700):
            ф = {"ціна": сума, "опис": "Чоловіча куртка штормовка."}
            доповнити_факти(ф, поля, "danstar.com.ua")
            self.assertEqual(ф.get("валюта"), "UAH" if сума == 3200 else None)
            self.assertEqual(ф["характеристики"]["стать"], "Чоловіча куртка")

    def test_m8mate_тире_і_окремий_вибір_комплекту(self):
        html = """<div class="product" id="product-4"><h1>Комплект</h1>
        <div class="woocommerce-product-details__short-description"><p>Тканина – 100% конопля<br>
        Колір – чорний<br>Конопля – це натуральне волокно</p></div>
        <select name="attribute_pa_size"><option value="s">S</option></select>
        <select name="attribute_pa_variant"><option value="1">Комплект</option></select></div>"""
        поля = доповнення(html, РЕЦЕПТ["m8mate.com.ua"])
        self.assertEqual(поля.пари, {"Тканина": "100% конопля", "Колір": "чорний"})
        self.assertEqual(поля.розміри, ["S"])

    def test_airstep_пропозиції_без_підписів_і_чужі_вузли(self):
        html = """<div class="product-single"><h1>Черевики чоловічі</h1>
        <div class="sp-char-row"><span class="sp-char-key">Матеріал</span>
        <span class="sp-char-val">Натуральна шкіра</span></div>
        <button class="sp-sz" data-value="41">41</button></div>
        <button class="sp-sz" data-value="45">45</button>"""
        поля = доповнення(html, РЕЦЕПТ["airstep.com.ua"])
        ф = {"варіанти": [{"available": True, "розмір": None}]}
        доповнити_факти(ф, поля, "airstep.com.ua")
        self.assertEqual(ф["розміри"], ["41"])
        self.assertFalse(ф.get("розміри_в_наявності"))
        self.assertEqual(ф["характеристики"]["склад"], "Натуральна шкіра")

    async def test_triko_названа_тканина_халат_поза_образом(self):
        html = """<div class="cs-page__content"><h1>Махровий халат чоловічий із капюшоном</h1>
        <button>Купити</button><table><tr data-qaid="attribute_item"><td data-qaid="attribute_name">Тип тканини</td>
        <td data-qaid="attribute_value">Велсофт</td></tr></table></div>"""
        рядки = [["Тип тканини", "Велсофт"], ["Тип халата", "Домашній"], ["Довжина халата", "Довгий"],
                 ["Довжина рукава", "Довгий"], ["Застібка", "На запах"]]
        до, після = await прочитати("triko.com.ua", html, rows=рядки)
        self.assertEqual((до["стан"], після["стан"]), ("нижче_порогу", "картка"))
        з = після["записи"][0]
        self.assertEqual((з["склад"], з["склад_непевний"]), ("Велсофт", "нема_відсотків"))
        self.assertIsNone(з["слот"])

    async def test_порожня_картка_й_інша_крамниця(self):
        for домен, html in (("begentle.ua", "<h1>Заголовок розділу</h1>"), ("hoda-ukraine.com.ua", КОСТЮМ)):
            до, після = await прочитати(домен, html)
            self.assertEqual(після, до)
            self.assertNotEqual(після["стан"], "картка")
