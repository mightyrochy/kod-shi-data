"""Зламана форма відповіді моделі про запис речі повертається тій самій моделі на один повтор із причиною (наряд
#6470, корінь `Річ-запис-речі`). Моделей тест не кличе: відповіді — записаний текст.

Один суддя форми — `запис.причина_форми`: його причину кладуть у запис `розібрати` (запис речі з фото і кроки
каталогу) і `з_опису` (запис за описом через міст). Повтор — новий виклик тим самим запитом, лише з причиною: модель не бачить першої відповіді й читає наново, зламану
відповідь відкинуто цілою, нових полів поверх неї нема, а відповідь повтору замінює першу цілою. Хто викликає модель,
повторює один раз: `запис.прочитати_з_повтором` (`записати`, частина набору, `прочитати_поля`) і показ через міст
(`записЗаОписомП`, його проба — `джерела/проби/запис_повтор_форми.js`)."""
import json
import unittest

import міст_річ
from ядро import запис
from ядро.поняття import НЕВІДОМО

ЦІЛА = json.dumps({"code": {"kind": "shirt", "colour": [{"shade": "black", "share": 1}], "warmth": "light"},
                   "description": "A black cotton shirt."})
ОБІРВАНА = '{"code": {"kind": "shirt", "colour": [{"shade": "black", "share": 1}], "warmth": "light"}, "description": "A'
БЕЗ_КОДУ = json.dumps({"description": "A black cotton shirt."})
КОД_РЯДКОМ = json.dumps({"code": "shirt", "description": "A black cotton shirt."})


class Відповіді:
    """Модель, що віддає записані відповіді по черзі й пам'ятає, що їй написали."""

    def __init__(self, *відповіді):
        self.залишок, self.запити = list(відповіді), []

    def __call__(self, системний, користувацький, фото):
        self.запити.append((системний, користувацький))
        return self.залишок.pop(0)


class ПричинаФорми(unittest.TestCase):
    def test_цілу_форму_не_чіпає(self):
        for сире in ({"code": {}}, {"estimates": {}}, {"code": {"kind": "shirt"}, "description": "x"}):
            self.assertIsNone(запис.причина_форми(сире, None, ("code", "estimates")), сире)

    def test_зламану_форму_називає_словами_читача(self):
        сире, _, чому = запис.читач.перший_обʼєкт(ОБІРВАНА)
        self.assertIsNone(сире)
        self.assertEqual(запис.причина_форми(сире, чому, ("code",)), чому)
        self.assertTrue(чому.startswith("not JSON"))
        self.assertEqual(запис.причина_форми({"description": "x"}, None, ("code",)), 'the answer has no "code" object')
        self.assertEqual(запис.причина_форми({"code": "shirt"}, None, ("code", "estimates")),
                         'the answer has no "code" or "estimates" object')

    def test_розібрати_кладе_причину_лише_для_зламаної_форми(self):
        self.assertNotIn("повтор", запис.розібрати(ЦІЛА, "верх"))
        for текст in (ОБІРВАНА, БЕЗ_КОДУ, КОД_РЯДКОМ, "вибачте, не можу"):
            self.assertTrue(запис.розібрати(текст, "верх")["повтор"], текст)
        # огризок без значень — не зламана форма: це зміст, його повтором не лагодять
        self.assertNotIn("повтор", запис.розібрати('{"code": {}}', "верх"))

    def test_з_опису_так_само(self):
        self.assertNotIn("повтор", запис.з_опису("A shirt.", ЦІЛА, "верх"))
        self.assertNotIn("повтор", запис.з_опису("A shirt.", '{"estimates": {"warmth": "light"}}', "верх"))
        for текст in (ОБІРВАНА, БЕЗ_КОДУ, КОД_РЯДКОМ):
            р = запис.з_опису("A shirt.", текст, "верх")
            self.assertTrue(р["повтор"], текст)
            self.assertEqual({п for п in р["код"] if п not in запис.ВИВЕДЕНІ}, set())


class ЗаписРечіЗФото(unittest.TestCase):
    def test_обірвана_відповідь_повертається_тій_самій_моделі_з_причиною(self):
        модель = Відповіді(ОБІРВАНА, ЦІЛА)
        р = запис.записати("верх", "Сорочка", ("a.jpg",), модель)
        self.assertEqual((р["код"]["kind"], р["опис"], р["викликів"]), ("shirt", "A black cotton shirt.", 2))
        self.assertNotIn("повтор", р)
        (с1, к1), (с2, к2) = модель.запити
        self.assertEqual(с1, с2)  # та сама модель, той самий системний текст
        self.assertNotIn("=== FORMAT ERROR ===", к1)
        причина = запис.розібрати(ОБІРВАНА, "верх")["повтор"]
        self.assertEqual(к2, к1 + "\n\n=== FORMAT ERROR ===\n" + запис.текст_повтору(причина))
        self.assertIn(причина, к2)
        self.assertTrue(any("прочитано ще раз тим самим запитом" in з for з in р["збої"]))  # що спрацювало й чому — видно
        self.assertFalse(any(з.startswith("*: не JSON") for з in р["збої"]))

    def test_без_обʼєкта_code_теж_форма(self):
        for зламана in (БЕЗ_КОДУ, КОД_РЯДКОМ, "Вибачте, не можу.", "[]"):
            модель = Відповіді(зламана, ЦІЛА)
            р = запис.записати("верх", "Сорочка", ("a.jpg",), модель)
            self.assertEqual((р["код"]["kind"], р["викликів"]), ("shirt", 2), зламана)

    def test_повтор_один_і_нічого_не_вгадує(self):
        модель = Відповіді(ОБІРВАНА, "ще не JSON", ЦІЛА)
        р = запис.записати("верх", "Сорочка", ("a.jpg",), модель)
        self.assertEqual(({п for п in р["код"] if п not in запис.ВИВЕДЕНІ}, р["опис"], р["викликів"]),
                         (set(), НЕВІДОМО, 2))
        self.assertTrue(р["повтор"])
        self.assertEqual(len(модель.запити), 2)  # третьої спроби нема, дужок кодом не дописано
        self.assertEqual(модель.залишок, [ЦІЛА])
        self.assertTrue(any(з.startswith("*: не JSON") for з in р["збої"]))

    def test_ціла_відповідь_лишається_одним_викликом(self):
        модель = Відповіді(ЦІЛА)
        р = запис.записати("верх", "Сорочка", ("a.jpg",), модель)
        self.assertEqual((р["викликів"], len(модель.запити)), (1, 1))
        self.assertNotIn("повтор", р)
        self.assertEqual(р["збої"], [])

    def test_частина_набору_лагодиться_тим_самим_повтором(self):
        набір = json.dumps({"code": {"kind": "set", "parts": [{"kind": "jacket", "slot": "верхній_шар"}]},
                            "description": "Костюм."}, ensure_ascii=False)
        частина = json.dumps({"code": {"kind": "jacket", "warmth": "light", "dressiness": "neat", "fit": "relaxed",
                                       "exposure": "none", "water_protection": "not_protected"},
                              "description": "Жакет."}, ensure_ascii=False)
        модель = Відповіді(набір, ОБІРВАНА, частина)
        р = запис.записати(None, "Костюм", ("a.jpg",), модель)
        self.assertEqual(р["викликів"], 3)
        self.assertEqual(р["код"]["parts"][0]["warmth"], "light")
        self.assertIn("=== FORMAT ERROR ===", модель.запити[2][1])
        self.assertIn("part 1 of 1", модель.запити[2][1])
        self.assertFalse(any("не прочитано" in з for з in р["збої"]))

    def test_частина_набору_не_більше_двох_викликів(self):
        набір = json.dumps({"code": {"kind": "set", "parts": [{"kind": "jacket", "slot": "верхній_шар"}]}},
                           ensure_ascii=False)
        модель = Відповіді(набір, ОБІРВАНА, "ще не JSON")
        р = запис.записати(None, "Костюм", ("a.jpg",), модель)
        self.assertEqual((р["викликів"], len(модель.запити)), (3, 3))
        self.assertTrue(any(з.startswith("parts[1]: частину не прочитано") for з in р["збої"]))

    def test_читання_полів_повторює_форму_той_самий_запит_із_причиною(self):
        ціла = json.dumps({"code": {"kind": "bow"}})
        модель = Відповіді(ОБІРВАНА[:30], ціла)
        код, відповідь = запис.прочитати_поля(("kind",), "Бант на заколці", [b"x"], модель)
        self.assertEqual(код, {"kind": "bow"})
        (с1, к1), (с2, к2) = модель.запити
        self.assertEqual(с1, с2)
        self.assertEqual(к2, к1 + "\n\n=== FORMAT ERROR ===\n" + запис.текст_повтору(запис.розібрати(ОБІРВАНА[:30], None)["повтор"]))


class ЗаписЗаОписомЧерезМіст(unittest.TestCase):
    ОПИС = "A plain black cotton shirt with long sleeves and a buttoned front."
    ВХІД = {"опис_фото": "факти", "опис_речі": ОПИС, "місце_речі": "top"}

    def _міст(self, **д):
        return json.loads(міст_річ.річ_з_фото(dict(self.ВХІД, **д)))

    def test_запит_повтору_той_самий_і_лише_з_причиною(self):
        перший = self._міст()["промпт"]
        причина = запис.розібрати(ОБІРВАНА, None)["повтор"]
        повтор = self._міст(помилка_формату=причина)["промпт"]
        self.assertEqual(повтор, перший + "\n" + запис.текст_повтору(причина))
        self.assertEqual(self._міст(помилка_формату=причина)["slot"], self._міст()["slot"])

    def test_відповідь_зламаної_форми_каже_причину_і_не_лишає_її_в_записі(self):
        р = self._міст(відповідь_моделі=ОБІРВАНА)
        self.assertEqual(р["причина"], запис.причина_форми(None, запис.читач.перший_обʼєкт(ОБІРВАНА)[2], ("code", "estimates")))
        self.assertNotIn("повтор", р["мітки_речі"])
        self.assertNotIn("повтор_дочитування", р["мітки_речі"])
        self.assertNotIn("дочитати", р)
        ціла = self._міст(відповідь_моделі=json.dumps({"code": {"kind": "shirt", "sleeve_length": "wrist",
                                                                "colour": [{"shade": "black"}]}}))
        self.assertNotIn("причина", ціла)

    def test_дочитування_має_той_самий_повтор(self):
        перша = json.dumps({"code": {"kind": "shirt", "sleeve_length": "wrist", "colour": [{"shade": "black"}]}})
        р = self._міст(відповідь_моделі=перша)
        дочитати = р["дочитати"]
        зламана = self._міст(відповідь_моделі=перша, відповідь_дочитування=ОБІРВАНА)
        self.assertTrue(зламана["причина"])
        self.assertEqual(зламана["мітки_речі"]["code"], р["мітки_речі"]["code"])
        повтор = self._міст(поля=дочитати["поля"], місце_запису=дочитати["slot"], помилка_формату=зламана["причина"])
        self.assertEqual(повтор["промпт"], дочитати["промпт"] + "\n" + запис.текст_повтору(зламана["причина"]))
        друга = json.dumps({"code": {"print": "none", "shine": "unknown"}})
        після = self._міст(відповідь_моделі=перша, відповідь_дочитування=друга)
        self.assertNotIn("причина", після)
        self.assertEqual(після["мітки_речі"]["code"]["print"], "none")


class ЧитанняФотоРечіВРозмові(unittest.TestCase):
    """Інструмент `judge_item` читає її фото запитом зору (`запит.запит_фото_речі`). Відповідь зору читає той самий читач,
    що розмову: зламане (нема JSON-об'єкта, річ без запису) — один повтор лише про нього з причиною, прийняте з першої
    лишається. ДО: зламана відповідь зору = `no_item_read`, і жінка чула «Мені не вдалося прочитати речі з цих фото»."""

    def _зір(self, *відповіді):
        from ядро.тести import тест_одне_вікно as в
        черга = list(відповіді)

        class Модель(в.Модель):
            def __call__(self, з):
                if з.вид == "фото_речі":
                    self.запити.append(з)
                    return {"текст": черга.pop(0)}
                return super().__call__(з)
        модель = Модель(в._виклик("judge_item", {"photos": ["ф1"], "for_day": False}))
        вхід = {"репліки": в.РЕПЛІКИ, "ситуація": None, "дата": "2026-12-14", "профіль": в._профіль_ж3()}
        с, збій, частини = в._хід(вхід, модель)
        return модель, с, частини

    @staticmethod
    def _річ(ід="1"):
        from ядро.тести import тест_одне_вікно as в
        return {"id": ід, "name": "Зелена сукня", "photos": ["ф1"], "record": {"code": в._запис_сукні()}}

    def test_обірвана_відповідь_зору_повертається_з_причиною_і_річ_читається(self):
        ціла = json.dumps({"items": [self._річ()]}, ensure_ascii=False)
        обірвана = ціла[:-3]  # без закривної дужки
        модель, с, частини = self._зір(обірвана, ціла)
        self.assertEqual([з.вид for з in модель.запити], ["розмова", "фото_речі", "фото_речі", "розмова"])
        перший, другий = (json.loads(з.модель["messages"][0]["content"]) for з in модель.запити[1:3])
        self.assertNotIn("retry", перший)
        self.assertEqual(другий["retry"]["rejected"][0]["field"], "response")
        self.assertTrue(другий["retry"]["rejected"][0]["reason"].startswith("not JSON"))
        self.assertEqual(другий["retry"]["previous_answer"], обірвана[:2000])  # та сама відповідь (до межі `Прочитане.сирий`)
        self.assertEqual({к: в for к, в in другий.items() if к != "retry"}, перший)  # той самий запит
        self.assertTrue(с.сказала["речі_з_фото"].значення, "річ прочиталась")
        self.assertTrue(модель.результат.get("done"), модель.результат)
        self.assertEqual(len(частини["журнал_інструмента"]["фото_повтор"]), 1)
        self.assertTrue(частини["журнал_інструмента"]["фото_повтор"][0].startswith("response: not JSON"))

    def test_двічі_зламана_відповідь_не_третя_спроба_а_названа_причина(self):
        модель, с, частини = self._зір('{"items": [{"id": "1"', "ще раз не JSON")
        self.assertEqual([з.вид for з in модель.запити].count("фото_речі"), 2)
        self.assertEqual({к: в for к, в in модель.результат.items() if к != "tool"},
                         {"done": False, "reason": "no_item_read", "photos": ["ф1"]})
        self.assertTrue(частини["журнал_інструмента"]["фото_збої"])

    def test_ціла_відповідь_лишається_одним_запитом(self):
        модель, *_ = self._зір(json.dumps({"items": [self._річ()]}, ensure_ascii=False))
        self.assertEqual([з.вид for з in модель.запити].count("фото_речі"), 1)

    def test_відкинуту_річ_повтор_лагодить_а_прийняту_з_першої_не_чіпає(self):
        добра, зіпсована = self._річ("1"), {"id": "2", "name": "Друга", "photos": ["ф1"], "record": {"code": {}}}
        перша = json.dumps({"items": [добра, зіпсована]}, ensure_ascii=False)
        друга = json.dumps({"items": [{**self._річ("2"), "name": "Друга сукня"}]}, ensure_ascii=False)
        модель, с, частини = self._зір(перша, друга)
        другий = json.loads(модель.запити[2].модель["messages"][0]["content"])
        self.assertEqual(другий["retry"]["rejected"], [{"field": другий["retry"]["rejected"][0]["field"],
                                                       "reason": "Could not establish any of the item's features from the photo"}])
        self.assertIn("2", другий["retry"]["rejected"][0]["field"])  # лише друга річ, а не вся відповідь
        self.assertEqual({р["назва"] for р in с.сказала["речі_з_фото"].значення}, {"Зелена сукня", "Друга сукня"})


if __name__ == "__main__":
    unittest.main()
