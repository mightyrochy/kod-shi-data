import { readFile } from 'node:fs/promises';

const corpus = new URL('../../../джерела/тема-11_верхній-шар.md', import.meta.url);
const text = await readFile(corpus, 'utf8');

function ruleSection(rule) {
  const heading = '> ### ' + rule + '.';
  const start = text.indexOf(heading);
  if (start === -1) throw new Error('У корпусі немає ' + rule);
  const next = text.indexOf('\n> ### ', start + heading.length);
  return text.slice(start, next === -1 ? undefined : next);
}

function numbers(section, pattern) {
  const found = section.match(pattern);
  if (!found) throw new Error('Числа корпусу змінилися або їх не знайдено');
  return found.slice(1).map(Number);
}

const [hipFrom, hipTo, kneeFrom, kneeTo] = numbers(
  ruleSection('K-OUT-23'), /стегно ≈ (\d+)–(\d+) %, коліно ≈ (\d+)–(\d+) %/,
);
const [jacketFrom, jacketTo] = numbers(
  ruleSection('K-OUT-07'), /stature: (0\.\d+)–(0\.\d+)/,
);
const [hemGap] = numbers(ruleSection('K-OUT-03'), /≈(\d+) см \(4 дюйми\)/);
const height = 168;
const cm = value => value.toFixed(2);

console.log('Зріст ' + height + ' см, суто множення:');
console.log('K-OUT-23 стегно: ' + cm(height * hipFrom / 100) + '–' + cm(height * hipTo / 100) + ' см');
console.log('K-OUT-23 коліно: ' + cm(height * kneeFrom / 100) + '–' + cm(height * kneeTo / 100) + ' см');
console.log('K-OUT-07 чоловічий жакет: ' + cm(height * jacketFrom) + '–' + cm(height * jacketTo) + ' см');

for (const stature of [150, 180]) {
  console.log(stature + ' см: ' + hemGap + ' см = ' + (hemGap / stature * 100).toFixed(2) +
    '%; запропоновані 6% = ' + cm(stature * 0.06) + ' см');
}
console.log('4 дюйми = ' + cm(4 * 2.54) + ' см');
