import pickle, re, collections
б = pickle.load(open('/tmp/слід/база.pkl', 'rb')); кат = б['каталог']
СИН = {'бавовна': 'бавовн котон cotton хлоп', 'поліестер': 'поліест polyest поліэст полиэст', 'віскоза': 'віскоз viscos вискоз',
       'еластан': 'еластан elastan спандекс spandex лайкр', 'вовна': 'вовн шерст wool', 'льон': 'льон лляна лен linen льня',
       'шовк': 'шовк silk шелк', 'нейлон': 'нейлон nylon поліамід polyamid', 'поліамід': 'поліамід polyamid нейлон nylon',
       'акрил': 'акрил acryl', 'кашемір': 'кашемір cashmere', 'шкіра': 'шкір leather кож'}
n = незб = 0; прикл = []
пари = collections.Counter()
for р in кат:
    м, в = р.get('матеріал'), р.get('волокно')
    if not м or not в: continue
    част = re.findall(r'(\d{1,3})\s*%\s*([^,;%\d]+)|([^,;%\d]+?)\s*[-–—:]?\s*(\d{1,3})\s*%', м)
    фр = []
    for a, b, c, d in част:
        if a: фр.append((int(a), b.lower()))
        elif d: фр.append((int(d), c.lower()))
    if len(фр) < 2: continue
    фр.sort(key=lambda x: -x[0])
    if фр[0][0] == фр[1][0] or len(фр[0][1].strip()) < 3: continue
    n += 1
    ключі = СИН.get(в, в[:5]).split()
    if not any(к in фр[0][1] for к in ключі):
        незб += 1; пари[(в, фр[0][1].strip()[:20])] += 1
        if len(прикл) < 6: прикл.append((р['id'], м[:80], в))
print('рядків зі складом ≥2 часток і явною першою', n, 'волокно ≠ найбільша частка', незб, f'{100*незб/n:.1f}%')
print(пари.most_common(12)); print(прикл)
