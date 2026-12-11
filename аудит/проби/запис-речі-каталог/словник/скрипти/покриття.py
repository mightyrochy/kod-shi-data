"""Покриття поля фразами словника: на кожне входження головного слова — найдовша фраза з кодом перед ним і після."""
import os, json, sys, collections
ТЕКА = os.environ.get("ТЕКА_СЛОВНИКА", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "дані"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import фрази as Ф
def коди_опису(текст, голови, к):
    """{код чи кортеж кодів-кандидатів} з найдовших фраз, яким словник дав значення."""
    вихід, група = set(), {}
    for бік, ф in Ф.фрази_опису(текст, голови):
        група.setdefault((бік, ф.split(" ")[-1] if бік == "перед" else ф.split(" ")[0]), []).append(ф)
    # фрази одного входження йдуть від найдовшої до найкоротшої (перед — від далекого початку, після — від довгого кінця)
    for (_, _), фр in група.items():
        for ф in фр:
            в = к.get(ф)
            if в:
                вихід.add(в if isinstance(в, str) else tuple(sorted(в)))
                break
    return вихід
if __name__ == "__main__":
    м = json.load(open("джерела/ядро/дані/мітки_речі.json", encoding="utf-8"))["поля"]
    ост = {}
    for р in map(json.loads, open(sys.argv[1], encoding="utf-8")):
        ост[р["ід"]] = р
    зап = [р["запис"] for р in ост.values() if р["статус"] == "ok"]
    for поле, голови in Ф.ГОЛОВИ.items():
        к = json.load(open(f"{ТЕКА}/{поле}_коди.json"))
        де = set(м[поле]["де"])
        свої = [з for з in зап if isinstance(з.get("місце"), str) and з["місце"] in де]
        л = collections.Counter()
        for з in свої:
            к_ = коди_опису(з["опис"], голови, к)
            одн = {в for в in к_ if isinstance(в, str)}
            л["жодної" if not к_ else "один код" if len(к_) == 1 and одн else "лише розмита" if len(к_) == 1 else
              "кілька, з них один певний" if len(одн) == 1 else "різні певні" if len(одн) > 1 else "кілька розмитих"] += 1
        print(поле, len(свої), dict(л))
