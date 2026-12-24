"""Її річ зі слідами носіння, які вона підтвердила сама (K-MAT-05, теми 1 і 4): катишки, розтягнуте, стоптаний підбор псують
охайність за будь-якого складу. Позначка в рядку речі доходить складанню й вибору, а картка має свій факт
(`запит._сліди_носіння`); пулу вона не змінює: річ її, і чи вдягти її, вирішує вона. На ділову чи врочисту нагоду — ще й що з цим робити."""
from . import Позначка
from .умови import нагода

СЛІДИ = {"pilling": "pilling", "stretched": "stretched out", "worn_heels": "worn-down heels", "scuffed": "scuffed"}
_ОХАЙНО = нагода("work", "job_interview", "formal_event", "wedding_guest", "celebration", "theatre", "mourning", "church")


def _має(слід):
    return lambda _д, річ: слід in (річ.сліди or ())


СЛОВА = ()
ПОЗНАЧКИ = (
    *(Позначка("K-MAT-05", f"she says it is {слово}" if код != "worn_heels" else f"she says it has {слово}", _має(код))
      for код, слово in СЛІДИ.items()),
    Позначка("K-MAT-05", "too worn for this day unless repaired",
             lambda д, річ: bool(річ.сліди) and _ОХАЙНО(д, (річ,))),
)
