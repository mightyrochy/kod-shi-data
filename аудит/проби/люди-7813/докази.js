/* Один день. Вибираємо тільки серед справжніх кнопок заміни. */
function цільЗаміни(речі, кнопки, місце){
  const доступні = речі.filter(р => кнопки.includes(String(р.id)));
  return доступні.find(р => р.слот === місце) || доступні.find(р => р.слот === 'взуття');
}

async function барви(стор, спосіб){
  const ряд = '#чат-барви .барви-ряд';
  const набір = () => стор.evaluate(() => БАРВИ_ЧАТУ_П?.день || null);
  const є = await стор.waitForSelector(ряд, {state:'attached', timeout:10000})
    .catch(e => { if (e.name !== 'TimeoutError') throw e; return null; });
  const показано = є && await набір();
  if (спосіб === 'інший' && показано){
    const кнопка = стор.locator('#чат-барви .барви-набір').first();
    if (await кнопка.count()){
      await стор.click(ряд);
      await кнопка.click();
    }
  }
  return {спосіб, показано, обрано: є && await набір()};
}

function пошукДня(репліки, суд){
  const п = репліки.find(р => р.інструмент?.tool === 'find_item')?.інструмент;
  const відповідь = репліки.filter(р => р.хто === 'ші' && р.текст).map(р => р.текст).join('\n');
  const варіанти = (п?.варіанти || []).map(в => {
    const факт = суд.find(р => р.id === в.номер);
    return {id:в.id, номер:в.номер, назва:в.назва, ціна:в.ціна, розмір:в.розмір_нема ?? факт?.sizes ?? null,
      причина:в.причина ?? факт?.day_limit ?? факт?.findings?.filter(з => !з.withheld) ?? null};
  });
  return {готово:п?.done === true, відповідь, варіантів:варіанти.length, варіанти, названих:п?.названі?.length || 0};
}

module.exports = {цільЗаміни, барви, пошукДня};
