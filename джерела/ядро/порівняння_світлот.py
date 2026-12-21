"""K-CON-01: порівняння світлот за трьома незалежними глибинами портрета."""
from колір_простір_надійність import MIN_TO_EMIT
from колорит_коду import ГЛИБИНА_ВОЛОССЯ, ГЛИБИНА_ОЧЕЙ, ГЛИБИНА_ШКІРИ

_СТУПЕНІ = {"skin": ГЛИБИНА_ШКІРИ, "hair": ГЛИБИНА_ВОЛОССЯ, "eyes": ГЛИБИНА_ОЧЕЙ}
_СВІТЛІ = {"light", "very_light"}
_ТЕМНІ = {"deep", "very_deep"}


def підстава(особа):
    """Кожна риса має підтриману глибину. Її слово має власне джерело."""
    глибини = {}
    for ключ, ступені in _СТУПЕНІ.items():
        риса = особа.get(ключ) or {}
        глибина = риса.get("depth") or {}
        джерело = глибина.get("source")
        стан = глибина.get("status")
        її = (джерело, стан) == ("self_report", "self_report")
        # Загальний стан кольору риси описує вимір або сім’ю, а глибина має власний стан.
        оцінка = (джерело, стан) == ("model_code", "estimate")
        if (риса.get("re_measure") or not (її or оцінка) or глибина.get("value") not in ступені
                or (глибина.get("confidence") or 0) < MIN_TO_EMIT):
            return None
        значення = глибина["value"]
        група = "light" if значення in _СВІТЛІ else "dark" if значення in _ТЕМНІ else "middle"
        глибини[ключ] = {**глибина, "band": група}

    групи = {г["band"] for г in глибини.values()}
    if {"light", "dark"} <= групи:
        напрям = "different_first"
    elif групи in ({"light"}, {"dark"}):
        напрям = "similar_first"
    else:
        напрям = "compare"
    return {"depths": глибини, "direction": напрям}
