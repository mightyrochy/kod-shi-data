"""Речення опису й кандидати на прибирання (спільне для `кандидати.py` і `почистити.py`).

Ділення на речення й ключові слова — лише відбір кандидатів для малої моделі, а не рішення: прибирає речення модель
(`запит.txt`), і лише кандидата."""
import re

_МЕЖА = re.compile(r"((?<=[.!?])\s+(?=[A-Z\"“(]))")
_КАНДИДАТ = re.compile(
    r"\b(photo|photos|image|images|background|backdrop|mannequin|hanger|caption|translat\w*|watermark\w*|shown|"
    r"displayed|pictured|frame|studio|flat[- ]lay|laid|worn with|wears|wearing|paired|styling|not part of|model|props?|"
    r"surface|lighting|light makes|describ\w*)\b", re.I)


_ЗЙОМКА = re.compile(
    r"not part|separate|styling|styled|background|backdrop|surface|mannequin|hanger|caption|translat|lighting|lit\b|"
    r"watermark|props?\b|frame|describ|\bI'm\b|\bI'll\b|\bI\b|not (be )?included|not shown|not visible in|isn't part|"
    r"aren't part|not the item|photograph|shot\b|angle|view|pose|hair|model|wear(s|ing)? (it )?with|worn with|paired|"
    r"shown with|alongside|also wears|setting|studio|flat[- ]?lay|laid|lying|coil", re.I)


def частини(опис):
    """[речення, межа, речення, межа, …] — межі зберігаються, щоб абзаци лишились абзацами."""
    return _МЕЖА.split(опис.strip())


def речення(опис):
    return частини(опис)[::2]


def кандидат(речення_):
    return bool(_КАНДИДАТ.search(речення_))


def явно_зйомка(речення_):
    """Запобіжник: прибрати можна лише речення з явною ознакою зйомки чи чужої речі. Без неї речення лишається, хоч би
    обидва читання моделі й пропустили його."""
    return bool(_ЗЙОМКА.search(речення_))


def без(опис, номери):
    """Опис без речень `номери` (від 0); з двох меж навколо прибраного лишається ширша (абзац не зливається)."""
    ч = частини(опис)
    речення_, межі = ч[::2], ч[1::2]
    лишити = [і for і in range(len(речення_)) if і not in номери]
    if not лишити:
        return опис
    вихід = речення_[лишити[0]]
    for попереднє, і in zip(лишити, лишити[1:]):
        між = межі[попереднє:і]
        вихід += max(між, key=lambda м: (м.count("\n"), len(м))) + речення_[і]
    return вихід
