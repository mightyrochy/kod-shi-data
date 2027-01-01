/* Для ізольованої сторінки стенда після знайомства. Тільки локальні файли. */
const fs = require('node:fs');
const path = require('node:path');

async function наповнити(стор, тека, ід){
  const шафа = JSON.parse(fs.readFileSync(path.join(тека, ід, 'шафа.json'), 'utf8'));
  const closet = шафа.closet.map(({фото, ...річ}) => {
    const файл = path.join(тека, фото);
    const jpeg = fs.readFileSync(файл);
    if (jpeg[0] !== 255 || jpeg[1] !== 216) throw Error('Потрібне JPEG фото ' + файл);
    return {...річ, image: 'data:image/jpeg;base64,' + jpeg.toString('base64')};
  });
  const saved = шафа.saved.map(({things, ...образ}, і) => ({
    ...образ, worn: false, date: Date.UTC(2026, 11, 1 + і),
    things: things.map(id => {
      const річ = closet.find(р => р.id === id);
      if (!річ) throw Error('В образі невідома річ ' + id);
      return річ;
    })
  }));
  await стор.evaluate(async ({closet, saved}) => {
    const ід = MirrorRoom.activeProfile();
    if (!ід) throw Error('Знайомство ще не створило профілю');
    // add не перетирає навіть запис, який інша вкладка встигла створити між читанням і записом.
    const база = await дб();
    await tx(база, 'кв', 'readwrite', с => с.add({
      version: 1, closet, saved, outfit: {name: '', side: 0, sets: [[], []], id: ''},
      compare: {left: null, right: null, decision: ''}
    }, Rack.storageKey(ід)), ід);
  }, {closet, saved});
  await стор.reload();
  await стор.waitForFunction(() => window.MirrorRoom?.activeProfile() && window.Rack);
  const стан = await стор.evaluate(async () => ({
    речі: (await Rack.wardrobe()).filter(р => р.photo && р.record?.рядки).map(р => р.id),
    образи: (await Rack.manualLooks()).map(о => о.ід)
  }));
  if (!closet.every(р => стан.речі.includes(р.id)) || !saved.every(о => стан.образи.includes('manual:' + о.id)))
    throw Error('Гардероб неповний після повторного відкриття профілю ' + ід);
  return стан;
}

async function відкрити(стор, образ){
  const вхід = 'manual:' + образ;
  const стан = await стор.evaluate(ід => Rack.openManual(ід), вхід);
  if (!стан?.відкрито || стан.ід !== вхід) throw Error('Не відкрито ' + вхід);
  return {...стан, текст: await стор.locator('#mirror-extras').innerText()};
}

module.exports = {наповнити, відкрити};
