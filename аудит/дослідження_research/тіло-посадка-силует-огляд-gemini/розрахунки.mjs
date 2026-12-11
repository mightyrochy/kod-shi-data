#!/usr/bin/env node
// Розрахунки до РОЗБОРУ.md. Без запитів до мережі й без залежностей.
// node розрахунки.mjs [--ansur жіночий.csv чоловічий.csv] [--описи тека_з_частинами]
const рядок = (мітка, значення) => console.log(мітка, JSON.stringify(значення));

function середнє(ряд) {
  return ряд.reduce((сума, x) => сума + x, 0) / ряд.length;
}

function медіана(ряд) {
  const посортовано = [...ряд].sort((a, b) => a - b);
  const м = Math.floor(посортовано.length / 2);
  return посортовано.length % 2 ? посортовано[м] : (посортовано[м - 1] + посортовано[м]) / 2;
}

function сд(ряд) {
  const м = середнє(ряд);
  return Math.sqrt(ряд.reduce((сума, x) => сума + (x - м) ** 2, 0) / (ряд.length - 1));
}

function число(x) {
  return Number(x.toFixed(6));
}

function антропометрія(csv) {
  // Потрібні поля цілі числові, перед текстовими полями оригінальної таблиці.
  const [шапка, ...рядки] = csv.trim().split(/\r?\n/);
  const колонки = шапка.toLowerCase().split(",");
  const поля = ["stature", "sittingheight", "crotchheight", "trochanterionheight", "iliocristaleheight",
    "lateralmalleolusheight", "biacromialbreadth", "bideltoidbreadth", "shouldercircumference"];
  const індекси = поля.map(поле => колонки.indexOf(поле));
  if (індекси.some(i => i < 0)) throw new Error("Бракує поля ANSUR II");
  const люди = рядки.map(рядок => {
    const значення = рядок.split(",");
    return Object.fromEntries(поля.map((поле, i) => [поле, Number(значення[індекси[i]])]));
  });
  if (люди.some(р => поля.some(п => !Number.isFinite(р[п]) || р[п] <= 0))) {
    throw new Error("Порожня або нечислова мірка ANSUR II");
  }
  const м = Object.fromEntries(поля.map(п => [п, медіана(люди.map(р => р[п]))]));
  const співвідношення = {
    підсіднична: р => (р.stature - р.sittingheight) / р.stature,
    промежина: р => р.crotchheight / р.stature,
    вертлюг: р => р.trochanterionheight / р.stature,
    вертлюг_мінус_кісточка: р => (р.trochanterionheight - р.lateralmalleolusheight) / р.stature,
  };
  return {
    n: люди.length,
    медіани_мм: м,
    плечі_середні_мм: Object.fromEntries(поля.slice(-3).map(п => [п, число(середнє(люди.map(р => р[п])))])),
    частки: Object.fromEntries(Object.entries(співвідношення).map(([к, f]) => {
      const значення = люди.map(f);
      return [к, { за_медіанами: число(f(м)), медіана: число(медіана(значення)),
        середнє: число(середнє(значення)), сд: число(сд(значення)) }];
    })),
  };
}

function ширина_еліпса(обхват, глибина) {
  let нижня = глибина / 2;
  let верхня = обхват / 2;
  const b = глибина / 2;
  for (let крок = 0; крок < 70; крок++) {
    const a = (нижня + верхня) / 2;
    const периметр = Math.PI * (3 * (a + b) - Math.sqrt((3 * a + b) * (a + 3 * b)));
    if (периметр < обхват) нижня = a;
    else верхня = a;
  }
  return нижня + верхня;
}

function частота(період_см, відстань_м) {
  const кут = 2 * Math.atan(період_см / (200 * відстань_м));
  return 1 / (кут * 180 / Math.PI);
}

function арифметика() {
  const ширини = [18, 25].map(глибина => ширина_еліпса(103, глибина));
  const краї = [84 / 162.6, 99 / 162.6, 104 / 167.6];
  рядок("Співвідношення 19 рядків", { частка_двох: число(2 / 19), принти_з_історичним: 8 + 3 });
  рядок("LBR і RSLL за числами огляду", {
    жіноча_промежина: число(78 / 162.6), чоловіча_промежина: число(84.5 / 175.5),
    жіночий_вертлюг: число(84.4 / 162.6), різниця_RSLL_з_округлених: число(0.4829 - 0.4676),
  });
  рядок("Видима межа — умовна геометрія, відсоткові пункти", {
    частки: краї.map(частка => число(100 * частка)),
    зсуви: краї.slice(1).map(частка => число(100 * (частка - краї[0]))),
  });
  рядок("Ширина еліпса в см для обхвату 103 см при глибинах 18 і 25 см", ширини.map(число));
  рядок("Різниця ширин, відношення до 1,5 см", [число(ширини[0] - ширини[1]),
    число((ширини[0] - ширини[1]) / 1.5)]);
  for (const відстань of [1, 2, 3]) {
    рядок(`Цикли на градус з ${відстань} м при періодах 0,2 / 0,5 / 1 / 2 / 7 / 8 / 10 см`,
      [0.2, 0.5, 1, 2, 7, 8, 10].map(p => число(частота(p, відстань))));
  }
  рядок("Частка ширини 36,5 см для мотивів 8 і 10 см", [8, 10].map(p => число(p / 36.5)));
  рядок("Вісім сантиметрів на ширинах 32 і 42 см", [32, 42].map(w => число(8 / w)));
  const [l1, l2] = [45, 55];
  const середина = (l1 + l2) / 2 - 50;
  const вага_світлоти = 1 + 0.015 * середина ** 2 / Math.sqrt(20 + середина ** 2);
  рядок("ΔE00 для нейтральної пари L*=45 і 55 при kL=1 та kL=2",
    [1, 2].map(к => число(Math.abs(l2 - l1) / (к * вага_світлоти))));
  рядок("Відносна зміна 35,8 до 24,2", число((35.8 - 24.2) / 35.8));
  рядок("Коефіцієнт драпірування при радіусах диска 9 і зразка 15, тінь 153π", (153 - 81) / (225 - 81));
}

const ШАБЛОНИ = Object.entries({
  formality: "\\b(?:casual|formal|dressy|elegant|businesslike)\\b",
  armhole: "\\b(?:raglan|set-in sleeves?|dropped shoulders?|drop shoulders?|kimono sleeves?)\\b",
  drape: "\\b(?:drapes? (?:softly|loosely|naturally)|fluid drape|flowing drape|holds? its shape|structured drape)\\b",
  gsm: "\\b\\d{2,3}\\s?(?:GSM|g/m²|g/m2)\\b",
  relief: "\\b(?:raised (?:rib|pattern|texture|pile)|embossed|nubby|ribbed)\\b",
  surface: "\\b(?:rustic|ornamental|decorative|refined)\\b",
  shine: "\\b(?:matte|glossy|shiny|sparkly|lustrous)\\b",
  motif_area: "\\b(?:across the entire|covers? most of|on a small portion of)\\b",
  period: "\\b\\d+(?:\\.\\d+)?\\s*(?:cm|millimet[er]+s?)\\s+apart\\b",
  contrast: "\\b(?:tone-on-tone|tonal (?:print|pattern)|high[- ]contrast (?:print|pattern)|low[- ]contrast (?:print|pattern))\\b",
  camo: "\\b(?:camouflage|military insignia)\\b",
  hem: "\\b(?:ankle-length|knee-length|mid-thigh|mid-calf|hits? (?:at|just below) the (?:hip|knee|ankle))\\b",
  neckline: "\\b(?:(?:deep|shallow|high) (?:v-?neck|scoop|crew neck)|square neckline|boat neckline)\\b",
  leg: "\\b(?:wide[- ]leg(?:ged)?|straight[- ]leg(?:ged)?|tapered (?:legs?|ankles?)|wide leg openings?)\\b",
  lapels: "\\b(?:notched lapels?|peak lapels?|shawl collar|patch pockets?)\\b",
  repeat: "\\b(?:small,? closely spaced|large,? widely spaced|densely packed|scattered (?:flowers|dots)|pattern (?:repeats|is repeated))\\b",
  worn: "\\b(?:pilling|distressed (?:effect|finish)|scuffed heels?)\\b",
}).map(([назва, шаблон]) => [назва, new RegExp(шаблон, "i")]);

function лічити_описи(частини) {
  const іди = new Set();
  const кількість = { рядків: 0, з_текстом: 0, стани: {}, частини: {}, збіги: {}, приклади: {},
    ключі_крамниці: {} };
  const додати = (поле, ключ) => { поле[ключ] = (поле[ключ] ?? 0) + 1; };
  for (const [частина, рядки] of частини) {
    кількість.частини[частина] = рядки.length;
    for (const річ of рядки) {
      кількість.рядків++;
      іди.add(річ.ід);
      додати(кількість.стани, річ.статус);
      const опис = річ.запис?.опис || річ.сирі_відповіді?.[0] || "";
      if (!опис) continue;
      кількість.з_текстом++;
      for (const ключ of Object.keys(річ.запис?.крамниця_каже ?? {})) додати(кількість.ключі_крамниці, ключ);
      for (const [поле, шаблон] of ШАБЛОНИ) {
        const збіг = шаблон.exec(опис);
        if (!збіг) continue;
        додати(кількість.збіги, поле);
        const приклади = кількість.приклади[поле] ??= [];
        if (приклади.length < 5) {
          const уривок = опис.slice(Math.max(0, збіг.index - 37), збіг.index + збіг[0].length + 54);
          приклади.push([частина, річ.ід, уривок.replaceAll("\n", " ")]);
        }
      }
    }
  }
  return { ...кількість, різних_ідів: іди.size };
}

async function для_файлів(аргументи) {
  if (!аргументи.length) return;
  const { readdir, readFile } = await import("node:fs/promises");
  const { join } = await import("node:path");
  const { gunzipSync } = await import("node:zlib");
  const ansur = аргументи.indexOf("--ansur");
  const описи = аргументи.indexOf("--описи");

  if (ansur >= 0) {
    const [жіночий, чоловічий] = аргументи.slice(ansur + 1, ansur + 3);
    if (!жіночий || !чоловічий) throw new Error("--ansur потребує жіночого і чоловічого CSV");
    рядок("ANSUR II, жінки", антропометрія(await readFile(жіночий, "latin1")));
    рядок("ANSUR II, чоловіки", антропометрія(await readFile(чоловічий, "latin1")));
  }
  if (описи >= 0) {
    const тека = аргументи[описи + 1];
    if (!тека) throw new Error("--описи потребує теки з частинами журналу");
    const файли = (await readdir(тека)).filter(імя => /^\d{4}\.jsonl\.gz$/.test(імя)).sort();
    if (!файли.length) throw new Error("У теці нема частин журналу");
    const частини = [];
    for (const файл of файли) {
      const текст = gunzipSync(await readFile(join(тека, файл))).toString("utf8").trim();
      частини.push([Number(файл.slice(0, 4)), текст.split("\n").map(рядок => JSON.parse(рядок))]);
    }
    рядок("Описи каталогу: збіги слів, не точність розмітки", лічити_описи(частини));
  }
}

арифметика();
await для_файлів(process.argv.slice(2));
