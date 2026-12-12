"""Фото оцінки і розмови дають опис, адреси речей ставить код. Запуск із джерела."""
import json
import sys
sys.path.insert(0, ".")

import оцінка_образу as оцінка
import річ_з_фото as розмова


def перевірити():
    """Звіряє запит і відповідь, включно з кількома речами на одному кадрі та історичним записом."""
    фото = [{"ід": "ф4"}, {"ід": "ф5"}]
    запит = json.loads(оцінка.промпт_речей(фото))
    чат = json.loads(розмова.промпт_фото(фото))
    поля = запит["answer_schema"]["items"][0]
    спільні = чат["answer_schema"]["items"][0]
    assert поля.get("description") == спільні["description"]
    assert set(поля) == set(спільні) - {"owner"} | {"in_outfit"}
    assert set(запит["codes"]) == set(чат["codes"]) - {"owner"}

    def прочитати(*речі):
        return оцінка.речі_з_відповіді(json.dumps({"items": речі}), фото)

    перша = dict(photo="ф4", name="A", description="  First.  ", in_outfit=True, color="black",
                 frame=dict(left=50, top=100, right=300, bottom=500))
    друга = dict(photo="ф4", name="B", description="Second.", in_outfit=False)
    третя = dict(photo="ф4", name="C", description="Third.", in_outfit="unknown")
    відповідь = прочитати(перша, dict(перша), друга, третя, dict(друга, photo="ф6"))
    речі = відповідь["речі"]
    assert [р["ід"] for р in речі] == ["ф4", "ф4·2", "ф4·3"]
    assert [р["опис"] for р in речі] == ["First.", "Second.", "Third."]
    assert [р["в_образі"] for р in речі] == [True, False, None]
    assert речі[0]["рамка"] and not речі[0].get("колір")
    assert відповідь["без_речей"] == ["ф5"] and відповідь["незнайомі"] and відповідь["нотатки"]
    архів = прочитати(dict(photo="ф4", color="black"))["речі"][0]
    assert архів["колір"] and not архів.get("мітки_речі")
    хибна = оцінка.речі_з_відповіді(
        json.dumps({"items": [dict(photo="ф4", color="black", in_outfit="maybe")]}), фото, з_описами=True)
    річ = хибна["речі"][0]
    assert хибна["нотатки"] and річ["в_образі"] is None and not річ["опис"]
    assert not річ.get("колір") and not річ.get("мітки_речі")
    print("Оцінка прийняла окремі описи, відкинула дубль і чуже фото, прочитала архів.")


if __name__ == "__main__":
    перевірити()
