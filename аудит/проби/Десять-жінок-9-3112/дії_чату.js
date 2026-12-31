/* #7806: дотики в розмові, яких стенд не вміє. Хід, що починається з «§», — не її слова, а дотик:
   «§набір:N» — смужка барв під реплікою, N-й інший набір; «§тисну:<ключ>[:<слово>]» — кнопка під останньою реплікою
   (і рядок аркуша зі словом); «§зібрати» — «Зібрати образ» під реплікою. Після кожного ходу пише, які кнопки видно. */
const fs = require('fs'), path = require('path');
const {відкритиРозмовуПари, станЗбору, новийЗбір} = require('../потік_стенда.js');
const пауза = мс => new Promise(р => setTimeout(р, мс));
const кнопки = стор => стор.evaluate(() => {
  const в = е => !!е && !е.hidden && е.getClientRects().length > 0;
  const є = і => document.getElementById(і);
  return {кнопки: [...document.querySelectorAll('#чат-дії button')].filter(в).map(к => к.dataset.ux + ' «' + к.textContent + '»'),
    головна: в(є('чат-зібрати')) ? є('чат-зібрати').dataset.ux + ' «' + є('чат-зібрати').textContent + '»' : null,
    пропозиція: в(є('чат-пропозиція')) ? є('чат-пропозиція').textContent : null,
    барви: в(є('чат-барви')) ? [...document.querySelectorAll('#чат-барви .барви-ряд i')].map(і => і.title + ' ' + і.style.background) : null};
});
const екран = стор => стор.evaluate(() => {
  const арк = document.getElementById('mirror-sheet');
  const видно = е => !!е && е.getClientRects().length > 0;
  return {режим: Екран.стан.режим, сторінка: document.documentElement.dataset.pairPage || null,
    аркуш: арк && арк.open ? арк.innerText.slice(0, 700) : null,
    поле_уподобань: видно(document.getElementById('пр-розповідь')),
    палітра_змінити: document.getElementById('пал-змінити')?.getAttribute('aria-expanded') || null,
    текст: (document.getElementById('mirror-work')?.innerText || '').replace(/\s+/g, ' ').slice(0, 500)};
});
const барви = стор => стор.evaluate(() => { const п = поточнаПалітраП();
  return {вибір: ВИБІР, набір: п && {ід: п.ід, вибір: п.вибір, кольори: кольориПалітриП(п).map(к => ({роль: к.роль, назва: к.назва, hex: к.hex}))}}; });
async function записати(стор, коли){
  await відкритиРозмовуПари(стор); await пауза(1200);
  console.log('КНОПКИ · ' + коли + ' · ' + JSON.stringify(await кнопки(стор)));
}
let н = 0;
async function тисну(стор, знімок, ключ, слово){
  await відкритиРозмовуПари(стор);
  const до = await стор.evaluate(() => JSON.stringify((П?.картки || []).map(к => (к?.речі || []).map(р => р.id))));
  await стор.locator('#чат-дії [data-ux="' + ключ + '"], #чат-зібрати[data-ux="' + ключ + '"]').first().click({timeout: 15000});
  await пауза(2500);
  console.log('ДОТИК · ' + ключ + ' → ' + JSON.stringify(await екран(стор)));
  await знімок('dotyk_' + (++н) + '_' + ключ, null, {тут: true});
  if (слово){
    await стор.locator('#mirror-sheet button', {hasText: new RegExp(слово, 'i')}).first().click({timeout: 15000});
    await пауза(20000);
    console.log('ДОТИК · ' + ключ + ' · ' + слово + ' → ' + JSON.stringify(await екран(стор)));
    const після = await стор.evaluate(() => JSON.stringify((П?.картки || []).map(к => (к?.речі || []).map(р => р.id))));
    console.log('ДОТИК · речі до ' + до + '\nДОТИК · речі після ' + після);
    await знімок('dotyk_' + (++н) + '_' + ключ + '_dali', null, {тут: true});
  }
}
async function назад(стор, куди){
  await стор.evaluate(к => { const а = document.getElementById('mirror-sheet'); if (а?.open) window.MirrorRoom.close?.();
    document.querySelectorAll('dialog[open]').forEach(д => д.close()); if (к) режим(к); }, куди);
  await пауза(1500);
}
async function дія(стор, знімок, хід, доЗбору){
  const [що, арг, слово] = хід.slice(1).split(':');
  if (що === 'набір'){
    await відкритиРозмовуПари(стор);
    await стор.locator('#чат-барви .барви-ряд').waitFor({state: 'visible', timeout: 60000});
    console.log('БАРВИ · до вибору: ' + JSON.stringify(await барви(стор)));
    await стор.locator('#чат-барви .барви-ряд').click();
    console.log('БАРВИ · набори: ' + JSON.stringify(await стор.locator('#чат-барви .барви-набір').evaluateAll(к => к.map(е => е.getAttribute('aria-label')))));
    await знімок('barvy_nabory', null, {тут: true});
    await стор.locator('#чат-барви .барви-набір').nth(+арг - 1).click();
    await пауза(1500);
    console.log('БАРВИ · після вибору: ' + JSON.stringify(await барви(стор)));
    await знімок('barvy_obrano', null, {тут: true});
  }else if (що === 'зібрати'){
    console.log('БАРВИ · перед збором: ' + JSON.stringify(await барви(стор)));
    await відкритиРозмовуПари(стор);
    await знімок('pered_zborom_chat', null, {тут: true});
    await стор.locator('#чат-зібрати[data-ux="pair-chat-build"]').click({timeout: 15000, noWaitAfter: true});
    for (let і = 0; і < 60 && !новийЗбір(доЗбору, await станЗбору(стор)); і++) await пауза(1000);
    console.log('ДОТИК · «Зібрати образ» у розмові: збір почато — ' + новийЗбір(доЗбору, await станЗбору(стор)));
  }else if (що === 'тисну'){
    const було = await стор.evaluate(() => Екран.стан.режим);
    try { await тисну(стор, знімок, арг, слово); }
    catch (e) { console.log('ДОТИК · ' + арг + ' не вийшов: ' + String(e).slice(0, 300)); }
    await назад(стор, було);
  }
  if (що !== 'зібрати') await записати(стор, 'після «' + хід + '»');
}
async function початок(стор, знімок){
  await записати(стор, 'до першого слова');
  await знімок('pochatok_chat', null, {тут: true});
  for (const к of ['pair-occasion', 'assess', 'chat-about']) await дія(стор, знімок, '§тисну:' + к);
}
/* Барви, які вона бачила, і речі карток із їхнім виміром кольору — відразу після збору. */
async function речіЙБарви(стор, тека, сід){
  const д = await стор.evaluate(() => ({палітра: (() => { try { const п = поточнаПалітраП(); return п && {вибір: п.вибір, кольори: кольориПалітриП(п)}; } catch (e) { return String(e); } })(),
    вибір: ВИБІР, картки: (П?.картки || []).map(к => к && {рука: к.рука, збій: к.збій ?? null, речі: к.речі})}));
  fs.writeFileSync(path.join(тека, 'барви_seed' + сід + '.json'), JSON.stringify(д, null, 1) + '\n');
}
module.exports = {записати, дія, початок, речіЙБарви};
