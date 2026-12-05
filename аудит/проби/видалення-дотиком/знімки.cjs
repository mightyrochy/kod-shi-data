/* Знімки 390×844 картки видалення з розмови: «Видали…», потім «Так, видаляй», обидва — виклик `delete_scenario`
   тією самою функцією, що й хід ядра (`інструментомП`); ПІСЛЯ — ще й дотик «Так, видалити».
   Запуск з кореня: node аудит/проби/видалення-дотиком/знімки.cjs <префікс знімків> (ДО — на коді main, ПІСЛЯ — гілки).
   Сторінка — шаблон показу з джерел (як у `тест_показу.js`), мережі нема. */
const path = require("path");
const fs = require("fs");
const {chromium} = require("playwright");
const ДЖ = path.resolve(__dirname, "../../../джерела");
const Ш = require(path.join(ДЖ, "показ_шаблон.js"));
const префікс = process.argv[2] || "знімок";
const html = Ш.підставитиШаблон(path.join(ДЖ, "показ.html"), {
  __МОДУЛІ_ПОКАЗУ__: "ЗАГЛУШКА", __ЗБІРКА_ПОКАЗУ__: "тест", __ВІДБИТОК__: "abc",
  __ФІД_ПОКАЗУ__: "каталог_brief.xml", __КАТАЛОГ_ПОКАЗУ__: "каталог_стенд.xml · 639 речей",
  __ДОВІДНИК_ПОКАЗУ__: Ш.прочитатиДовідникJSON(ДЖ),
}).replaceAll("__РЕЗЕРВ_КАНАЛУ__", () => fs.readFileSync(path.join(ДЖ, "резерв_каналу.json"), "utf8"))
  .replace(/<script [^>]*src="https:\/\/cdn\.jsdelivr\.net[^"]*"[^>]*><\/script>/, "<script>window.loadPyodide=null;</script>");
(async () => {
  const б = await chromium.launch();
  const с = await б.newPage({viewport: {width: 390, height: 844}, deviceScaleFactor: 2, reducedMotion: "reduce"});
  const помилки = [];
  с.on("pageerror", е => помилки.push(String(е)));
  await с.route("**/*", r => r.request().url().startsWith("https://mightyrochy.github.io/kod-shi-data/показ.html")
    || r.request().url().startsWith("https://mightyrochy.github.io/kod-shi-data/%D0%BF")
    ? r.fulfill({body: html, contentType: "text/html; charset=utf-8"}) : r.abort());
  await с.goto("https://mightyrochy.github.io/kod-shi-data/показ.html#ядро=1");
  await с.waitForFunction(() => typeof Екран !== "undefined" && Екран.стан.запущено === true, null, {timeout: 20000});
  /* заставка «Люстерко» (`дзеркало/room.js`) закривається сама за мить — чекаємо її кінця */
  await с.waitForFunction(() => !(document.getElementById("mirror-intro") || {}).open, null, {timeout: 5000});
  const ід = await с.evaluate(async () => {
    ПРОФІЛЬ_СТВОРЕНО = true; режим('сценарій');
    await зберегтиСценарій('Співбесіда в банку', true);
    return (await усіСценарії())[0].ід;
  });
  const хід = async (слова) => с.evaluate(async ([ід, слова]) => {
    ЧАТ_П.push({хто: 'людина', текст: слова, тема: 'сценарій'});
    const інструмент = await інструментомП({name: 'delete_scenario', args: {id: ід}}, {});
    ЧАТ_П.push({хто: 'ші', текст: 'Добре.', тема: 'сценарій', інструмент});
    показатиРозмову();
    return {інструмент, збережених: (await усіСценарії()).length};
  }, [ід, слова]);
  /* стрічка розмови — у висувній панелі: відкриває її дотик «Запитай» (`#pair-handle`), як у неї */
  const відкритиЛист = async () => {
    if (await с.getAttribute("#pair-handle", "aria-expanded") !== "true") await с.click("#pair-handle");
  };
  const знімок = async ім => { await відкритиЛист(); await с.waitForTimeout(300); await с.screenshot({path: path.join(__dirname, префікс + "_" + ім + ".png")}); };
  const в1 = await хід("Видали сценарій Співбесіда в банку");
  await знімок("1_видали");
  const в2 = await хід("Так, видаляй");
  await знімок("2_так_видаляй");
  /* «Збережені» — до її дотику сценарій там є, після — нема (той самий перелік `усіСценарії`) */
  const збережені = async ім => {
    await с.evaluate(() => { const л = document.getElementById("mirror-letter"); if (л && л.open) л.close(); режим('сценарії'); });
    await с.waitForTimeout(400);
    await с.screenshot({path: path.join(__dirname, префікс + "_" + ім + ".png")});
    await с.evaluate(() => режим('сценарій'));
  };
  await збережені("2б_збережені_до_дотику");
  const кнопка = с.locator("#чат-стрічка .картка-інструмента button", {hasText: "Так, видалити"}).last();
  let в3 = null;
  if (await кнопка.count()){
    await відкритиЛист();
    await кнопка.click();
    await с.waitForFunction(() => ЧАТ_П.at(-1).інструмент.done === true, null, {timeout: 5000});
    в3 = await с.evaluate(async () => ({збережених: (await усіСценарії()).length}));
    await знімок("3_дотик_так_видалити");
    await збережені("4_збережені_після_дотику");
  }
  console.log(JSON.stringify({префікс, після_видали: в1, після_так: в2, після_дотику: в3, помилки}, null, 1));
  await б.close();
})();
