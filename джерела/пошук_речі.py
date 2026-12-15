"""Пошук покупки за записами ядра."""
import json as _json
import asyncio as _asyncio
import time as _time

from ядро.пошук_покупки import ПАРАМЕТРИ as ПАРАМЕТРИ_ПОШУКУ


def пошук_кроками(d):
    """Читає записи бази каталогу шматками, потім шукає і судить збіги."""
    from фід_каталог import каталог_без_пулу_кроками
    from ядро import покупка

    if isinstance(d.get("каталог"), list):
        from ядро.протокол import _каталог

        кат = _каталог(d)
    else:
        from ядро.записи_речей import вкласти, готова_база

        кат = yield from каталог_без_пулу_кроками(d)
        if not готова_база(d["каталог"]):
            кат = вкласти(кат)
    if "профіль" not in d:
        мірки = {к: d[к] for к in ("зріст", "обхвати", "рівні", "аксесуарні") if к in d}
        колір = {к: d[к] for к in ("шкіра", "волосся", "очі", "колір_очей", "колорит") if к in d}
        d = {**d, "профіль": {"мірки": мірки, "колір": колір}}
    return покупка.пошук(d, кат)


def пошук(вхід):
    """Ендпойнт `пошук_речі` (проби, батарея, не-Pyodide): {…вхід показу…, каталог, опис: {коди}} → JSON."""
    d = _json.loads(вхід) if isinstance(вхід, str) else (вхід or {})
    import фід_розбір as _ФР
    почато = _time.time()
    р = _ФР.ганяти(пошук_кроками(d))
    return _json.dumps(dict(р, мс=round((_time.time() - почато) * 1000)), ensure_ascii=False, default=str)


async def пошук_а(вхід):
    """`пошук` у Pyodide: між кроками каталогу — хід головному потоку сторінки (`asyncio.sleep(0)`)."""
    d = _json.loads(вхід) if isinstance(вхід, str) else (вхід or {})
    почато, г = _time.time(), пошук_кроками(d)
    try:
        while True:
            next(г)
            await _asyncio.sleep(0)
    except StopIteration as к:
        р = к.value
    return _json.dumps(dict(р, мс=round((_time.time() - почато) * 1000)), ensure_ascii=False, default=str)
