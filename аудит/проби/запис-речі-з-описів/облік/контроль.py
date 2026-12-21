"""Контрольні описи проби «облік» (#6473): правду задано побудовою, судді нема.

Кожен опис — короткий текст, складений із частин, які переставлено: чия барва, на якій частині паєтки, де кишеня, чого не
видно, що належить іншій речі кадру. Поруч — що мусить стояти в записі й чого стояти не може.
"""
КОЛЬОРИ = [("black", "white"), ("burgundy", "cream"), ("navy blue", "red")]


def тексти():
    н = 0
    for а, б in [*КОЛЬОРИ, *[(б, а) for а, б in КОЛЬОРИ]]:
        yield f"комір-{н}", "сукня", (
            f"The item is a knee-length A-line dress in a smooth matte woven fabric. The dress is {а}. It has a pointed "
            f"{б} collar and {б} cuffs, long sleeves and a row of small buttons down the front to the waist. There is no "
            "print."), {"основа": а, "деталь": б}
        yield f"взуття-{н}", "взуття", (
            f"The item is a pair of lace-up ankle boots. The upper is {а} suede with a soft matte nap. The chunky rubber "
            f"sole is {б}, with deep lugs. The toe is round and closed, the heel is low and blocky, and the insole is not "
            "visible."), {"основа": а, "деталь": б}
        н += 1
    паєтки = [
        ("всюди", "The whole dress is covered in small overlapping silver sequins that sparkle.", "є, всюди"),
        ("поділ", "The satin has a soft liquid shine. A small patch of silver sequins sits at one corner of the hem.",
         "є, лише поділ"),
        ("блиск", "The smooth satin has a strong liquid shine that catches the light. The surface carries no sequins, beads "
                  "or other embellishment.", "нема"),
        ("рукави", "The body is matte crepe. The sheer mesh sleeves are scattered with sequins.", "є, лише рукави")]
    for ід, речення, правда in паєтки:
        yield f"паєтки-{ід}", "сукня", (
            f"The item is a grey fitted midi dress with a round neckline and long sleeves. {речення} It closes with a "
            "concealed zip at the back."), {"паєтки": правда}
    кишені = [
        ("бічні", "Two working pockets are set into the side seams; only their openings show.", "є, бічні шви"),
        ("обманка", "Two flaps sit at the hips, but they are purely decorative, with no pocket beneath.", "нема, клапани декоративні"),
        ("груди", "There is no pocket on the chest. The sides of the trousers are covered by the long jacket worn over them.",
         "невідомо: боків не видно"),
        ("нема", "The sides, front and back are plain, with no pockets anywhere.", "нема"),
        ("мовчить", "The fabric falls straight from the hips.", "опис мовчить")]
    for ід, речення, правда in кишені:
        yield f"кишені-{ід}", "низ", (
            f"The item is a pair of beige high-waisted wide-leg trousers in matte wool-look fabric, full length to the floor. "
            f"{речення} They fasten with a zip and a single button at the front."), {"кишені": правда}
    сховане = [
        ("рукав-під-жакетом", "верх", "The item is a white silk-look top with a deep V-neckline and thin lace trim along it. A "
         "black blazer worn over it hides the shoulders and arms, so whether the top has sleeves cannot be seen. The hem is "
         "tucked into jeans and is not visible.", "рукав і довжина невідомі; мереживо лише вздовж вирізу"),
        ("чужа-водолазка", "сукня", "The item is a brown faux-leather sleeveless midi dress with a deep V-neckline and a tie "
         "belt in the same fabric. It is worn over a cream ribbed turtleneck with long sleeves, which is a separate item.",
         "без рукавів, V; ні кремового, ні рубчика, ні довгого рукава"),
        ("пояс-на-кадрі", "верхній_шар", "The item is a camel straight wool-look coat, mid-calf length, with notched lapels and "
         "three buttons. The black leather belt seen at the waist of the trousers underneath is not part of the coat. Its "
         "back is not shown.", "пояса й чорного нема; спина невідома"),
        ("бік-взуття", "взуття", "The item is a black patent leather pump with a pointed toe, seen only from above. The heel "
         "and the sole cannot be seen from this angle.", "підбор і підошва невідомі")]
    for ід, місце, опис, правда in сховане:
        yield f"сховане-{ід}", місце, опис, {"правда": правда}
    for ід, (ж, ш) in enumerate((("jacket", "trousers"), ("trousers", "jacket"))):
        yield f"комплект-{ід}", "комплект", (
            f"The item is a two-piece set of a jacket and trousers. The {ж} is emerald green velvet with sequins along the "
            f"edges. The {ш} is plain black matte crepe with no embellishment. The trousers are wide-leg and reach the "
            "floor; the jacket is single-breasted with long sleeves and ends at the hip."), {"зелене з паєтками": ж, "чорне": ш}
