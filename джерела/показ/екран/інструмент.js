/* ── КАРТКА РЕЗУЛЬТАТУ ІНСТРУМЕНТА (частина 7ґ; доти — `інструменти.js`) ── вузол під реплікою; логіка дає запис
   результату кодами (`tool`, `done`, `збій`, `знайдено`), слова складає картка. */
/* Збій інструмента — сталим написом свого виду; «не знайшла» — ід, якого вже нема серед збережених. */
const ЗБІЙ_ІНСТРУМЕНТА_П = {save_scenario: 'not_saved', list_scenarios: 'scenarios_unreadable',
                            open_scenario: 'library_unreadable', delete_scenario: 'not_deleted', new_scenario: 'not_written',
                            switch_profile: 'profile_unreadable', confirm_case: 'not_written',
                            set_weather_feel: 'not_written', find_item: 'catalogue_search_failed',
                            set_palette: 'palette_failed', looks: 'library_unreadable', change_look: 'replacement_failed'};
/* І команда, і дотик у розмові відкривають збережений образ за ід. Порядок бібліотеки з часом змінюється. */
function плиткиОбразівП(к, {looks: іди = [], ручні = []}){
  function підключити(кнопка, ід){
    кнопка.addEventListener('click', async () => {
      кнопка.disabled = true;
      try{
        const результат = await інструментомП({name: 'looks', args: {id: ід}}, {});
        if (!результат.done && кнопка.isConnected) кнопка.replaceWith(карткаІнструментаП(результат));
      }finally{ кнопка.disabled = false; }
    });
  }
  for (const образ of ручні){
    const рядок = к.appendChild(ел('button', 'текст'));
    рядок.type = 'button';
    підключити(рядок, образ.ід);
    їїСловаП(рядок.appendChild(ел('b')), образ.назва);
    if (образ.вдягала) рядок.append(' · Вдягала');
  }
  if (ручні.length === іди.length) return;
  const малювати = () => БІБЛІОТЕКА_П.плитки.forEach((пл, н) => {
    if (!іди.includes(пл.ід)) return;
    const т = плиткаБібліотеки(пл, н); т.removeAttribute('id'); підключити(т, пл.ід); к.appendChild(т);
  });
  if (БІБЛІОТЕКА_П.плитки.length || БІБЛІОТЕКА_П.стан) малювати();
  else оновитиБібліотеку().then(малювати).catch(e => збійЖінціП(к.appendChild(ел('div')), 'library_unreadable', e));
}
/* Картка результату під реплікою: підпис — той самий, що показує кнопка вікна; назва — її ввід (`назва`), без
   назви — підпис без назви з датою (`підписБезНазвиП`), як у «Збережених». */
function карткаІнструментаП(р){
  /* суд речі, довідка й пошук без знайденого — без картки (інструменти ядра, наряд #5663), доки відповідь не назвала
     товару каталогу (`названі`, #6803) */
  const знайдене = р.tool === 'find_item' && р.done && р.варіанти?.length;
  if (ІНСТРУМЕНТИ_ЯДРА_П.includes(р.tool) && !знайдене && !р.названі?.length) return null;
  const к = ел('div', 'картка-інструмента');
  const назва = {назва: р.name || підписБезНазвиП(р.час)};
  if (р.tool === 'rack_action'){
    if (р.скасовано) текстЖінціП(к, 'Дію скасовано.');
    else if (р.done || р.чекає_підтвердження){
      const стан = р.чекає_підтвердження ? 'Потрібне твоє підтвердження.'
        : р.вибір_заміни ? 'Обери річ для заміни.'
        : р.чернетка ? 'Перевір питання й надішли його.'
        : р.запущено ? 'Розпочато.' : р.форма ? 'Відкрито форму.' : 'Готово.';
      текстЖінціП(к, стан);
      const підпис = к.appendChild(ел('div'));
      їїСловаП(підпис, р.name);
    }else текстЖінціП(к, 'Дію не виконано. Перевір вибір і спробуй ще раз.');
  }
  else if (р.tool === 'open_screen')
    текстЖінціП(к, р.done ? 'Відкрито «' + р.name + '».' : 'Не вдалося відкрити розділ. Спробуй через «Можливості».');
  else if (р.tool === 'save_scenario' && р.done)
    текстЖінціП(к, підписЗНазвоюП(['Сценарій збережено як «', назва, '».']), 'tool_scenario_saved_failed');
  else if (р.tool === 'list_scenarios' && р.done){
    /* рядки — записи «Збережених» (`усіСценарії`) за ід результату, тими самими кнопками; видалений відтоді рядка не
       має, а збій читання — рядок збою під заголовком */
    const іди = р.scenarios || [];
    текстЖінціП(к.appendChild(ел('div')), р.кількість ? 'Збережені сценарії — ' + р.кількість + ':' : 'Збережених сценаріїв ще нема.', 'tool_scenarios_failed');
    if (іди.length) (async () => {
      try{
        const список = await усіСценарії();
        список.forEach(с => {
          if (!іди.includes(с.ід)) return;
          const н = ел('b'); назваСценаріюП(н, с.назва, с.час);
          к.appendChild(кнопкаСценаріюП(с, н));
        });
      }catch(e){ збійЖінціП(к.appendChild(ел('div')), 'scenarios_unreadable', e); }
    })();
  }
  else if (р.tool === 'open_scenario' && р.done)
    текстЖінціП(к, підписЗНазвоюП(['Відкрито сценарій «', назва, '».']), 'tool_scenario_opened_failed');
  else if (р.tool === 'delete_scenario' && р.чекає_підтвердження){
    /* питання: що саме зникне — назва сценарію (без назви — підпис з датою); видаляє лише її дотик «Так, видалити» —
       той самий другий дотик, що «точно видалити?» у «Збережених»; повторний виклик моделі показує цю картку знову */
    текстЖінціП(к.appendChild(ел('div')), підписЗНазвоюП(['Видалити сценарій «', назва, '» назавжди?']), 'tool_scenario_deleted_failed');
    const кн = к.appendChild(ел('button', 'текст', 'Так, видалити')); кн.type = 'button'; кн.dataset.ключ = р.ід;
    кн.onclick = () => Екран.відЖінки('збережений-видалити-так', р);
  }
  else if (р.tool === 'delete_scenario' && р.збій === 'scenario_changed')
    текстЖінціП(к, ПІДТВЕРДЖЕННЯ_ЗАСТАРІЛО_П);
  else if (р.tool === 'delete_scenario' && р.done)
    текстЖінціП(к, підписЗНазвоюП(['Сценарій «', назва, '» видалено.']), 'tool_scenario_deleted_failed');
  else if (р.tool === 'new_scenario' && р.done)
    текстЖінціП(к, 'Почато новий сценарій.');
  else if (р.tool === 'switch_profile' && р.done)
    текстЖінціП(к, підписЗНазвоюП(['Відкрито профіль «', {назва: р.name || підписПрофілюП(р.номер)}, '».']), 'profile_unreadable');
  else if (р.tool === 'confirm_case' && р.done)
    текстЖінціП(к, 'Розуміння нагоди підтверджено.');
  else if (р.tool === 'set_weather_feel' && р.done)
    текстЖінціП(к, 'Погода: ' + (ВІДЧУТТЯ_П[р.feel] || р.feel) + '.', 'tool_weather_failed');
  else if (ІНСТРУМЕНТИ_ЯДРА_П.includes(р.tool)){
    /* рядок речі — той самий, що в пари під ціною каблука (`рядокЗмінноїПари`: мініатюра, назва-посилання, крамниця ·
       ціна), у порядку, в якому код їх радить; це рівно ті речі, які судила модель, решта (`решта`) — за дотиком */
    (р.варіанти || []).forEach((в, н) => к.appendChild(рядокЗмінноїПари(в, {позиціяКупівлі: в.номер || н + 1})));
    if (р.варіанти?.length && globalThis.Rack){
      const дія = к.appendChild(ел('button', 'текст', 'Відкрити знайдені речі'));
      дія.type = 'button';
      дія.addEventListener('click', () => globalThis.Rack.showFound(р));
    }
    /* товари, названі в її пораді: той самий рядок, без номера «Варіант» — номери пошуку вони не зсувають */
    (р.названі || []).forEach(в => к.appendChild(рядокЗмінноїПари(в)));
  }
  else if (р.tool === 'set_palette' && !р.збій){
    /* ключа вже нема в ряду (палітру перераховано між ходом і викликом) — збій цієї частини над стрічкою */
    if ((р.не_обрано || []).length)
      збійЖінціП(к.appendChild(ел('div')), 'palette_choice_gone', 'tool_failed: set_palette ' + р.не_обрано.join(','));
    карткаПалітриП(к);
  }
  else if (р.tool === 'set_palette' && (р.збій === 'порожня' || р.збій === 'бракує'))
    карткаПалітриП(к, р.збій);
  else if (р.tool === 'looks' && р.done && !р.відкрито){
    текстЖінціП(к.appendChild(ел('div')), р.кількість ? 'Збережені образи — ' + р.кількість + ':' : 'Збережених образів ще нема.', 'tool_looks_failed');
    плиткиОбразівП(к, р);
  }
  else if (р.tool === 'looks' && р.done){
    текстЖінціП(к.appendChild(ел('div')), 'Відкрито збережений образ:', 'tool_look_opened_failed');
    плиткиОбразівП(к, р);
  }
  else if (р.tool === 'looks' && р.знайдено === false) збійЖінціП(к, 'look_not_found', 'tool_failed: ' + р.tool);
  else if (р.tool === 'change_look' && (р.result === 'прибрано' || р.result === 'неповний' || р.done))
    /* ті самі слова, що під карткою (`РЕЧЕННЯ_ЗАМІНИ_П`), лише з номером образу попереду */
    текстЖінціП(к, підписЗНазвоюП(реченняЗаміниП(р.result === 'прибрано' || р.result === 'неповний' ? р.result : 'замінено',
                                                 {стара: р.old || '', нова: р.new || ''}, р.look)), 'replacement_failed');
  else if (р.tool === 'change_look' && р.result === 'нема')
    збійЖінціП(к, 'replacement_not_found', 'tool_failed: change_look not_found');
  else if (р.tool === 'switch_profile' && р.збій === 'profile_not_found')
    збійЖінціП(к, 'profile_not_found', 'tool_failed: ' + р.tool);
  else if (р.tool === 'switch_profile' && р.збій === 'profile_switch_blocked')
    збійЖінціП(к, 'profile_switch_blocked', 'tool_failed: ' + р.tool);
  else if (р.знайдено === false) збійЖінціП(к, 'scenario_not_found', 'tool_failed: ' + р.tool);
  else збійЖінціП(к, ЗБІЙ_ІНСТРУМЕНТА_П[р.tool] || 'not_written', 'tool_failed: ' + р.tool);
  return к;
}
