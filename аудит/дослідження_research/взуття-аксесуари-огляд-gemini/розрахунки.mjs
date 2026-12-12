// node розрахунки.mjs
// Відтворення прикладів огляду. Припущення позначено в рядках виводу.
const assertNear = (actual, expected, tolerance = 1e-8) => {
  if (Math.abs(actual - expected) > tolerance) {
    throw new Error(`Отримано ${actual}, очікувано ${expected} ± ${tolerance}`);
  }
};

const round = (n, digits = 2) => Number(n.toFixed(digits));

function ellipsePerimeter(width, depth) {
  const a = width / 2;
  const b = depth / 2;
  const h = ((a - b) / (a + b)) ** 2;
  return Math.PI * (a + b) * (1 + (3 * h) / (10 + Math.sqrt(4 - 3 * h)));
}

console.log("1. Зап’ясток: 85% ширини еліпса — припущення огляду");
const wristRatio = 1.5;
const ellipsePerWidth = ellipsePerimeter(1, 1 / wristRatio);
const circle = 0.8 / Math.PI;
const ellipse = 0.85 / ellipsePerWidth;
assertNear(round(ellipsePerWidth, 3), 2.644, 0.001);
assertNear(round((1 - circle / ellipse) * 100, 1), 20.8, 0.1);
for (const c of [142, 150, 154, 155, 160, 168, 176, 191]) {
  console.log(`  C=${c} мм: коло ${round(circle * c)}, еліпс ${round(ellipse * c)}, різниця ${round((ellipse - circle) * c)} мм`);
}
for (const ratio of [1.45, 1.5, 1.55]) {
  const flat = 0.85 / ellipsePerimeter(1, 1 / ratio);
  console.log(`  Ширина/товщина ${ratio}: коефіцієнт ${round(flat, 4)}, різниця відносно еліпса ${round((1 - circle / flat) * 100, 1)}%`);
}
console.log("  Корпус 34 мм + 6–9 мм = 40–43 мм; 36 мм + 6–9 мм = 42–45 мм");

console.log("2. Устілка: невикористовуваний носок — припущення, не дані колодки");
const foot = 240;
const insole = 245;
for (const [shape, deadSpace, expected] of [
  ["квадратний", 0, 5], ["круглий", 4, 1], ["мигдалевий", 10, -5], ["гострий", 18, -13],
]) {
  const free = insole - foot - deadSpace;
  assertNear(free, expected);
  console.log(`  ${shape}: ${insole} − ${foot} − ${deadSpace} = ${free} мм`);
}
console.log(`  15 DEN = ${round(15 * 10000 / 9000)} dtex`);

console.log("3. Оправа: знак децентрації, заготовка, похибка центрування");
for (const [a, dbl, pd, expected] of [[48, 18, 68, -1], [54, 18, 58, 7]]) {
  const dec = (a + dbl - pd) / 2;
  const blankMargin = 2 * Math.abs(dec) + 2;
  assertNear(dec, expected);
  console.log(`  ${a}–${dbl}, PD ${pd}: ${dec} мм/око, ${dec < 0 ? "назовні" : "усередину"}; заготовка ED + ${blankMargin} мм (з запасом 2 мм)`);
}
const prism = (2 / 10) * 6;
assertNear(prism, 1.2);
const radius = 1000 * (1.67 - 1) / 6;
const sag = (r) => radius - Math.sqrt(radius ** 2 - r ** 2);
const paraxialSag = (r) => r ** 2 / (2 * radius);
assertNear(round(paraxialSag(24), 2), 2.58);
assertNear(round(paraxialSag(32), 2), 4.59);
console.log(`  Похибка 2 мм при |D|=6: ${round(prism)} Δ; сагіта сферичної поверхні: ${round(sag(24))} → ${round(sag(32))} мм, +${round(sag(32) - sag(24))} мм`);
console.log(`  Параксіальне наближення: ${round(paraxialSag(24))} → ${round(paraxialSag(32))} мм, +${round(paraxialSag(32) - paraxialSag(24))} мм`);

console.log("4. Сумка: вертикальні проєкції; 22 см корпус, 7 см поправка — припущення");
for (const height of [175, 158]) {
  const shoulderToHip = (0.818 - 0.515) * height;
  const cases = [0, 7].map((diagonalReduction) => [55, 60].map((drop) =>
    round(drop - diagonalReduction + 22 - shoulderToHip)));
  assertNear(cases[0][0], height === 175 ? 23.98 : 29.13, 0.01);
  console.log(`  ${height} см: плече–стегна ${round(shoulderToHip)} см; нижче стегон на плечі ${cases[0].join("–")} см, умовний кросбоді ${cases[1].join("–")} см`);
}

console.log("5. Підбор: рівні дослідів і відносний тиск, поріг між рівнями не ідентифіковано");
const cm = (inches) => inches * 2.54;
const pressureRise = (2.83 / 1.16 - 1) * 100;
assertNear(cm(2), 5.08);
assertNear(cm(3), 7.62);
assertNear(round(pressureRise, 1), 144.0, 0.1);
console.log(`  2–3 дюйми = ${cm(2)}–${cm(3)} см, проміжок ${round(cm(3) - cm(2))} см`);
console.log(`  1,16 → 2,83 кПа/кг: +${round(pressureRise, 1)}%; ця пара точок не задає криву між ними`);
console.log("  Сходи: 1, 3, 5, 7 см. Lee: 0, 4,5, 8 см. Спільного виміряного порога нема");

function статистикаANSUR(csv) {
  const [header, ...lines] = csv.trimEnd().split(/\r?\n/);
  const fields = header.toLowerCase().split(",");
  const required = ["wristcircumference", "stature", "acromialheight", "trochanterionheight"];
  const indices = required.map((key) => fields.indexOf(key));
  if (indices.includes(-1)) throw new Error("У CSV бракує однієї з мірок ANSUR II");
  const rows = lines.map((line) => {
    const columns = line.split(",");
    return indices.map((index) => Number(columns[index]));
  });
  const wrists = rows.map(([wrist]) => wrist).sort((a, b) => a - b);
  const mean = (values) => values.reduce((sum, n) => sum + n, 0) / values.length;
  const quantile = (fraction) => {
    const position = fraction * (wrists.length - 1);
    const lo = Math.floor(position);
    return wrists[lo] + (position - lo) * (wrists[Math.ceil(position)] - wrists[lo]);
  };
  const share = (predicate) => round(100 * wrists.filter(predicate).length / wrists.length);
  return {
    n: wrists.length,
    wristMeanMm: round(mean(wrists)),
    wristP05P50P95Mm: [0.05, 0.5, 0.95].map((q) => round(quantile(q))),
    wristUnder178Pct: share((mm) => mm < 178),
    wristUnder152Pct: share((mm) => mm < 152),
    wristAtMost152Pct: share((mm) => mm <= 152),
    acromialHeightPct: round(100 * mean(rows.map(([, stature, shoulder]) => shoulder / stature))),
    trochanterionHeightPct: round(100 * mean(rows.map(([, stature, , hipLandmark]) => hipLandmark / stature))),
  };
}

// Додаткова звірка: node розрахунки.mjs "<CSV жінок>" "<CSV чоловіків>".
if (typeof process !== "undefined" && process.argv.length > 2) {
  import("node:fs").then(({ readFileSync }) => {
    for (const path of process.argv.slice(2)) {
      console.log(path, статистикаANSUR(readFileSync(path, "latin1")));
    }
  });
}
