"""Запит запису: стала частина, порція речей, одне повторне питання (#6473)."""
import json
import unittest
from unittest import mock

import запит_запису
from запит_запису import Річ, записати, зі_збереженого, стала_частина
from міст_річ import річ_з_фото
from ядро import питання_речі as таблиця
from ядро.стать import СТАТІ

ФОТО = {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": ""}}
ПОВНИЙ = "place shoes | kind mules"


def речі(*номери):
    return [Річ(н, f"Мюлі {н}", (ФОТО,), "Нові мюлі", {"Колір": "чорний"}) for н in номери]


def тексти(блоки):
    return "\n".join(б["text"] for б in блоки if б["type"] == "text")


class Модель:
    def __init__(self, *відповіді):
        self.відповіді, self.виклики = list(відповіді), []

    def __call__(self, стала, блоки):
        self.виклики.append((стала, блоки))
        return self.відповіді.pop(0)


class ЗапитЗапису(unittest.TestCase):
    def test_стала_частина_має_правила_корпусу_й_питання(self):
        """Номери рядків у `правила_запису.json` дають саме перевірені розділи; корпус зсунувся — тут видно де."""
        self.assertIn(таблиця.текст(), стала_частина())
        self.assertGreater(len(стала_частина()), 3 * len(таблиця.текст()))

    def test_зсунутий_розділ_не_йде_в_запит_мовчки(self):
        тема, від, до, відбиток = запит_запису._ПРАВИЛА["woman"]["розділи"][0]
        with self.assertRaises(запит_запису.ПравилаЗмінились):
            запит_запису._розділ(тема, від + 1, до + 1, відбиток)

    def test_порція_одним_запитом(self):
        модель = Модель("= 1\nрядок\n= 2\nрядок")
        with mock.patch.object(запит_запису, "повторний_запит", return_value=None):
            записи = записати(речі("1", "2"), модель)
        (стала, блоки), = модель.виклики
        self.assertEqual(стала, стала_частина())
        self.assertEqual(sum(б["type"] == "image" for б in блоки), 2)
        self.assertIn("The shop's words: Нові мюлі", тексти(блоки))
        self.assertIn("Item 2, photo 1:", тексти(блоки))
        self.assertEqual(записи["2"], {"редакція": таблиця.РЕДАКЦІЯ, "рядки": "рядок"})

    def test_перепитує_раз_і_лише_про_речі_з_вадами(self):
        перша = f"= 1\n{ПОВНИЙ} | character вигадане\n= 2\n{ПОВНИЙ}"
        модель = Модель(перша, "= 1\ncharacter restrained")
        бракує = запит_запису.бракує
        with mock.patch.object(запит_запису, "бракує", lambda р, з: "character" in з["рядки"] and бракує(р, з)):
            записи = записати(речі("1", "2"), модель)
        self.assertEqual(len(модель.виклики), 2)
        друге = тексти(модель.виклики[1][1])
        self.assertIn("`character` — the word «вигадане» is not in the list", друге)
        self.assertNotIn("Item 2.", друге)
        self.assertEqual(записи["1"]["рядки"], f"{ПОВНИЙ} | character вигадане")
        self.assertEqual(зі_збереженого(записи["1"])["character"].слова, ("restrained",))
        self.assertNotIn("доповнення", записи["2"])

    def test_річ_про_яку_модель_змовчала_запису_не_має(self):
        self.assertEqual(list(запит_запису.прийняти(f"= 1\n{ПОВНИЙ}", речі("1", "2"))), ["1"])

    def test_зібрана_сторінка_має_ті_самі_правила(self):
        """Тем корпусу у вантажі нема: розділи їдуть текстом, і сталий початок від цього той самий до знака."""
        вантаж = {с: json.loads(запит_запису.правила_для_вантажу(с)) for с in СТАТІ}
        тут = [стала_частина(с) for с in СТАТІ]
        with mock.patch.object(запит_запису, "_ПРАВИЛА", вантаж), mock.patch.object(запит_запису.Path, "with_name") as файл:
            self.assertEqual([стала_частина.__wrapped__(с) for с in СТАТІ], тут)
        файл.assert_not_called()


class ЇїРіч(unittest.TestCase):
    """Міст сторінки: `річ_з_фото` з «запис»."""
    РЕЧІ = [{"ід": "own-1", "назва": "мої чорні мюлі", "слова": "зручні", "фото": ["ф1"]},
            {"ід": "own-2", "назва": "біла сорочка"}]
    ПЕРША = f"= 1\n{ПОВНИЙ}\n= 2\nphotos show not visible\nplace top | kind shirt"

    def міст(self, **дані):
        return json.loads(річ_з_фото(json.dumps({"опис_фото": "запис", "речі": self.РЕЧІ, **дані}, ensure_ascii=False)))

    def test_запит_починає_стала_частина_з_межею_кешу(self):
        стала, *решта = self.міст()["блоки"]
        self.assertEqual((стала["text"], стала["cache_control"]), (стала_частина(), {"type": "ephemeral", "ttl": "1h"}))
        self.assertEqual([б for б in решта if б["type"] == "image"], [{"type": "image", "фото": "ф1"}])
        self.assertIn("Her words: зручні", тексти(решта))
        self.assertNotIn("The shop's words", тексти(решта))
        self.assertEqual(тексти(решта).count("There are no photos."), 1)

    def testбракує_питаємо_ще_раз_а_річ_без_фото_ні(self):
        перша = self.міст(відповідь_моделі=self.ПЕРША)
        self.assertIn("Item 1.", тексти(перша["блоки"][1:]))
        self.assertNotIn("Item 2.", тексти(перша["блоки"][1:]))
        друга = self.міст(записи=перша["записи"], відповідь_моделі="= 1\ndressiness everyday")
        self.assertNotIn("блоки", друга)
        self.assertEqual(друга["місця"], {"own-1": "взуття", "own-2": "верх"})
        self.assertEqual((перша["не_видно"], друга["не_видно"]), (["own-2"], ["own-2"]))
        self.assertEqual(зі_збереженого(друга["записи"]["own-1"])["dressiness"].слова, ("everyday",))
        self.assertEqual(друга["записи"]["own-2"], перша["записи"]["own-2"])

    def test_записи_кількох_порцій_одне_повторне_питання(self):
        перша, друга = ({"ід": f"own-{н}", "назва": "Мюлі", "фото": [f"ф{н}"]} for н in (1, 2))
        без = ПОВНИЙ.replace("dressiness", "dressines")
        записи = {}
        for річ in (перша, друга):
            записи |= json.loads(річ_з_фото({"опис_фото": "запис", "речі": [річ], "відповідь_моделі": f"= 1\n{без}"}))["записи"]
        разом = json.loads(річ_з_фото({"опис_фото": "запис", "речі": [перша, друга], "записи": записи}))
        self.assertEqual(разом["записи"], записи)
        самі = [б["text"] for б in разом["блоки"] if б["type"] == "text"]
        self.assertEqual([с.splitlines()[0] for с in самі if "Missing:" in с], ["Item 1. Мюлі", "Item 2. Мюлі"])

    def test_правила_окремо_той_самий_перший_блок(self):
        правила = json.loads(річ_з_фото({"опис_фото": "правила"}))["блоки"]
        запит = json.loads(річ_з_фото({"опис_фото": "запис", "речі": [{"ід": "1", "назва": "Мюлі"}]}))["блоки"]
        self.assertEqual(правила[0], запит[0])
        self.assertIn("cache_control", правила[0])

    def test_річ_про_яку_модель_змовчала_у_записах_відсутня(self):
        self.assertEqual(self.міст(відповідь_моделі="не бачу фото"), {"записи": {}, "місця": {}, "назви": {}, "не_видно": []})
        self.assertIn("помилка", json.loads(річ_з_фото({"опис_фото": "запис", "речі": [{"ід": "1", "назва": ""}]})))

    def test_назви_вона_не_дала_досить_фото(self):
        річ = [{"ід": "own-1", "фото": ["ф1"]}]
        запит = json.loads(річ_з_фото({"опис_фото": "запис", "речі": річ}))["блоки"]
        self.assertEqual(запит[1]["text"].splitlines()[0], "Item 1.")
        self.assertIn("she gave it no name", запит[1]["text"])
        self.assertNotIn("she named it herself", запит[1]["text"])
        вихід = json.loads(річ_з_фото({"опис_фото": "запис", "речі": річ, "відповідь_моделі": f"= 1\n{ПОВНИЙ}"}))
        self.assertEqual((вихід["місця"], вихід["назви"]), ({"own-1": "взуття"}, {"own-1": "мюлі"}))


if __name__ == "__main__":
    unittest.main()
