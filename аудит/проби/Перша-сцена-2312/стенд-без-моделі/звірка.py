"""Без моделі: читає каталог_прочитаний.bin збірки модулями свого дерева — ід речей і скільки мають запис таблиці."""
import gzip, io, json, pickle, sys, hashlib
джерела, файл, вихід = sys.argv[1:]
sys.path.insert(0, джерела)
from ядро import готовий_каталог, пул
ф = pickle.Unpickler(gzip.GzipFile(файл))
усього = ф.load(); речі = []
while len(речі) < усього:
    речі += [р for р, _ in ф.load()]
ід = sorted(р.ід for р in речі)
з = [р for р in речі if getattr(р, "запис", None) is not None]
приклад = None
if з:
    з.sort(key=lambda р: р.ід)
    приклад = [з[0].ід, repr(з[0].запис)[:300]]
json.dump(ід, open(вихід, "w"))
print(json.dumps({"речей": len(речі), "з_записом_таблиці": len(з), "поле_запис_у_Річ": "запис" in type(речі[0]).__dataclass_fields__,
  "sha_переліку_ід": hashlib.sha256("\n".join(ід).encode()).hexdigest()[:16], "приклад": приклад}, ensure_ascii=False))
