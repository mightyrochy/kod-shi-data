import re,sys
PAST=re.compile(r"\b(було|був|була|були|стояв|стояла|стояло|стояли|губил\w*|губилось|з'їдал\w*|давал\w*|дало|знайшли|знайшов|спалил\w*|спалив|пролежал\w*|лишал\w*|лишав|ставал\w*|стала|зупинилась|зупинився|пішло|пішли|переказав|назвав|заархівував|відклала|працювала|сказав|підводив|забарилась|спитав|ламали|писали|дописували|ішла|йшла|рахувався|чекал\w*|відбулась|відсилав|привласнювало|надіслала|повертал\w*|тягло|кінчив|довів|з'їли|бракувало|мінявся|видалив|дійшов|не міряв|вимір \d\d\.\d\d)\b")
for f in sys.argv[1:]:
    t=open(f,encoding='utf-8').read()
    flat=re.sub(r"\s+"," ",t)
    mark=[0]*len(flat)
    def m(a,b):
        for i in range(a,b): mark[i]=1
    for x in re.finditer(r"\([^()]*\d\d\.\d\d[^()]*\)",flat): m(*x.span())
    for x in re.finditer(r"«[^«»]{25,}»",flat): m(*x.span())
    # clauses: segments between separators . ; : — ( )
    pos=0
    for seg in re.finditer(r"[^.;:—]+",flat):
        s=seg.group()
        if PAST.search(s): m(*seg.span())
    share=sum(mark)/len(flat)
    print(f"{f}: {100*share:.0f}%")
