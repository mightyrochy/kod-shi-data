"""Фраза поля → код поля: один раз на список фраз (Haiku за підпискою), частинами по 120 фраз."""
import json, os, sys
ТЕКА = os.environ.get("ТЕКА_СЛОВНИКА", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "дані"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "скрипти"))
import прохід_каталог as Х
З = Х.З
Х.ПІДПИСКА["увімкнено"] = True
СИСТЕМНИЙ = ("You map short phrases cut from clothing descriptions to the codes of one field of a clothing table. "
             "Answer with one JSON object and nothing else.")
def відобразити(поле, фрази):
    картка = З._картка_поля(поле, таблиця=True)
    вихід = {}
    for поч in range(0, len(фрази), 120):
        шмат = фрази[поч:поч + 120]
        текст = (f"Field card:\n{картка}\n\nEach phrase below was cut from descriptions of single items around the word "
                 "that names this field. For each phrase give the code of this field that the phrase states on its own, "
                 "for any item it describes. When the phrase fits several codes of the card, give the list of those codes. "
                 "Give null when the phrase does not state this field at all: it names the part without its shape or "
                 "extent, or it is about something else.\n\nPhrases:\n"
                 + "\n".join(шмат) + '\n\nAnswer: {"<phrase>": "<code>" or ["<code>", ...] or null, ...} with every '
                 'phrase as a key.')
        облік = {"вх": 0, "кеш_зап": 0, "кеш_чит": 0, "вих": 0, "викликів": 0, "повторів": 0}
        в = json.loads(Х.чистий_json(Х.виклик_claude(СИСТЕМНИЙ, текст, (), облік)))
        вихід.update({ф: в.get(ф) for ф in шмат})
    return вихід
if __name__ == "__main__":
    for поле in sys.argv[1:]:
        фрази = list(json.load(open(f"{ТЕКА}/{поле}.json")))
        в = відобразити(поле, фрази)
        json.dump(в, open(f"{ТЕКА}/{поле}_коди.json", "w"), ensure_ascii=False, indent=0)
        print(поле, len(в), "один код:", sum(1 for к in в.values() if isinstance(к, str)), "кілька:", sum(1 for к in в.values() if isinstance(к, list)), "без:", sum(1 for к in в.values() if not к))
