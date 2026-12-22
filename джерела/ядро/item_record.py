"""English item records shared by the browser catalogue and saved wardrobe."""
from slots import КЛЮЧІ as SLOT_NAMES

from .картка_речі import розгорнути

SLOTS = {**SLOT_NAMES, "hair_accessory": "волосся", "other": "інше"}
SOURCES = {"photo": "фото", "code": "код", "catalogue": "каталог", "shop": "крамниця"}
STATES = {"unknown": "невідомо", "uncertain": "не_певний", "not_applicable": "не_стосується"}
KEYS = {
    "slot": "місце", "slot_source": "джерело_місця", "code": "код", "description": "опис",
    "complete": "повний_запис", "from_shop": "крамниця", "shop_says": "крамниця_каже",
    "part_sources": "джерела_частин", "shop_evidence": "підстави_крамниці",
    "errors": "збої", "why": "причини", "raw": "слова", "calls": "викликів",
    "part_records": "частини_запису", "shop_measurements": "мірки_крамниці", "card": "картка_речі",
}


def _reverse(mapping):
    return {value: key for key, value in mapping.items()}


SLOT_CODES = _reverse(SLOTS)
SOURCE_CODES = _reverse(SOURCES)
STATE_CODES = _reverse(STATES)
RECORD_KEYS = _reverse(KEYS)


def internal_slot(value):
    """Photo input uses the core slot. A later refresh receives the stored English slot."""
    return SLOTS.get(value, value) if isinstance(value, str) else value


def _value(value, field, states, slots):
    if isinstance(value, str):
        if field == "slot":
            return slots.get(value, states.get(value, value))
        return states.get(value, value)
    if isinstance(value, list):
        return [_value(entry, field, states, slots) for entry in value]
    if isinstance(value, dict):
        # The candidates for an uncertain slot are slots as well.
        return {states.get(key, key): _value(entry, field if key in states else key, states, slots)
                for key, entry in value.items()}
    return value


def _record(record, encode):
    keys, slots, states, sources = ((RECORD_KEYS, SLOT_CODES, STATE_CODES, SOURCE_CODES)
                                   if encode else (KEYS, SLOTS, STATES, SOURCES))
    result = {}
    for key, value in record.items():
        target = keys.get(key, key)
        name = target if encode else key
        if name in ("slot", "code", "shop_says"):
            value = _value(value, name, states, slots)
        elif name == "description" and isinstance(value, str) and value in states:
            value = states[value]
        elif name == "slot_source" and isinstance(value, str):
            value = sources.get(value, value)
        elif name in ("part_sources", "part_records") and isinstance(value, list):
            value = [_record(part, encode) if isinstance(part, dict) else part for part in value]
        elif name == "kind":
            value = _value(value, name, states, slots)
        # Preserve source descriptions, literal size labels, errors and raw model replies.
        result[target] = value
    return result


def encode(record):
    return _record(record, True) if isinstance(record, dict) and ("код" in record or "картка_речі" in record) else record


def decode(record):
    """Old saved items already use the core format."""
    if isinstance(record, dict) and ("code" in record or "card" in record):
        record = _record(record, False)
    return розгорнути(record)


GARMENT_SLOTS = frozenset(SLOTS[name] for name in ("dress", "top", "bottom", "outerwear", "set"))
BODY_REFERENCES = {"length": "hem", "sleeve_length": "cuff", "fit": "fit", "fit_zones": "fit",
                   "rise": "waistband"}


def body_evidence(value):
    """Only the vision pass can say which references are visible on this item."""
    if not isinstance(value, list):
        return []
    return sorted({v for v in value if isinstance(v, str) and v in BODY_REFERENCES.values()})


def photo_kind_if_missing(code, slot, photo_kind):
    """Keep a known visual type when the second vocabulary is narrower than the wearing slot."""
    from slots import ДВОСЛОТОВІ_ТИПИ as flexible
    from .запис import зведений_вид as canonical, місця_виду as slots

    if code.get("kind") not in (None, "unknown", STATES["unknown"]) or not isinstance(photo_kind, str):
        return code
    kind = canonical(photo_kind)
    if kind and (slot in slots(kind) or SLOT_CODES.get(slot) in flexible.get(photo_kind, ())):
        return dict(code, kind=kind)
    return code
