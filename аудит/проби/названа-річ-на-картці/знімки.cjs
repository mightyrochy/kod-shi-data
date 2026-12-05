/* Знімки 390×844 картки «Люстерко зрозуміло» після «Хочу вдягти оцю свою синю сукню на роботу» (17506): ядро —
   той самий Python-процес, що в `тест_показу.js` (`bridge.виклик("ядро", …)`), відповідь моделі — записана заглушка
   за договором розмови (робота, річ, бажання). Потім — дотик «Прибрати» на рядку речі.
   Запуск з кореня: node аудит/проби/названа-річ-на-картці/знімки.cjs <префікс> (ДО — на коді main, ПІСЛЯ — гілки).
   Сторінка — шаблон показу з джерел, мережі нема. */
const path = require("path");
const fs = require("fs");
const {spawn} = require("child_process");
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
/* ядро — Python-процес поруч, як `ядроПітонаПроцесом` у `тест_показу.js` */
const п = spawn("python3", ["-u", "-c",
  'import sys, json, bridge\nfor р in sys.stdin:\n    print(json.dumps(json.loads(bridge.виклик("ядро", р)), ensure_ascii=False), flush=True)'],
  {cwd: ДЖ, stdio: ["pipe", "pipe", "inherit"]});
const чекають = []; let буфер = "";
п.stdout.setEncoding("utf8");
п.stdout.on("data", ш => { буфер += ш; let і; while ((і = буфер.indexOf("\n")) >= 0){ const р = буфер.slice(0, і); буфер = буфер.slice(і + 1); чекають.shift()(р); } });
const ядро = вхід => new Promise(в => { чекають.push(в); п.stdin.write(JSON.stringify(JSON.parse(вхід)) + "\n"); });
const СЛОВА = "Хочу вдягти оцю свою синю сукню на роботу";
const ВІДПОВІДЬ = {reply: "Записала: на роботу, у своїй синій сукні.", need: "case",
  facts: {occasion: {value: "work", quote: "на роботу"}},
  named_items: [{type: "sheath_dress", colour: "blue", hers: "yes", quote: "оцю свою синю сукню"}],
  wishes: [{value: "sheath_dress", quote: "вдягти оцю свою синю сукню"}]};
(async () => {
  const б = await chromium.launch();
  const с = await б.newPage({viewport: {width: 390, height: 844}, deviceScaleFactor: 2, reducedMotion: "reduce"});
  const помилки = [], попередження = [];
  с.on("pageerror", е => помилки.push(String(е)));
  с.on("console", м => { if (м.type() === "warning" && /core/.test(м.text())) попередження.push(м.text()); });
  await с.exposeFunction("__ядроПітона", ядро);
  await с.route("**/*", r => r.request().url().startsWith("https://mightyrochy.github.io/kod-shi-data/")
    ? r.fulfill({body: html, contentType: "text/html; charset=utf-8"}) : r.abort());
  await с.goto("https://mightyrochy.github.io/kod-shi-data/показ.html#ядро=1");
  await с.waitForFunction(() => typeof Екран !== "undefined" && Екран.стан.запущено === true, null, {timeout: 20000});
  await с.waitForFunction(() => !(document.getElementById("mirror-intro") || {}).open, null, {timeout: 5000});
  await с.evaluate(відповідь => {
    ПРОФІЛЬ_СТВОРЕНО = true; режим('сценарій'); МІСТ_П.токен = 'tok-a1';
    транспортМостуП = async (ім, вхід) => ім === 'ядро' ? JSON.parse(await window.__ядроПітона(вхід)) : {помилка: 'не цей міст: ' + ім};
    відповідьМоделіЯдруП = async з => {
      const схема = з.модель.response_format.json_schema.schema;
      return {текст: JSON.stringify({app_action: {intent: 'not_requested'}, ...відповідь,
        facts: {...Object.fromEntries(схема.properties.facts.required.map(п => [п, null])), ...відповідь.facts}})};
    };
  }, ВІДПОВІДЬ);
  await с.fill("#чат-поле", СЛОВА);
  await с.evaluate(async () => { await слатиЧатП(); await ЧЕРГА_РОЗМОВИ_ЯДРА_П; });
  /* «Моя нагода» (сторінка `understood` дзеркала) відкривається входом у сценарій, коли нагода вже є — як після
     повернення з бібліотеки */
  await с.evaluate(() => { режим('бібліотека'); });
  await с.waitForTimeout(200);
  await с.evaluate(() => { режим('сценарій'); });
  await с.waitForFunction(() => document.documentElement.dataset.pairPage === 'understood', null, {timeout: 5000});
  const знімок = async ім => { await с.waitForTimeout(300); await с.screenshot({path: path.join(__dirname, префікс + "_" + ім + ".png")}); };
  const рядки = () => с.evaluate(() => рядкиЯдраСловамиП(картаСценаріюЯдраП()).map(р => [р.поле, р.назва, р.уривок]));
  const до = await рядки();
  await знімок("1_картка");
  const прибрати = с.locator('[data-ux="pair-core-remove"][data-value="названі_речі"]');
  let після = null;
  if (await прибрати.count()){
    await прибрати.first().scrollIntoViewIfNeeded();
    await прибрати.first().click();
    await с.evaluate(() => ЧЕРГА_РОЗМОВИ_ЯДРА_П);
    після = await рядки();
    await знімок("2_після_прибрати");
  }
  console.log(JSON.stringify({префікс, рядки: до, після_прибрати: після, не_записано: await с.evaluate(() => картаСценаріюЯдраП().не_записано),
    помилки, попередження}, null, 1));
  await б.close(); п.kill();
})();
