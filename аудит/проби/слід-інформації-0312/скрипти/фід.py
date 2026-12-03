import re, collections, sys
s = open(sys.argv[1], encoding='utf-8').read()
оф = re.findall(r'<offer id="([^"]+)"[^>]*>(.*?)</offer>', s, re.S)
print('оферів', len(оф))
маг = collections.Counter(); знято = collections.Counter(); канал = collections.Counter(); пар = collections.Counter()
кат = collections.Counter(); стор_пар = collections.Counter(); пікт = collections.Counter(); мова=collections.Counter()
for ід, т in оф:
    p = dict()
    for к, в in re.findall(r'<param name="([^"]+)">(.*?)</param>', т, re.S):
        пар[к] += 1; p.setdefault(к, в)
        if к.startswith('~'): стор_пар[к] += 1
    маг[p.get('магазин')] += 1; знято[(p.get('знято') or '?')[:7]] += 1; канал[p.get('канал')] += 1
    кат[re.search(r'<categoryId>(\d+)', т).group(1) if re.search(r'<categoryId>(\d+)', т) else None] += 1
    пікт[min(т.count('<picture>'), 12)] += 1; мова[p.get('мова')]+=1
print('крамниць', len(маг)); print(маг.most_common())
print('знято', sorted(знято.items())); print('канал', канал.most_common()); print('категорія', кат.most_common()); print('мова', мова.most_common())
print('кадрів', sorted(пікт.items()))
print('param без ~ топ', [x for x in пар.most_common(140) if not x[0].startswith('~')])
print('різних ~ ключів', len(стор_пар), стор_пар.most_common(60))
