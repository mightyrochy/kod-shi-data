"""Чесна мова картки й розмови: як казати причину й чого не обіцяти. Корпус тримає це десятком правил, а стилістці
досить трьох слів.

T6-4 — т6 §4.1–§4.3 і K-IO-04: що саме в речі робить обіцяне, що воно робить і за якої умови; слабке — разом із тим, що з
ним зробити. K-SIG-01 — чого не знаємо: у ньому ж R-PSY-02, т5 Т5-3, т8 §E.1 (статус, упевненість, дія кольору), K-REG-04 і
K-SYS-07 (мода: лише датоване, а його несе тільки відповідь на її питання — `розмова`), R-TYP-04 (ярлик постаті чи барв), K-SIZ-02 (чи сяде). Самої відмови теж не
оголошує: вона питала про річ. R-PP-01 — у ньому ж R-PP-08, R-PP-09 і K-KOH-03: враження на інших — лише коли вона його
хоче, як можливе й як варіант.

Приходять щодня й кожному образу: так пишеться кожне пояснення, від дня чи речей це не залежить. Вибір дістає їх теж, бо
його `why` стає фактом картки (`запит.межа_картки`, `stylist_choice`). Ті самі слова — у відповіді розмови про річ чи
тему її питання (другий запит `judge_item`, `запит.запит_розмови`): там пояснення пише та сама стилістка."""
from . import ВИБІР, ОПИС, РОЗМОВА, Слово

_ПОЯСНЕННЯ = (ВИБІР, ОПИС, РОЗМОВА)

СЛОВА = (
    Слово("T6-4",
          "Give each reason in full: which visible feature of the piece does it, what it does, for which fact of her day, words "
          "or aim, and under what condition if it holds only under one. Name a weak point only with what she can do about it. "
          "Never cite a rule.",
          запити=_ПОЯСНЕННЯ),
    Слово("K-SIG-01",
          "Confidence, status, effect on mood, looking expensive, fit and being in fashion, past a dated note given here, "
          "cannot be known. Neither claim them nor announce that you will not: say what is visible in the piece and what it gives her. No figure or "
          "colour type; her body has no flaws.",
          запити=_ПОЯСНЕННЯ),
    Слово("R-PP-01",
          "Say how a look may be read only when she wants an impression: as a possibility, for the people, place and occasion "
          "she named, and as an option she can decline. If she does not, say nothing of what people will think.",
          запити=_ПОЯСНЕННЯ),
)
