import json,проба,sys
п=json.load(open('правда.json')); о={x['ід']:x['опис'] for x in п if x['опис']}
for а in sys.argv[1]:
    for k in (1,2): проба.прогін(а,'прав',k,о)
