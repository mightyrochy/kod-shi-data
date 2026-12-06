"""Склад кожного запропонованого образу проти пулу запиту: види, основа, обов'язкові види."""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import обміни as О
ВСЕ = collections.Counter()
for с in О.сцени() + ["S:" + x for x in О.сцени(О.SONNET)]:
    т = os.path.join(О.SONNET, с[2:]) if с.startswith("S:") else os.path.join(О.ПРОГІН, с)
    for x in О.обміни(т):
        if x["вид"] != "складання":
            continue
        б = x["тіло"]; c = б["pool"]["cols"]; k = c.index("kind")
        види = {р[0]: р[k] for р in б["pool"]["rows"]}
        треба = set(б.get("required_kinds") or [])
        д = О.json_відповіді(x["відповідь"])
        if not isinstance(д, dict):
            print(с, x["н"], "не json", x["стоп"]); continue
        лік = collections.Counter()
        for о in д.get("outfits", []):
            вв = [види.get(і, "НЕ_В_ПУЛІ") for і in о.get("items", [])]
            основа = "dress" in вв or "set" in вв or ("top" in вв and "bottom" in вв)
            бракує = треба - set(вв)
            поза = вв.count("НЕ_В_ПУЛІ")
            дод = [a.get("kind") for a in о.get("additions", []) or []]
            ключ = ("ціле" if основа and not бракує and not поза else
                    "+".join(filter(None, ["без_основи" if not основа else "", ("без_" + ",".join(sorted(бракує))) if бракує else "", "поза_пулом" if поза else ""])))
            лік[ключ] += 1
            if not основа:
                лік["без_основи: є top" if "top" in вв else "без_основи: є bottom" if "bottom" in вв else "без_основи: ні top, ні bottom"] += 1
            if дод and (not основа or бракує):
                лік["брак у additions"] += 1
            лік["речей_" + str(len(вв))] += 0
            лік["речей_всього"] += len(вв)
            лік["образів"] += 1
        print(с, x["н"], "retry" in б, dict(лік))
        if not с.startswith("S:"):
            ВСЕ.update(лік)
print("УСІ МІСЦЕВІ", dict(ВСЕ))
