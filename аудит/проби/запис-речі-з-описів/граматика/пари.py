"""Ті самі 44 пари з #6011 та додаткові варіанти з іншим порядком слів."""
from collections import Counter
from аналіз import мережа, дерево
from граматика import звязки


def пари():
    for річ in ("jacket", "dress", "bag", "sweater"):
        for колір in ("white", "yellow", "purple"):
            for тип, тло, вступ in (("тло", "backdrop", ""), ("сусідня річ", "scarf", "featured ")):
                for інший in (False, True):
                    def текст(а, б):
                        перша = f"the {вступ}{річ} is {а}"
                        друга = f"the {тло} is {б}"
                        частини = [друга, перша] if інший else [перша, друга]
                        return " and ".join(частини).capitalize() + "."
                    yield тип, інший, (річ, "black", False), (тло, "black", False), (
                        текст("black", колір), текст(колір, "black"))
            for інший in (False, True):
                def частини(а, б):
                    тіло, кант = f"a {а} body", f"{б} edging"
                    пара = [кант, тіло] if інший else [тіло, кант]
                    return f"The {річ} has " + " and ".join(пара) + "."
                yield "частина", інший, ("body", "black", False), ("edging", "black", False), (
                    частини("black", колір), частини(колір, "black"))
        for інший in (False, True):
            форма = f"On this {річ} a zipper is {{}}visible." if інший else f"A zipper is {{}}visible on this {річ}."
            yield "заперечення", інший, ("zipper", "visible", False), ("zipper", "visible", True), (
                форма.format(""), форма.format("not "))
            def речі(а, б):
                одне, друге = f"the {річ} has {а}", f"the skirt has {б}"
                return " and ".join([друге, одне] if інший else [одне, друге]).capitalize() + "."
            yield "належність", інший, (річ, "zipper", False), ("skirt", "zipper", False), (
                речі("a zipper", "buttons"), речі("buttons", "a zipper"))


def факти(вузли):
    return {(вузли[а][2].lower(), вузли[б][2].lower(), bool(м)) for а, тип, б, _, м in звязки(вузли)
            if тип in ("amod", "compound", "acomp", "dobj", "attr")}


if __name__ == "__main__":
    набір = list(пари())
    тексти = list(dict.fromkeys(т for *_, пара in набір for т in пара))
    розбори = {д.text: факти(дерево(д)) for д in мережа().pipe(тексти)}
    рах = Counter()
    for тип, інший, перша, друга, (т, у) in набір:
        а, б = розбори[т], розбори[у]
        успіх = перша in а and друга not in а and друга in б and перша not in б
        рах[інший, тип, "пар"] += 1
        рах[інший, тип, "обидві"] += успіх
    for інший in (False, True):
        for тип in sorted({тип for тип, *_ in набір}):
            print("зміна" if інший else "початкові", тип, рах[інший, тип, "обидві"], рах[інший, тип, "пар"])
