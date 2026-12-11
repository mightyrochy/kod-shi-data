// Відтворення чисел огляду Gemini для #5893. Запуск: node розрахунки.mjs
// Усі дані локальні. В останньому досліді моделюємо шум на заданих Lab,
// тож жодне фото, справжня людина чи результати класифікації у вхід не йдуть.

const toRadians = degrees => degrees * Math.PI / 180;
const toDegrees = radians => radians * 180 / Math.PI;
const hue = (a, b) => (toDegrees(Math.atan2(b, a)) + 360) % 360;

// CIEDE2000, kL = kC = kH = 1.
// Sharma, Wu & Dalal (2005), https://doi.org/10.1002/col.20070.
function deltaE00([l1, a1, b1], [l2, a2, b2]) {
  const cBar = (Math.hypot(a1, b1) + Math.hypot(a2, b2)) / 2;
  const g = (1 - Math.sqrt(cBar ** 7 / (cBar ** 7 + 25 ** 7))) / 2;
  const ap1 = (1 + g) * a1;
  const ap2 = (1 + g) * a2;
  const cp1 = Math.hypot(ap1, b1);
  const cp2 = Math.hypot(ap2, b2);
  const h1 = hue(ap1, b1);
  const h2 = hue(ap2, b2);
  const achromatic = cp1 * cp2 === 0;
  let dh = achromatic ? 0 : h2 - h1;
  if (dh > 180) dh -= 360;
  if (dh < -180) dh += 360;
  const dl = l2 - l1;
  const dc = cp2 - cp1;
  const dH = 2 * Math.sqrt(cp1 * cp2) * Math.sin(toRadians(dh / 2));
  const lp = (l1 + l2) / 2;
  const cp = (cp1 + cp2) / 2;
  let hp = achromatic ? h1 + h2 : (h1 + h2) / 2;
  if (!achromatic && Math.abs(h1 - h2) > 180) hp = (hp + 180) % 360;
  const cos = degrees => Math.cos(toRadians(degrees));
  const t = 1 - 0.17 * cos(hp - 30) + 0.24 * cos(2 * hp)
    + 0.32 * cos(3 * hp + 6) - 0.20 * cos(4 * hp - 63);
  const sl = 1 + 0.015 * (lp - 50) ** 2 / Math.sqrt(20 + (lp - 50) ** 2);
  const sc = 1 + 0.045 * cp;
  const sh = 1 + 0.015 * cp * t;
  const rotation = 30 * Math.exp(-(((hp - 275) / 25) ** 2));
  const rt = -2 * Math.sqrt(cp ** 7 / (cp ** 7 + 25 ** 7)) * Math.sin(toRadians(2 * rotation));
  return Math.sqrt((dl / sl) ** 2 + (dc / sc) ** 2 + (dH / sh) ** 2 + rt * (dc / sc) * (dH / sh));
}

function near(actual, expected, tolerance) {
  if (Math.abs(actual - expected) > tolerance) {
    throw new Error(`Отримано ${actual}, очікували ${expected} ± ${tolerance}`);
  }
}

// Два приклади з таблиці Sharma (включно з ахроматичною парою).
near(deltaE00([50, 2.6772, -79.7751], [50, 0, -82.7485]), 2.0425, 0.00005);
near(deltaE00([50, 0, 0], [50, -1, 2]), 2.3669, 0.00005);
near(deltaE00([50, -1, 2], [50, 0, 0]), 2.3669, 0.00005);

function grayPeak(linear, quadratic, kurtosis, skewness = 0) {
  // Регресуємо Y на X та Q = X² − 1 − skewness × X. Q ортогональний X.
  // Числа Gray дають величини коефіцієнтів. Знаки взято з опису кривої.
  const curved = -Math.sqrt((quadratic - linear) / (kurtosis - 1 - skewness ** 2));
  const slope = Math.sqrt(linear) - curved * skewness;
  return -slope / (2 * curved);
}

console.log('Gray: жіноча вершина (SD), за різних моментів X');
for (const [name, kurtosis, skewness] of [
  ['рівномірний', 1.8, 0],
  ['симетричний трикутний', 2.4, 0],
  ['нормальний', 3, 0],
  ['асиметричний приклад, гамма shape=4', 4.5, 1],
]) {
  console.log(name, grayPeak(0.18, 0.44, kurtosis, skewness).toFixed(3));
}

// Оригінальна таблиця ренотації Newhall–Nickerson–Judd (1943), числовий
// передрук Colour: colour/notation/datasets/munsell/real.py. Освітлювач C,
// спостерігач CIE 1931 2°. Множимо Y на 0.975 для опори на ідеальний дифузор.
const samples = [
  ['5Y 8/10', 8, 10, 0.4376, 0.4601, 59.10, 1.00],
  ['5G 5/8', 5, 8, 0.2511, 0.4107, 19.77, 2.76],
  ['5R 5/10', 5, 10, 0.4747, 0.3227, 19.77, 2.33],
  ['5BG 5/6', 5, 6, 0.2360, 0.3270, 19.77, 3.97],
  ['5P 4/10', 4, 10, 0.2814, 0.1967, 12.00, 3.07],
  ['5PB 4/10', 4, 10, 0.1925, 0.1843, 12.00, 3.33],
];

function labFromMunsell(x, y, luminance) {
  const Y = luminance * 0.975 / 100;
  const X = Y * x / y;
  const Z = Y * (1 - x - y) / y;
  const [whiteX, whiteY] = [0.31006, 0.31616];
  const Xn = whiteX / whiteY;
  const Zn = (1 - whiteX - whiteY) / whiteY;
  const f = t => t > (6 / 29) ** 3 ? Math.cbrt(t) : t / (3 * (6 / 29) ** 2) + 4 / 29;
  return [116 * f(Y) - 16, 500 * (f(X / Xn) - f(Y)), 200 * (f(Y) - f(Z / Zn))];
}

const [yellowL, yellowA, yellowB] = labFromMunsell(...samples[0].slice(3, 6));
const yellowProduct = yellowL * Math.hypot(yellowA, yellowB);
console.log('\nПлощі відносно 5Y 8/10: V×C, C*ab/C, за Манселлом, за Lab, огляд, різниця (%)');
for (const [name, value, chroma, x, y, Y, gemini] of samples) {
  const [l, a, b] = labFromMunsell(x, y, Y);
  const labChroma = Math.hypot(a, b);
  const munsellRatio = 80 / (value * chroma);
  const labRatio = yellowProduct / (l * labChroma);
  console.log(name, [value * chroma, labChroma / chroma, munsellRatio, labRatio, gemini,
    100 * (labRatio / munsellRatio - 1)].map(n => n.toFixed(2)).join(' | '));
}

const mean = data => data.reduce((sum, value) => sum + value, 0) / data.length;
const percentile95 = data => [...data].sort((a, b) => a - b)[Math.ceil(data.length * 0.95) - 1];
console.log('\nВідстань від сірого тієї самої світлоти: L*, C*, мінімум, середнє, максимум ΔE00');
for (const light of [20, 50, 80]) {
  for (const chroma of [2, 5]) {
    const distances = Array.from({ length: 360 }, (_, h) => deltaE00([light, 0, 0],
      [light, chroma * Math.cos(toRadians(h)), chroma * Math.sin(toRadians(h))]));
    console.log(light, chroma, [Math.min(...distances), mean(distances), Math.max(...distances)]
      .map(n => n.toFixed(3)).join(' | '));
  }
}

// LC-generator із фіксованим станом. Нормальний шум — перетворення Бокса–Мюллера.
let state = 5893;
function uniform() {
  state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
  return (state + 0.5) / 2 ** 32;
}
const uniformNoise = () => 10 * uniform() - 5;
const normalNoise = () => 2.5 * Math.sqrt(-2 * Math.log(uniform())) * Math.cos(2 * Math.PI * uniform());
const count = 50_000;
const switchAt = 55; // умовна межа Gemini
const skinExamples = [
  ['світла рожева', [72, 14, 12], 2.1],
  ['світла тепла', [66, 12, 18.5], 2.1],
  ['світла оливкова', [62, 6, 20], 2.1],
  ['глибока холодна', [32, 11, 13], 3.1],
];

console.log('\nСинтетичні точки: розподіл, середнє й p95 ΔE00, >AT (%), середня й p95 помилка кута, переворот (%)');
for (const [name, lab, at] of skinExamples) {
  const baseHue = hue(lab[1], lab[2]);
  for (const [distribution, noise] of [['рівномірний', uniformNoise], ['нормальний', normalNoise]]) {
    const delta = [];
    const angles = [];
    let above = 0;
    let flips = 0;
    for (let i = 0; i < count; i++) {
      const noisy = lab.map(value => value + noise());
      const d = deltaE00(lab, noisy);
      const h = hue(noisy[1], noisy[2]);
      const gap = Math.abs(h - baseHue);
      delta.push(d);
      angles.push(Math.min(gap, 360 - gap));
      if (d > at) above++;
      if ((h >= switchAt) !== (baseHue >= switchAt)) flips++;
    }
    console.log(name, distribution, [mean(delta), percentile95(delta), 100 * above / count,
      mean(angles), percentile95(angles), 100 * flips / count].map(n => n.toFixed(2)).join(' | '));
  }
}

// Двобічне p для t(68) = 2.6, записаного в §15. Підстановка t = sqrt(df) × tan θ
// зводить нормування і верхній хвіст до інтегралів cos(θ)^(df-1).
function integrateStudentAngle(from, to, df) {
  const slices = 2048;
  const step = (to - from) / slices;
  const density = angle => Math.cos(angle) ** (df - 1);
  let sum = density(from) + density(to);
  for (let i = 1; i < slices; i++) {
    sum += (i % 2 === 0 ? 2 : 4) * density(from + i * step);
  }
  return step * sum / 3;
}

const t = 2.6;
const df = 68;
const p = integrateStudentAngle(Math.atan(t / Math.sqrt(df)), Math.PI / 2, df)
  / integrateStudentAngle(0, Math.PI / 2, df);
near(p, 0.0114, 0.0002);
console.log('\nДвобічне p для t(68) = 2,6:', p.toFixed(5));
