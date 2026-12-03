"""Заповненість полів рядка каталогу й Річ ядра на повній базі (база.pkl з база_прогону)."""
import sys, pickle, json, collections
sys.path.insert(0, '/tmp/слід/копія/джерела')
from ядро import записи_речей, річ as Р
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ, ПОЛЯ_РЕЧІ
б = pickle.load(open('/tmp/слід/база.pkl', 'rb'))
кат = б['каталог']
N = len(кат)
ПУСТЕ = (None, '', [], {}, (), 'невідомо', 'unknown', '?')
# 1. сирий рядок
кл = collections.Counter(); є = collections.Counter()
for р in кат:
    for к, в in р.items():
        кл[к] += 1
        if not (в in ПУСТЕ if not isinstance(в, (list, dict, tuple)) else len(в) == 0):
            є[к] += 1
рядок = {к: (кл[к], є[к]) for к in кл}
# 2. Річ
вкл = записи_речей.вкласти(кат)
зап = записи_речей.записи()
ід = {р['id'] for р in кат}
з_записом = sum(1 for к in зап if к in ід)
слоти = collections.Counter(р['слот'] for р in вкл)
слоти_до = collections.Counter(р['слот'] for р in кат)
поле_слот = collections.defaultdict(collections.Counter)   # (поле) -> слот -> заповнено
поле_неп = collections.Counter(); поле_дж = collections.defaultdict(collections.Counter)
збої = collections.Counter(); код_є = 0; опис_є = 0
for рд in вкл:
    r = Р.читати(рд, нові_записи=True)
    if r.збої: збої[r.збої[0].поле] += 1
    if r.код: код_є += 1
    if r.опис != НЕВІДОМО: опис_є += 1
    for п in ПОЛЯ_РЕЧІ:
        ф = r.поля.get(п)
        if ф is None: continue
        if ф.значення == НЕ_ПЕВНИЙ: поле_неп[п] += 1
        elif ф.значення not in (НЕВІДОМО, None):
            поле_слот[п][r.слот] += 1; поле_дж[п][ф.джерело] += 1
out = dict(N=N, рядок=рядок, з_записом=з_записом, записів=len(зап), слоти_після=слоти, слоти_до=слоти_до,
           поле_слот={п: dict(в) for п, в in поле_слот.items()}, поле_неп=поле_неп,
           поле_дж={п: dict(в) for п, в in поле_дж.items()}, збої=збої, код_є=код_є, опис_є=опис_є)
json.dump(out, open('/tmp/слід/заповненість.json', 'w'), ensure_ascii=False, indent=1, default=list)
print('N', N, 'записів у файлі', len(зап), 'з них у каталозі', з_записом, 'код', код_є, 'опис', опис_є)
print('слоти до', слоти_до.most_common()); print('слоти після', слоти.most_common())
print('збої', збої.most_common(10))
for п in ПОЛЯ_РЕЧІ:
    s = sum(поле_слот[п].values())
    print(f"{п:16} {s:6} {100*s/N:5.1f}%  непевн {поле_неп[п]:5}  дж {dict(поле_дж[п])}")
