"""Порівняння світлоти нейтралей за окремим свідченням про глибину волосся."""
from functools import cache

from колір_простір_надійність import MIN_TO_EMIT
from .відтінки import ВІДТІНКИ
from .кольори_схеми import СХЕМИ, нейтраль_коду, світлота_коду
from .палітра_дня import кольори_вибору


def підстава(особа):
    волосся = особа["hair"]
    глибина = волосся.get("depth") or {}
    якщо_її = глибина.get("status") == "self_report" and глибина.get("source") == "self_report"
    оцінка = (глибина.get("status") == "estimate" and глибина.get("source") == "model_code"
              and волосся.get("available") is True and волосся.get("status") != "withheld")
    if (волосся.get("re_measure") or not (якщо_її or оцінка)
            or (глибина.get("confidence") or 0) < MIN_TO_EMIT):
        return None
    напрям = {"very_light": "світлі", "light": "світлі", "deep": "темні", "very_deep": "темні"}.get(глибина.get("value"))
    return {"depth": глибина, "lightness": напрям} if напрям else None


def світлота_нейтралі(код):
    return світлота_коду(код) if нейтраль_коду(код).роль == "так" else None


@cache
def схеми_нейтралі(код):
    """Здійсненні схеми для словникової нейтралі як основи."""
    вибір = {"база": код, "база_hex": ВІДТІНКИ[код]["hex"]}
    return tuple(с for с in СХЕМИ if кольори_вибору(с, вибір) is not None)
