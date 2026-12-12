"""Два незалежні читання раніше виділених свідчень. Код порівнює адреси і відповіді."""
import hashlib
import json
from pathlib import Path

from ядро import запис
from ядро.поняття import НЕВІДОМО

ЗВІДКИ = ("tread_depth", "tread_direction", "sole_stiffness", "sole_construction", "resoleable")
КУДИ = ("tread", "groove_layout", "sole_flex", "sole_attachment", "resoling")
ВАРІАНТИ = (
    dict(s="smooth", r="ridged", l="lug"),
    dict(t="transverse", g="longitudinal", v="chevron", d="diagonal", c="circular", w="wavy", m="mixed"),
    dict(f="flexible", s="stiff", m="intermediate"),
    dict(g="cemented", s="stitched", w="welted", m="direct_moulded"),
    dict(y="yes", n="no"),
)
ВІДПОВІДІ = json.loads(Path(__file__).with_name("підошва.json").read_text())


def вхід(код):
    return [код.get(п) if код.get(п) not in ("none", НЕВІДОМО) else None for п in ЗВІДКИ]


def доповнити(р):
    if р["місце"] != "взуття":
        return
    код = р["код"]
    слова = вхід(код)
    if not any(слова):
        return
    адреса = hashlib.sha256(json.dumps(слова, ensure_ascii=False).encode()).hexdigest()
    разом, окремо = ВІДПОВІДІ[адреса]
    for з, п, в, а, б in zip(ЗВІДКИ, КУДИ, ВАРІАНТИ, разом, окремо, strict=True):
        if а != б or а == "x" or not код.get(з) or код[з] == НЕВІДОМО:
            continue
        if код.get(п) not in (None, НЕВІДОМО):
            continue
        крамниця = з in р["крамниця"]
        if not крамниця and "фото" not in запис.ПОЛЯ[п]["джерела"]:
            continue
        знач = в[а]
        if запис.поле_факту(п, знач, "взуття") != (знач, None):
            raise ValueError((п, знач))
        код[п] = знач
        if крамниця and п not in р["крамниця"]:
            р["крамниця"].append(п)
        р.setdefault("свідчення", {})[п] = {"поле": з, "відбиток": адреса}
