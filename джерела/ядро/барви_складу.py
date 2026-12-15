"""Один запис видимих кольорів і обраної палітри для перевірок теми 2."""
from dataclasses import dataclass, field

from .відтінки import блок as registered, межі
from .поняття import НЕВІДОМО as UNKNOWN


@dataclass(frozen=True)
class Висновок:
    """Певна причина має власних адресатів. Брак іншого виміру її не скасовує."""
    іди: tuple = ()
    брак: tuple = ()
    стосується: bool = True
    факти: dict = field(default_factory=dict)

    def стан(self):
        if self.іди:
            return {"стан": "суджено"}
        if self.брак:
            return {"стан": "немає_входу", "поле": ", ".join(dict.fromkeys(self.брак))}
        return {"стан": "суджено" if self.стосується else "нема_чого"}


def відтінок(код):
    """Слово моделі дає межі всієї ділянки кольору."""
    return {"колір_тип": "інтервал", "колір_не_вимір": {"вікно": межі((код,)), "свідок": "model_word"}}


def кольори(річ):
    """Усі відтінки запису, можливі відтінки непевного запису або вимір."""
    колір = річ.поля.get("колір")
    if not колір:
        return ()
    значення = колір.значення
    if isinstance(значення, dict):
        if коди := значення.get("відтінки"):
            return tuple(відтінок(код) for код, _ in коди)
        if значення.get("lab"):
            return ({"колір_тип": "вимір", "lab": значення["lab"]},)
    if isinstance(колір.межі, dict):
        if коди := колір.межі.get("відтінки"):
            return tuple(відтінок(код) for код in коди)
        if вікно := колір.межі.get("вікно"):
            return ({"колір_тип": "інтервал", "колір_не_вимір": {"вікно": вікно, "свідок": "shop_word"}},)
    return ()


def обрана(ситуація):
    """Тимчасова гілка добору не встановлює особисту палітру."""
    план = getattr(ситуація, "план_палітри", None) or {}
    спец = план.get("спец") or {}
    if not спец.get("слоти") or (план.get("дані") or {}).get("default_branch"):
        return {}
    return спец.get("палітра_практична") or {}


@dataclass(frozen=True)
class Барви:
    палітра: dict
    видимість: dict
    кольори: dict
    поза_каталогом: int

    @property
    def вікна(self):
        return self.палітра.get("вікна")

    @property
    def контраст(self):
        return self.палітра.get("контраст_рівень")


def складу(речі, день, поза_каталогом, вдягнено):
    from .величини.третя_річ import видимість_речей

    палітра = обрана(день.ситуація)
    видимість = видимість_речей(речі, вдягнено, врахувати_розстебнутий_шар=False)
    записи = {р.ід: кольори(р) for р in речі if видимість[р.ід] != "ні"} if палітра else {}
    return Барви(палітра, видимість, записи, поза_каталогом)


def placements(item):
    """Bind evidence by shade, not by palette order. Item shares are totals, never per-part estimates."""
    facts = item.код or {}
    rows = getattr(facts.get("colour_placements"), "значення", None)
    palette = getattr(facts.get("colour"), "значення", None)
    if not isinstance(rows, (tuple, list)):
        return ()
    shares = {entry["shade"]: entry.get("share") for entry in palette} if isinstance(palette, (tuple, list)) else {}
    bound = []
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("part"), str) or not isinstance(row.get("role"), str):
            continue
        if row["role"] in (UNKNOWN, "none") or row["part"] in (UNKNOWN, "none"):
            continue
        entry = {"part": row["part"], "role": row["role"]}
        shade = row.get("shade") or row.get("name")
        key = registered(shade) if isinstance(shade, str) else None
        if key is not None:
            entry["shade"] = key
            if shares.get(key) is not None:
                entry["item_share"] = shares[key]
        else:
            name = row.get("name") or shade
            if not isinstance(name, str) or name in ("unknown", UNKNOWN, "none"):
                continue
            entry["name"] = name
        share = row.get("share")
        if type(share) in (int, float) and 0 < share <= entry.get("item_share", 1):
            entry["share"] = share
        elif share is not None and share != UNKNOWN:
            entry["invalid_share"] = True
        if entry not in bound:
            bound.append(entry)
    return tuple(bound)


def print_shares(item, palette):
    """Return guaranteed print areas only if unassigned area cannot change the winner."""
    rows = placements(item)
    if not rows:
        return [entry["share"] for entry in palette]
    pattern_parts = {row["part"] for row in rows if row["role"] == "motif"}
    shares = {entry["shade"]: entry["share"] for entry in palette}
    groups = {}
    for row in rows:
        if row.get("invalid_share"):
            return None
        printed = row["role"] == "motif" or (
            row["role"] == "ground" and (row["part"] == "body" or row["part"] in pattern_parts))
        shade = row.get("shade")
        if printed and shade not in shares:
            return None
        groups.setdefault(shade, []).append((printed, row.get("share")))
    bounds = []
    for shade, total in shares.items():
        uses = groups.get(shade, ())
        if not uses:
            bounds.append((0, total))
        elif all(area is None for _, area in uses):
            # Only a role is given. A shade shared with trim has no known split.
            bounds.append((total if all(p for p, _ in uses) else 0,
                           total if any(p for p, _ in uses) else 0))
        else:
            included = round(sum(area for printed, area in uses if printed and area is not None), 8)
            excluded = round(sum(area for printed, area in uses if not printed and area is not None), 8)
            upper = round(total - excluded, 8)
            if included > upper:
                return None
            bounds.append((included, upper))
    lower = [minimum for minimum, _ in bounds]
    winner = max(range(len(lower)), key=lower.__getitem__)
    if any(upper >= lower[winner] for i, (_, upper) in enumerate(bounds) if i != winner):
        return None
    return lower
