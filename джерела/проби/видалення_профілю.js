/* #7652. Дві вкладки з однією тимчасовою базою. Звіряємо всі сховища й байти фото після перезавантаження. */
module.exports = async function перевіритиВидаленняПрофілю({сторінка, чекатиСтарт, тест}){
  const url = 'https://local.test/', {w} = сторінка({url, телефон:true});
  const вкладка = async () => {
    const {w: в} = сторінка({url, idb:w.indexedDB, сховище:{...w.localStorage}});
    await чекатиСтарт(в);
    return в;
  };
  const записати = async (назва, мітка) => {
    const ід = w.eval('АКТИВНИЙ');
    w.записатиІмʼяПрофіляП(назва);
    w.записатиПолеПрофіляП('зріст', 167);
    await w.писатиАктивний();
    await w.зберегтиУподобанняПрофіляП([{слова:мітка}]);
    w.eval('ЧАТ_П = [{хто:"людина", текст:' + JSON.stringify(мітка) + '}]');
    await w.зберегтиСценарій(мітка, true);
    for (const вид of ['портрет', 'зріст'])
      await w.писатиКв('фото-' + вид + ':' + ід, new Blob([мітка,вид], {type:'image/jpeg'}));
    await w.писатиКв('фото-портрет:' + ід + ':версія', 8);
    const річ = {id:'own-' + мітка, name:мітка};
    await w.писатиКв('дзеркало:речі:1:' + ід, {version:1, closet:[річ], saved:[{id:мітка, things:[річ]}],
      outfit:{sets:[[],[]]}, compare:{left:річ}});
    await w.зберегтиОбраз({профіль_ід:ід, прогін:мітка, картки:[{речі:[річ]}]});
    await w.tx(await w.дб(), 'вердикти', 'readwrite', с => с.add({профіль_ід:ід, коментар:мітка, прогін:мітка}));
    return ід;
  };
  const знімок = async в => {
    const база = await в.дб(), дані = {};
    for (const ім of база.objectStoreNames){
      const ключі = await в.tx(база, ім, 'readonly', с => с.getAllKeys());
      const записи = await в.tx(база, ім, 'readonly', с => с.getAll());
      дані[ім] = {};
      for (const [і, ключ] of ключі.entries()){
        const з = записи[і];
        дані[ім][ключ] = з instanceof Blob ? [з.type, ...new Uint8Array(await з.arrayBuffer())] : з;
      }
    }
    return дані;
  };
  await чекатиСтарт(w);
  await w.писатиКв('кадр', {масштаб:101});
  const перша = await записати('Оля', 'літо');
  const збережене = await знімок(w);
  await w.створитиПрофіль();
  const друга = await записати('Оля', 'зима');
  const фото = await new Promise((так, ні) => {
    const з = w.indexedDB.open('liusterko-local-photos');
    з.onupgradeneeded = () => з.result.createObjectStore('images');
    з.onsuccess = () => так(з.result);
    з.onerror = () => ні(з.error);
  });
  await w.tx(фото, 'images', 'readwrite', с => { с.put('зима', 'photo-1'); с.put('літо', 'photo-2'); });
  await w.писатиКв('дзеркало:перенесено:1:давня', друга);
  w.localStorage.setItem('liusterko-mirror-3', JSON.stringify({pid:'давня', hand:'klyny', closet:[
    {pid:'давня', name:'зима', photo:'photo-1'}, {pid:'інша', name:'літо', photo:'photo-2'}]}));
  await w.tx(await w.дб(), 'образи', 'readwrite', с => с.put({П:{день_збору:друга + '|2026-12-29'}}, 'давня-зима'));
  const нічий = await w.tx(await w.дб(), 'вердикти', 'readwrite', с => с.add({профіль:'Оля', коментар:'тезки'}));
  await w.усіВердикти();
  const інша = await вкладка();
  try{
    інша.записатиІмʼяПрофіляП('Іра');
    await інша.писатиАктивний();
    await w.tx(await w.дб(), 'вердикти', 'readwrite', с => с.add({профіль:'Іра', коментар:'зима'}));
    тест('Після перейменування в іншій вкладці старе підтвердження не діє',
      !await w.видалитиПрофільП(друга, 'Оля') && (await w.читатиКв('профіль:' + друга)).імʼя === 'Іра');
    const [видалено, відкрито] = await Promise.all([w.видалитиПрофільП(друга, 'Іра'), w.перемкнути(друга)]);
    тест('Після видалення відкритого профілю інша Оля бачить свій чат, образ і журнал',
      видалено && !відкрито && w.eval('АКТИВНИЙ') === перша && w.eval('ЧАТ_П[0]?.текст') === 'літо'
      && (await w.усіОбрази()).length === 1 && (await w.усіВердикти()).length === 2);
    інша.записатиІмʼяПрофіляП('зима');
    await Promise.allSettled([інша.писатиАктивний(), інша.зберегтиЧернетку(), інша.зберегтиСценарій('зима',true),
      інша.змінитиФотоП('портрет', інша.ключФото('портрет'), с => с.put('зима', інша.ключФото('портрет'))),
      інша.зберегтиОбраз({профіль_ід:друга, прогін:'зима', картки:[{}]})]);
    const після = await вкладка();
    try{
      const дані = await знімок(після), стара = після.localStorage.getItem('liusterko-mirror-3');
      тест('Нічий відгук не приписано тезці', дані.вердикти[нічий]?.коментар === 'тезки'
        && після.чийЗаписП(дані.вердикти[нічий]) === null);
      delete дані.вердикти[нічий];
      тест('Ревізія журналу зросла', дані.кв.версія_вердиктів > збережене.кв.версія_вердиктів);
      delete дані.кв.версія_вердиктів;
      delete збережене.кв.версія_вердиктів;
      тест('Усі записи першої Олі та спільні налаштування байт у байт, жодного запису другої',
        JSON.stringify(дані) === JSON.stringify(збережене), [дані, збережене]);
      тест('Зі старого імпорту видалено лише її речі й фото', !стара.includes('зима') && стара.includes('літо')
        && стара.includes('klyny') && JSON.stringify(await w.tx(фото,'images','readonly',с => с.getAll())) === '["літо"]');
    }finally{ після.close(); }
    await w.створитиПрофіль();
    const третя = await записати('Юля', 'осінь');
    тест('Видалення закритого профілю лишає поточний на місці', await w.видалитиПрофільП(перша)
      && w.eval('АКТИВНИЙ') === третя && !JSON.stringify(await знімок(w)).includes('літо'));
    for (const ключ of ['колір','драп','фото-портрет','фото-зріст']) await w.писатиКв(ключ, 'осінь');
    await w.писатиКв('випадок', {'сц-нагода':'осінь'});
    /* Перша база завершила запис, друга не відкрилась. Про збій видно одразу, наступний старт його усуває. */
    const позначка = 'дзеркало:перенесено:1:осінь', відкрити = w.indexedDB.open;
    await w.писатиКв(позначка, третя);
    await w.tx(фото, 'images', 'readwrite', с => { с.put('осінь','photo-3'); с.put('весна','photo-4'); });
    w.localStorage.setItem('liusterko-mirror-3', JSON.stringify({pid:'осінь', closet:[{pid:'осінь', photo:'photo-3'},
      {pid:'не перенесена', photo:'photo-4'}]}));
    w.indexedDB.open = function(назва, ...решта){
      if (назва === 'liusterko-local-photos') throw Error('перервано');
      return відкрити.call(this, назва, ...решта);
    };
    let остання;
    try{ остання = await w.видалитиПрофільП(третя); }
    finally{ w.indexedDB.open = відкрити; }
    тест('Замість останнього профілю відкривається чистий початок', остання
      && w.eval('режимЕкрана() === домашнійРежим() && !ЧАТ_П.length && !імʼяПрофіляП() && !ПРОФІЛЬ_СТВОРЕНО'));
    тест('Про перерване прибирання повідомлено, імпорт досі заблокований',
      w.document.getElementById('збій-стан').textContent.includes('стару копію гардероба') && !!await w.читатиКв(позначка));
    const знову = await вкладка();
    try{
      const дані = await знімок(знову);
      тест('Перезавантаження завершує прибирання старого гардероба', !дані.кв[позначка]
        && !знову.localStorage.getItem('liusterko-mirror-3').includes('осінь')
        && !(await знову.tx(фото,'images','readonly', с => с.get('photo-3'))));
      тест('З останнім профілем зникає й старий гардероб, якого не переносили',
        !знову.localStorage.getItem('liusterko-mirror-3').includes('не перенесена')
        && !(await знову.tx(фото,'images','readonly', с => с.get('photo-4'))));
      тест('Після перезавантаження давні записи й нічиї відгуки не повернулися',
        ![перша, друга, третя, 'літо', 'зима', 'осінь', 'тезки'].some(с => JSON.stringify(дані).includes(с))
        && знову.eval('ПРОФІЛІ.length === 1 && !ФОТО_Є.портрет && !ЧАТ_П.length && !міркиПрофіляП().зріст'), дані);
    }finally{ знову.close(); }
    /* Дві вкладки видаляють різні профілі. Дозволяємо обом перейти до старої бази одночасно. */
    const а = w.eval('АКТИВНИЙ');
    await w.створитиПрофіль();
    const б = w.eval('АКТИВНИЙ');
    await w.створитиПрофіль();
    const ключ = 'liusterko-mirror-3', префікс = 'дзеркало:перенесено:1:';
    await w.писатиКв(префікс + 'а', а);
    await w.писатиКв(префікс + 'б', б);
    const третяРіч = {pid:'в',photo:'photo-спільне'};
    w.localStorage.setItem(ключ, JSON.stringify({pid:'а', hand:'klyny', closet:[
      {pid:'а',photo:'photo-а'}, {pid:'б',photo:'photo-б'}, {pid:'а',photo:'photo-аб'},
      {pid:'б',photo:'photo-аб'}, {pid:'б',photo:'photo-спільне'}, третяРіч]}));
    await w.tx(фото,'images','readwrite',с => {
      for (const ім of ['а','б','аб','спільне']) с.put(ім,'photo-'+ім);
    });
    const сусідня = await вкладка(), разом = Promise.withResolvers();
    Object.defineProperty(сусідня, 'localStorage', {value:w.localStorage});
    let готові = 0;
    const прибрати = async (в, ід) => {
      const було = в.Rack.eraseProfile;
      в.Rack.eraseProfile = (...арг) => {
        const завершити = було(...арг);
        return async () => {
          if (++готові === 2) разом.resolve();
          await разом.promise;
          return завершити();
        };
      };
      try{ return await в.видалитиПрофільП(ід); }
      finally{ в.Rack.eraseProfile = було; }
    };
    try{
      const успіх = await Promise.all([прибрати(w, а), прибрати(сусідня, б)]);
      const старе = JSON.parse(w.localStorage.getItem(ключ));
      const решта = await w.tx(фото,'images','readonly',с => с.getAll());
      тест('Одночасне видалення з двох вкладок зберегло лише речі й фото третього гардероба',
        успіх.every(Boolean) && JSON.stringify(старе) === JSON.stringify({hand:'klyny',closet:[третяРіч]})
        && JSON.stringify(решта) === '["літо","спільне"]'
        && !await w.читатиКв(префікс+'а') && !await w.читатиКв(префікс+'б'), [старе, решта]);
    }finally{ сусідня.close(); }
  }finally{ фото.close(); інша.close(); w.close(); }
};
