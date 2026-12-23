#!/usr/bin/env python3
"""Сцени #7114, яких стенд сам не вміє: копія `рв6_стенд.js` лише на час запуску (файл репозиторію не міняється),
зі вставками за змінними: BEZ_OBHVATIV=1 — на кроці «Фігура» нічого не вписувати, натиснути «Не знаю обхватів»;
GARDEROB=<json> — покласти речі в «Мої речі» профілю до розмови; KARTKY_VSI=1 (`DO=kartky`) — після карток
згорнути аркуш чату й зняти всі чотири. Реєстр не міняється.
Вжиток: сцена_стенд.py <id реєстру> <тека сцени> "<її слова>|-" [ЗМІННА=значення …]"""
import json, os, subprocess, sys
from pathlib import Path
Т = Path(__file__).resolve().parent
К = Т.parents[2]
sys.path.insert(0, str(К / "аудит/проби"))
import драйвер_хмарного_прогону as д
основа, назва, слова, *пари = sys.argv[1:]
os.environ.update(dict(п.split("=", 1) for п in пари))
код = (К / "аудит/проби/рв6_стенд.js").read_text(encoding="utf-8")


def вставити(де, чим):
    global код
    assert код.count(де) == 1, (код.count(де), де)
    код = код.replace(де, чим)


вставити("""    await стор.fill('#' + і, String(v));
  const к3""", """    if (!process.env.BEZ_OBHVATIV) await стор.fill('#' + і, String(v));
  const к3""")
вставити("""  if (ПАРА){
    await стор.click('#аркуш-готово');""", """  if (process.env.BEZ_OBHVATIV){
    const видно = await стор.locator('#мр-без').isVisible();
    console.log('БЕЗ ОБХВАТІВ · кнопка #мр-без видна: ' + видно + (видно ? ' · «' + await стор.locator('#мр-без').textContent() + '»' : ''));
    if (видно) await стор.click('#мр-без');
    await стор.waitForTimeout(3000);
    await стор.click('#аркуш-готово', {timeout: 3000}).catch(() => {});
    if (ПАРА) await стор.click('#mirror-home', {timeout: 3000}).catch(() => {});
    await чекатиСтан(стор, 'без обхватів: повернення додому', () => Екран.стан.режим === 'сценарій', null, 60000);
    console.log('БЕЗ ОБХВАТІВ · мірки профілю: ' + await стор.evaluate(() => JSON.stringify(міркиПрофіляП())));
  } else if (ПАРА){
    await стор.click('#аркуш-готово');""")
вставити("""  if (ХІД_Н6) await пройтиН6();

  /* ── ПОРТ НА v5""", """  if (process.env.GARDEROB){
    const речі = JSON.parse(fs.readFileSync(process.env.GARDEROB, 'utf8')).map(({каталожний_ід, ...р}) => р);
    await стор.evaluate(async речі => {
      await писатиКв('дзеркало:речі:1:' + АКТИВНИЙ, {version: 1, closet: речі, saved: [],
        outfit: {name: '', side: 0, sets: [[], []], id: ''}, compare: {left: null, right: null, decision: ''}});
    }, речі);
    console.log('ГАРДЕРОБ · покладено ' + речі.length + ' · читається для добору: '
      + await стор.evaluate(async () => (await window.Rack.wardrobe()).length));
  }
  if (ХІД_Н6) await пройтиН6();

  /* ── ПОРТ НА v5""")
вставити("""    if (ФОТО_ЗРІСТ_ПРОФІЛЮ && !виданоКартки)
      console.log('   запитів примірки: ' + РОЗМІРИ.filter(р => р.тип === 'ПРИМІРЯННЯ').length);
    await браузер.close();""", """    if (ФОТО_ЗРІСТ_ПРОФІЛЮ && !виданоКартки)
      console.log('   запитів примірки: ' + РОЗМІРИ.filter(р => р.тип === 'ПРИМІРЯННЯ').length);
    if (process.env.KARTKY_VSI && виданоКартки){
      try{
        await згорнутиПару();
        for (let i = 0; i < 4; i++){
          await показатиОбразСтенд(стор, i);
          await стор.waitForTimeout(8000);
          /* #7114: чому фото не намальовані — і, коли не намальовані, ті самі байти з тієї самої адреси в `data:` */
          const стан = await стор.evaluate(к => [...document.querySelectorAll('#к-' + к + ' img')].map(і => ({src: і.currentSrc || і.src,
            complete: і.complete, w: і.naturalWidth, lazy: і.loading, видно: !!і.getClientRects().length})), i);
          console.log('ФОТО ДО ПІДСТАНОВКИ ' + i + ': ' + JSON.stringify({всього: стан.length, намальовано: стан.filter(x => x.complete && x.w > 0).length,
            complete_без_розміру: стан.filter(x => x.complete && !x.w).length, не_complete: стан.filter(x => !x.complete).length,
            сховані: стан.filter(x => !x.видно).length}));
          const байти = {};
          for (const х of стан){
            if ((х.complete && х.w > 0) || !/^https?:/.test(х.src) || байти[х.src] !== undefined) continue;
            try{
              const в = await стор.context().request.get(х.src, {timeout: 20000});
              байти[х.src] = в.ok() ? 'data:' + String(в.headers()['content-type'] || 'image/jpeg').split(';')[0] + ';base64,' + (await в.body()).toString('base64') : null;
            }catch(e){ байти[х.src] = null; }
          }
          const підставлено = await стор.evaluate(async ({к, байти}) => {
            let н = 0;
            for (const і of document.querySelectorAll('#к-' + к + ' img')){
              const д = байти[і.currentSrc || і.src];
              if (!д) continue;
              і.removeAttribute('srcset'); і.loading = 'eager'; і.src = д;
              try{ await і.decode(); н++; }catch(e){}
            }
            return н;
          }, {к: i, байти});
          console.log('ФОТО ПІДСТАНОВЛЕНО ' + i + ': ' + підставлено + ' · адрес без байтів ' + Object.values(байти).filter(x => !x).length);
          const кадр = await знімокКартки('kartka_vsi_poz' + i, i);
          console.log('КАРТКА ' + i + ' після згортання чату: ' + JSON.stringify(кадр));
        }
      }catch(e){ console.log('КАРТКИ після згортання чату не зняті: ' + e.message.split('\\n')[0]); }
    }
    await браузер.close();""")
копія = К / f"аудит/проби/_стенд_7114_{назва}.js"
копія.write_text(код, encoding="utf-8")

справжній_вихід, справжній_запуск = subprocess.check_output, subprocess.run


def вихід(cmd, *а, **к):
    cmd = [основа if х == назва else х for х in cmd]
    зм = json.loads(справжній_вихід(cmd, *а, **к))
    зм["SCENA"] = назва if основа == назва else основа
    if слова != "-":
        зм["CHAT_TEXT"] = слова
    print("змінні сцени:", json.dumps(зм, ensure_ascii=False))
    return json.dumps(зм, ensure_ascii=False)


def запуск(cmd, *а, **к):
    if cmd[0] == "node":
        cmd = [cmd[0], str(копія), *cmd[2:]]
    return справжній_запуск(cmd, *а, **к)


д.subprocess.check_output, д.subprocess.run = вихід, запуск
файл = Path(f"/tmp/сцена_{назва}.json")
файл.write_text(json.dumps([[назва, "повне + FOTO=1 і ZHYVA_EFFORT=low", "ПІСЛЯ"]], ensure_ascii=False), encoding="utf-8")
sys.argv = ["драйвер", str(Т), str(файл), "0", "1", Path("/tmp/штамп.txt").read_text().strip()]
try:
    д.main()
finally:
    копія.unlink()
