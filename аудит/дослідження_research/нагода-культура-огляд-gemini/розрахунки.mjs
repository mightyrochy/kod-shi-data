// Запуск з теки огляду: node розрахунки.mjs
// Джерела чисел: огляд, рядки 573–717, і тема 5, частина VIII.
// Нове ядро: формальність.py:226,302,624–699; ядро/правила_речі/ошатність.py;
// ядро/величини/ошатність.py. Це незалежне відтворення формул, без моделі й каталогу.

function assertEqual(actual, expected, label) {
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    throw new Error(label + ": " + JSON.stringify(actual) + " != " + JSON.stringify(expected));
  }
}

const total = 441;
const percentage = (count, population = total, decimals = 2) =>
  (100 * count / population).toFixed(decimals);
const reported = [0.9, 8.6, 16.3, 29.5, 21.8, 13.4, 7.5, 2.0];
const bins = Array.from({ length: total + 1 }, (_, count) => count);
const solutions = reported.map(value =>
  bins.filter(count => percentage(count, total, 1) === value.toFixed(1)));
assertEqual(solutions.map(counts => counts.length), reported.map(() => 1), "округлення");
const counts = solutions.map(([count]) => count);
const distribution = counts.flatMap((count, spread) => Array(count).fill(spread));
assertEqual(distribution.length, total, "розмір вибірки");
const weighted = distribution.reduce((sum, spread) => sum + spread, 0);
const median = distribution[Math.floor(total / 2)];
const accepted = distribution.filter(spread => spread <= 2).length;
const rejected = total - accepted;
assertEqual([counts, weighted, median, accepted, rejected],
  [[4, 38, 72, 130, 96, 59, 33, 9], 1512, 3, 114, 327], "частина VIII");
console.log("Частоти:", counts.join(", "));
console.log("Середнє:", (weighted / total).toFixed(4), "медіана:", median);
console.log("Точки: пройшло", accepted, percentage(accepted) + "%; відхилено", rejected,
  percentage(rejected) + "%");

const factorizations = [];
for (let upper = 1; upper <= 24; upper++) {
  for (let lower = upper; lower <= 24; lower++) {
    const shoes = total / (upper * lower);
    if (Number.isInteger(shoes) && shoes >= lower && upper + lower + shoes <= 24) {
      factorizations.push([upper, lower, shoes]);
    }
  }
}
assertEqual(factorizations, [[7, 7, 9]], "факторизація за припущення ≤24");

const gap = ranges => Math.max(0,
  Math.max(...ranges.map(([lo]) => lo)) - Math.min(...ranges.map(([, hi]) => hi)));
const values = Array.from({ length: 10 }, (_, index) => index + 1);
const triples = values.flatMap(a => values.flatMap(b => values.map(c => [a, b, c])));
const counterexamples = triples.filter(points =>
  (Math.max(...points) - Math.min(...points) <= 2)
  !== (gap(points.map(point => [Math.max(1, point - 1), Math.min(10, point + 1)])) === 0));
assertEqual(counterexamples.length, 0, "точковий розкид і перетин ±1");
console.log("Трійок на повній шкалі з різними висновками для точок і ±1:", counterexamples.length);

const withoutTolerance = rejected - 7 + 58;
const withTolerance = rejected - 132;
assertEqual([withoutTolerance, withTolerance], [378, 195], "баланс заявлених переходів");
console.log("Post-width без допуску:", withoutTolerance, percentage(withoutTolerance) + "%;",
  "знято", percentage(7, rejected) + "%, додано 58");
console.log("Post-width + 2:", withTolerance, percentage(withTolerance) + "%;",
  "знято", percentage(132, rejected) + "%, додано 0 за звітом");
console.log("Частки 4/12, 4/10, 16/24:", percentage(4, 12) + "%,",
  percentage(4, 10) + "%,", percentage(16, 24) + "%");

const widen = ([lo, hi], increment) => [lo + increment, hi + increment];
assertEqual([widen([7, 9], 2), widen([8, 9], 2), widen([3, 4], 0.5)],
  [[9, 11], [10, 11], [3.5, 4.5]], "сирий вечірній зсув");
for (const [label, range] of Object.entries({
  "парк": [2, 3], "спортзал": [1, 2], "дорога": [2, 4], "дім": [1, 2]
})) {
  console.log("Історичне пласке +1,", label, range, "→", widen(range, 1));
}

const centre = ([lo, hi]) => (lo + hi) / 2;
const allowedDistance = (firstWidth, secondWidth, tolerance = 2) =>
  (firstWidth + secondWidth) / 2 + tolerance;
assertEqual([allowedDistance(2, 3), allowedDistance(3, 3)], [4.5, 5], "відстань центрів");
const example = [[3, 5], [7, 10], [4, 6]];
assertEqual([gap(example), centre(example[1]) - centre(example[0])], [2, 4.5],
  "контрприклад Gemini");

const ladder = [
  ["home", 1, 2], ["everyday", 3, 4], ["neat", 5, 6], ["smart", 7, 7],
  ["formal", 8, 8], ["very_smart", 9, 9], ["ceremonial", 10, 10]
];
function rung(number) {
  const index = ladder.findIndex(([, , upper]) => number <= upper);
  return index === -1 ? ladder.length - 1 : index;
}
const rungs = limits => limits.map(rung);
const intersects = ([lo, hi], [targetLo, targetHi]) => hi >= targetLo && lo <= targetHi;

function inspect(ranges, occasion) {
  const known = ranges.filter(range => range !== null);
  const pool = ranges.map(range => range === null ? "невідомо" :
    occasion === null ? "без смуги" : intersects(range, occasion) ? "так" : "поза смугою");
  if (!known.length) {
    return { pool, level: null, gap: 0, gapFinding: false, offOccasion: null };
  }
  const converted = known.map(rungs);
  const low = Math.max(...converted.map(([lower]) => lower));
  const high = Math.min(...converted.map(([, upper]) => upper));
  const level = low <= high ? [low, high] : [Math.floor((low + high) / 2), Math.ceil((low + high) / 2)];
  const spread = Math.max(0, low - high);
  const target = occasion && rungs(occasion);
  const offOccasion = !target ? null :
    level[1] < target[0] ? "below" : level[0] > target[1] ? "above" : null;
  return { pool, level, gap: spread, gapFinding: spread > 2, offOccasion };
}

const cases = [
  { label: "інтервали Gemini, без смуги", ranges: example, target: null,
    expected: { pool: ["без смуги", "без смуги", "без смуги"], level: [2, 3], gap: 1, gapFinding: false, offOccasion: null } },
  { label: "ті самі інтервали, Black Tie", ranges: example, target: [9, 9],
    expected: { pool: ["поза смугою", "так", "поза смугою"], level: [2, 3], gap: 1, gapFinding: false, offOccasion: "below" } },
  { label: "нейтральні шари для охайної нагоди", ranges: [[5, 7], [4, 6], [5, 6]], target: [5, 6],
    expected: { pool: ["так", "так", "так"], level: [2, 2], gap: 0, gapFinding: false, offOccasion: null } },
  { label: "взуття з відомим розривом", ranges: [[7, 9], [8, 9], [3, 4]], target: [9, 9],
    expected: { pool: ["так", "так", "поза смугою"], level: [2, 3], gap: 3, gapFinding: true, offOccasion: "below" } },
  { label: "та сама трійка, запис взуття мовчить", ranges: [[7, 9], [8, 9], null], target: [9, 9],
    expected: { pool: ["так", "так", "невідомо"], level: [4, 5], gap: 0, gapFinding: false, offOccasion: null } },
  { label: "самих проміжків замало для особливостей запрошення",
    ranges: [[5, 9], [5, 9], [5, 9]], target: [9, 9],
    expected: { pool: ["так", "так", "так"], level: [2, 5], gap: 0, gapFinding: false, offOccasion: null } }
];
for (const { label, ranges, target, expected } of cases) {
  const result = inspect(ranges, target);
  assertEqual(result, expected, label);
  const names = result.level?.map(index => ladder[index][0]).join("–") ?? "невідомо";
  console.log(label + ":", result.pool.join(", "), "| рівень", names, "| розрив", result.gap,
    "| заява про розрив", result.gapFinding, "| проти нагоди", result.offOccasion ?? "—");
}

const lifts = { neat: [0.5, 1], smart: [1, 2], formal: [2, 2] };
function evening(code, { evening = true, wedding = false, business = false, written = false } = {}) {
  if (!evening || wedding || business || written || !lifts[code]) return code;
  const [, , upper] = ladder.find(([name]) => name === code);
  return ladder[rung(Math.min(upper + lifts[code][1], 8))][0];
}
const eveningCases = [
  ["home", {}, "home"], ["everyday", {}, "everyday"], ["neat", {}, "smart"],
  ["smart", {}, "formal"], ["formal", {}, "formal"], ["very_smart", {}, "very_smart"],
  ["ceremonial", {}, "ceremonial"], ["smart", { wedding: true }, "smart"],
  ["smart", { business: true }, "smart"], ["smart", { written: true }, "smart"]
];
for (const [code, scenario, expected] of eveningCases) {
  assertEqual(evening(code, scenario), expected, "вечірній щабель " + code);
}
console.log("Вечірня формула:", eveningCases.map(([code, , result]) => code + "→" + result).join(", "));

const weddingRecord = { occasion: "wedding_guest", evening: true };
const declaredEvening = evening("smart", { evening: weddingRecord.evening, wedding: true });
const fromSituation = evening("smart", { evening: weddingRecord.evening });
assertEqual([declaredEvening, fromSituation], ["smart", "formal"], "ситуація без ознаки весілля");
console.log("Вечірнє весілля зі щаблем smart:", declaredEvening,
  "із переданим винятком;", fromSituation, "коли _виведено передає лише частину дня");

console.log("Fashion4Events, заявлена сума:", 317174 + 94592);
console.log("HAT, відносна зміна AUC:", percentage(0.6565 - 0.5675, 0.5675) + "%,",
  percentage(0.6159 - 0.5158, 0.5158) + "%");
console.log("Точні ряди старого експерименту й матрицю Gemini для 57 випадків не опубліковано в матеріалах огляду.");
