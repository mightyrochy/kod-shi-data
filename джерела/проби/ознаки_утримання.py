"""Оцінка не проходить порогів; утримання не є нулем, нульовий вимір є фактом."""
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import face_features as Ф
import колір_простір_перетворення as С
import колір_простір_риси
import вибір_дня as В


def main():
    """Звіряє контракт утримання, фізичний контроль та звірку причини без факту."""
    F = колір_простір_риси.features(С.hx("#aa9977"), С.hx("#aa9977"), С.hx("#5e775e"), джерело="model_hex")
    with patch.object(Ф, "рівень_контрасту", side_effect=AssertionError("поріг оцінки")):
        for назва in ("контраст", "очі", "шкіра", "волосся", "очі_кільце"):
            о = Ф.ознака_палітри(F, назва)
            assert not о["доступно"] and о["значення"] is None and о["джерело"] == "оцінка моделі"
        assert Ф.ознаки(F)["контраст"]["value_gap"] is None
    слова = {"метал": "срібло"}
    о = В.особа(F, слова)
    assert о["undertone"]["available"] and о["undertone"]["source"] == "self_report"
    assert "contrast" not in о and not о["eyes"]["available"]
    F["_meta"]["protocol"] = "spectro"
    к = Ф.ознака_палітри(F, "контраст")
    assert к["доступно"] and к["значення"] == 0 and к["рівень"] == "низький"
    for доступно, сім_ї, очікування in ((False, ["green"], False), (True, None, False), (True, [], True)):
        риса = dict(available=доступно, families=сім_ї)
        assert В.ЗВІРКА_ПРИЧИН["why_her_hair"]("scheme", None, {"особа": {"hair": риса}})[0] == очікування
    assert Ф.підтон_палітри(F, самозвіт={"метал": "срібло"})["доступно"]
    print("утримання перед порогами, самозвіт, зміна джерела, нульовий вимір і причина: пройдено")


if __name__ == "__main__":
    main()
