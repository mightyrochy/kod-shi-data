#!/usr/bin/env python3
"""Стенд не вміє «Розкажи про себе»: тимчасова копія `_стенд7.js` (не комітиться) з цим кроком після знайомства.
Жінка з env PRO_SEBE робить те саме, що на телефоні: профіль → «Розкажи про себе» → «Підготувати записи» → «Зберегти»."""
from pathlib import Path
КРОК = r"""  if (process.env.PRO_SEBE){
    await стор.click('#mirror-person');
    await стор.click('#пр-розкажи');
    await стор.fill('#пр-розповідь', process.env.PRO_SEBE);
    await стор.click('#пр-розібрати');
    await стор.locator('#пр-уподобання-правка').waitFor({state: 'visible', timeout: 300000});
    console.log('ПРО СЕБЕ · записи до збереження:', JSON.stringify(await стор.locator('#пр-уподобання-рядки textarea').evaluateAll(п => п.map(e => e.value))));
    await знімок('pro_sebe_zapysy', '#пр-уподобання-правка');
    await стор.click('#пр-уподобання-зберегти');
    await стор.locator('#пр-уподобання-список').waitFor({state: 'visible', timeout: 30000});
    console.log('ПРО СЕБЕ · збережено:', JSON.stringify(await стор.evaluate(() => уподобанняПрофіляП())));
    await стор.click('#аркуш-готово').catch(() => {});
    await стор.click('#mirror-home');
    await чекатиСтан(стор, 'повернення після «Розкажи про себе»', () => Екран.стан.режим === 'сценарій', null, 60000);
  }
"""
# Жінка з env VYDALYTY наприкінці видаляє перший образ з екрана картки й повертає його (#7656).
ВИДАЛИТИ = r"""  if (process.env.VYDALYTY){
    const перелік = () => стор.evaluate(async () => (await перелікОбразівП()).map(о => о.ід + ' · ' + (о.назва || '')));
    const було = await перелік();
    await стор.evaluate(async ід => { window.MirrorRoom.close(); await відкритиОбразЗаІдП(ід); }, було[0].split(' · ')[0]);
    await стор.click('#е-образи [data-ux="look-delete-card"]');
    await стор.locator('#look-confirm').waitFor({timeout: 30000});
    console.log('ВИДАЛЕННЯ · запит:', JSON.stringify(await стор.innerText('#mirror-sheet')));
    await знімок('vydalennia_zapyt', null);
    await стор.click('#look-confirm');
    await стор.locator('#look-undo').waitFor({timeout: 30000});
    const без = await перелік();
    await знімок('vydalennia_vydaleno', null);
    await стор.click('#look-undo');
    await стор.waitForTimeout(3000);
    const назад = await перелік();
    await знімок('vydalennia_povernuto', null);
    console.log('ВИДАЛЕННЯ ·', JSON.stringify({було, без, назад}));
  }
"""
КІНЕЦЬ = "  await браузер.close();\n  кінецьПрогону('усі сцени стенда'"
МІСЦЕ = "  await зібратиТекст('сценарій порожній (аркуш листа)', ПАРА ? '#mirror-work' : '#е-випадок');\n"
def скласти(корінь):
    т = (корінь/'аудит/проби/рв6_стенд.js').read_text(encoding='utf-8')
    assert т.count(МІСЦЕ) == 1
    assert т.count(КІНЕЦЬ) == 1
    (корінь/'аудит/проби/_стенд7.js').write_text(т.replace(МІСЦЕ, МІСЦЕ + КРОК).replace(КІНЕЦЬ, ВИДАЛИТИ + КІНЕЦЬ), encoding='utf-8')
