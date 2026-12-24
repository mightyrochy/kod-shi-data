#!/usr/bin/env python3
"""Сцени #7114, яких стенд сам не вміє: копія `рв6_стенд.js` лише на час запуску (файл репозиторію не міняється),
зі вставками за змінними: BEZ_OBHVATIV=1 — на кроці «Фігура» нічого не вписувати, натиснути «Не знаю обхватів»;
GARDEROB=<json> — покласти речі в «Мої речі» профілю до розмови; KARTKY_VSI=1 (`DO=kartky`) — після карток
згорнути аркуш чату й зняти всі чотири. Реєстр не міняється.
PERE_ZBIR=1 (#7192) — після ходів `ROZMOVA` «після_збирання» натиснути «Зібрати ще раз» (`#зб-пуск`), зняти
нові картки й записати їх у `знімки/перезбір_seed3.json`.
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
          /* #7114: після розмови пара показує речі не на картці (там `.список` і колаж сховані), а в панелі
             `#mirror-look-sides` — знімається вона; чого крамниця не віддала, лишається ненамальованим. */
          await довантажитиФото(стор, '#mirror-look-sides', 30000);
          const кадр = await стор.evaluate(() => {
            const п = document.querySelector('#mirror-look-sides');
            const і = п && !п.hidden ? [...п.querySelectorAll('[data-ux=pair-piece] img')] : [];
            return {панель: !!п && !п.hidden, плиток: п ? п.querySelectorAll('[data-ux=pair-piece]').length : 0, картинок: і.length,
              намальовано: і.filter(x => x.complete && x.naturalWidth > 0).length,
              речі: п ? [...п.querySelectorAll('[data-ux=pair-piece]')].map(x => x.getAttribute('aria-label')) : []};
          });
          await знімок('para_vsi_poz' + i, '#mirror-look-sides');
          console.log('КАРТКА ' + i + ' після згортання чату: ' + JSON.stringify(кадр));
        }
      }catch(e){ console.log('КАРТКИ після згортання чату не зняті: ' + e.message.split('\\n')[0]); }
    }
    await браузер.close();""")
вставити("""      попередній = після;
    }
  }""", """      попередній = після;
    }
  }
  if (process.env.PERE_ZBIR){
    const склад = () => стор.evaluate(() => (П?.картки || []).map((к, і) => ({рука: к.рука, збій: !!к.збій,
      речі: (к.речі || []).map(р => ({id: р.id, слот: р.слот, назва: р.назва, власна: !!р.власна})),
      текст: document.getElementById('к-' + і)?.innerText ?? null})));
    if (await стор.evaluate(() => !!(ЗБ && !ЗБ.готово))){
      console.log('ПЕРЕЗБІР · розмова вже сама почала збір; чекаємо на нього');
      await чекатиСтан(стор, 'збір із розмови', () => ЗБ && ЗБ.готово, null, 900000);
    }
    await згорнутиПару();   /* шухляда розмови накриває кнопку: вона спершу згортає чат */
    await діяІЧекати(стор, () => стор.evaluate(() => режим('образи')), 'режим');
    const доЗбору2 = await склад();
    console.log('ПЕРЕЗБІР · кнопка «Зібрати ще раз» видна: ' + await стор.locator('#зб-пуск').isVisible());
    await стор.evaluate(() => { window.__старийЗБ = ЗБ; });
    const почато2 = Date.now();
    await стор.click('#зб-пуск', {noWaitAfter: true});
    await чекатиСтан(стор, 'другий збір', "(typeof ЗБ !== 'undefined' && ЗБ && ЗБ !== window.__старийЗБ && ЗБ.готово"
      + " && document.querySelectorAll('#картки .картка').length >= 4) || " + ВИРАЗ_ЗБОЮ, null, 900000);
    const с2 = ((Date.now() - почато2) / 1000).toFixed(1);
    console.log('ПЕРЕЗБІР · усі картки: ' + с2 + ' с');
    const післяЗбору2 = await склад();
    fs.writeFileSync(path.join(ЗНІМКИ, 'перезбір_seed' + СІД + '.json'), JSON.stringify({секунд: +с2,
      до: доЗбору2, після: післяЗбору2, вироки_ядра: await стор.evaluate(() => ЗБ?.ядро?.звіт ?? [])}, null, 2) + '\\n');
    for (let і = 0; і < 4; і++){
      try{
        await показатиОбразСтенд(стор, і);
        await довантажитиФото(стор, '#к-' + і, 30000);
        await знімок('pere_zbir_poz' + і, '#к-' + і);
      }catch(e){ console.log('ПЕРЕЗБІР · знімок ' + і + ' не знято: ' + e.message.split('\\n')[0]); }
    }
    await показатиОбразСтенд(стор, 0);
  }""")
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
