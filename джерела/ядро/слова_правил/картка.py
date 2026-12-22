"""Чесна мова картки й розмови: як казати причину й чого не обіцяти. Корпус тримає це десятком правил, а стилістці досить двох слів.

T6-4 — т6 §4.1–§4.3 і K-IO-04: що саме в речі робить обіцяне, що воно робить і за якої умови; слабке — разом із тим, що з
ним зробити. K-SIG-01 — у ньому ж R-PP-01, R-PP-08, R-PP-09, R-PSY-02, т5 Т5-3, т8 §E.1 (враження, статус, упевненість, дія
кольору), K-REG-04 і K-SYS-07 (мода: датованого джерела нема), R-TYP-04 (ярлик постаті чи барв), K-SIZ-01, K-SIZ-02 і
K-SHO-15 (чи сяде).

Приходять щодня й кожному образу: так пишеться кожне пояснення, від дня чи речей це не залежить. Вибір дістає їх теж, бо
його `why` стає фактом картки (`запит.межа_картки`, `stylist_choice`). Ті самі два слова — у відповіді розмови про річ чи
тему її питання (другий запит `judge_item`, `запит.запит_розмови`): там пояснення пише та сама стилістка."""
from . import ВИБІР, ОПИС, РОЗМОВА, Слово

_ПОЯСНЕННЯ = (ВИБІР, ОПИС, РОЗМОВА)

СЛОВА = (
    Слово("T6-4",
          "Give each reason in full: which visible feature of the piece does it, what it does, and for which fact of her day, "
          "words or aim. Name a weak point only together with what she can do about it. Never cite a rule.",
          запити=_ПОЯСНЕННЯ),
    Слово("K-SIG-01",
          "Promise nothing unproven: confidence, status, what people will think, what a colour makes them feel, that a piece "
          "looks expensive or cheap, is in fashion now or will fit. No figure or colour type; her body has no flaws.",
          запити=_ПОЯСНЕННЯ),
)
