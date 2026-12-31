#!/usr/bin/env python3
"""Стенд не вміє «Розкажи про себе»: тимчасова копія `_стенд9.js` (не комітиться) з цим кроком після знайомства.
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
# Дотики розмови (`дії_чату.js`): набір барв, кнопки під реплікою, збір із розмови (#7806).
ЗАМІНИ = [
 ("const {реченняКартки, судОбразу, розділиОцінки}", "const ДІЇ9 = require('./Десять-жінок-9-3112/дії_чату.js');\nconst {реченняКартки, судОбразу, розділиОцінки}"),
 ("  /* з HOLOS=1 текст уже в полі", "  if (process.env.POCHATOK) await ДІЇ9.початок(стор, знімок);\n  /* з HOLOS=1 текст уже в полі"),
 ("    for (const [і, лист] of ХОДИ_ДО_ЗБИРАННЯ.filter(л => !л.перший).entries()){\n",
  "    await ДІЇ9.записати(стор, 'після ходу 1');\n    for (const [і, лист] of ХОДИ_ДО_ЗБИРАННЯ.filter(л => !л.перший).entries()){\n"
  "      if (лист.вона.startsWith('§')){ await ДІЇ9.дія(стор, знімок, лист.вона, доЗбору); continue; }\n"),
 ("      const х = await зняти(і + 2, лист.вона, лист.чекаємо);\n",
  "      const х = await зняти(і + 2, лист.вона, лист.чекаємо);\n      await ДІЇ9.записати(стор, 'після «' + лист.вона + '»');\n"),
 ("  if (ХОДИ_ПІСЛЯ_ЗБИРАННЯ.length && !готовийЗбір.відмова){\n",
  "  if (ЗНІМКИ) await ДІЇ9.речіЙБарви(стор, ЗНІМКИ, СІД);\n  if (ХОДИ_ПІСЛЯ_ЗБИРАННЯ.length && !готовийЗбір.відмова){\n"),
 ("    for (const [і, {вона}] of ХОДИ_ПІСЛЯ_ЗБИРАННЯ.entries()){\n",
  "    for (const [і, {вона}] of ХОДИ_ПІСЛЯ_ЗБИРАННЯ.entries()){\n"
  "      if (вона.startsWith('§')){ await ДІЇ9.дія(стор, знімок, вона); попередній = await станОбразів(стор); continue; }\n"),
 # Після збору розмова йде під образом продукту (рука 1), а не під першою карткою: у восьмій заміни лягли на вигадані речі рук 3–4 (#7806).
 ("    if (!попередній.картки[0] || попередній.картки[0].збій) throw new Error('Чат після збирання: образ 1 не зібрано');\n    if (попередній.видно !== 0) {\n      await показатиОбразСтенд(стор, 0);\n",
  "    const Р1 = попередній.картки.findIndex(к => к && !к.збій && String(к.рука) === '1');\n    if (Р1 < 0) throw new Error('Чат після збирання: образу руки 1 нема');\n    console.log('РОЗМОВА ПІД ОБРАЗОМ РУКИ 1 · позиція ' + (Р1 + 1));\n    if (попередній.видно !== Р1) {\n      await показатиОбразСтенд(стор, Р1);\n"),
 ("      const після = await станОбразів(стор);\n      const різниця",
  "      await ДІЇ9.записати(стор, 'після «' + вона + '»');\n      const після = await станОбразів(стор);\n      const різниця"),
]
def скласти(корінь):
    т = (корінь/'аудит/проби/рв6_стенд.js').read_text(encoding='utf-8')
    assert т.count(МІСЦЕ) == 1
    assert т.count(КІНЕЦЬ) == 1
    for а, б in ЗАМІНИ:
        assert т.count(а) == 1, (т.count(а), а)
        т = т.replace(а, б)
    (корінь/'аудит/проби/_стенд9.js').write_text(т.replace(МІСЦЕ, МІСЦЕ + КРОК).replace(КІНЕЦЬ, ВИДАЛИТИ + КІНЕЦЬ), encoding='utf-8')
