#!/usr/bin/env python3
"""Стенд не вміє «Розкажи про себе»: тимчасова копія `_стенд6.js` (не комітиться) з цим кроком після знайомства.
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
МІСЦЕ = "  await зібратиТекст('сценарій порожній (аркуш листа)', ПАРА ? '#mirror-work' : '#е-випадок');\n"
def скласти(корінь):
    т = (корінь/'аудит/проби/рв6_стенд.js').read_text(encoding='utf-8')
    assert т.count(МІСЦЕ) == 1
    (корінь/'аудит/проби/_стенд6.js').write_text(т.replace(МІСЦЕ, МІСЦЕ + КРОК), encoding='utf-8')
