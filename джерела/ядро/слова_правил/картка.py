"""Чесна мова картки й розмови: як казати причину й чого не обіцяти. Корпус тримає це десятком правил, а стилістці
досить трьох слів.

T6-4 — т6 §4.1–§4.3 і K-IO-04: що саме в речі робить обіцяне, що воно робить і за якої умови; слабке — разом із тим, що з
ним зробити. K-SIG-01 — чого не знаємо: у ньому ж R-PSY-02, т5 Т5-3, т8 §E.1 (статус, упевненість, дія кольору), K-REG-04 і
K-SYS-07 (мода: лише датоване, а його несе тільки відповідь на її питання — `розмова`), R-TYP-04 (ярлик постаті чи барв),
K-SIZ-02 (чи сяде), K-OUT-16 (чи не змерзне: видно, що річ закриває й чим утеплена). Самої відмови теж не оголошує: вона питала про річ. R-PP-01 — у ньому ж R-PP-08, R-PP-09 і K-KOH-03: враження на інших — лише коли вона його
хоче, як можливе й як варіант.

Приходять щодня й кожному образу: так пишеться кожне пояснення, від дня чи речей це не залежить. Вибір дістає їх теж, бо
його `why` стає фактом картки (`запит.межа_картки`, `stylist_choice`). Ті самі слова — в кожній відповіді розмови
(`запит.запит_розмови`): там пояснення пише та сама стилістка."""
from . import ВИБІР, ОПИС, РОЗМОВА, Слово

_ПОЯСНЕННЯ = (ВИБІР, ОПИС, РОЗМОВА)

СЛОВА = (
    Слово("T6-4",
          "A reason says what in the piece does it and what that gives her on this day; add a condition only when it holds "
          "under no other. Say it in short plain sentences, one thought each. Name a weak point only with what she can do "
          "about it. Never cite a rule.",
          запити=_ПОЯСНЕННЯ),
    Слово("K-SIG-01",
          "Confidence, status, mood, looking costly, fit and staying warm cannot be known, nor fashion past a dated note given "
          "here. Do not claim or announce it: say what is visible in the piece and what it gives her. No figure or colour "
          "type; her body has no flaws.",
          запити=_ПОЯСНЕННЯ),
    Слово("R-PP-01",
          "Say how a look may be read only when she wants an impression: as a possibility, for the people, place and occasion "
          "she named, and as an option she can decline. If she does not, say nothing of what people will think.",
          запити=_ПОЯСНЕННЯ),
)
