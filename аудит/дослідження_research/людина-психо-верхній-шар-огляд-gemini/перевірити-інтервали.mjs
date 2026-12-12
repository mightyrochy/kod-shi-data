import { readFile } from 'node:fs/promises';

const corpus = new URL('../../../джерела/тема-8_психо-шар_первинники.md', import.meta.url);
const text = await readFile(corpus, 'utf8');
const section = text.split('### A.1 What was measured')[1]?.split('### A.2')[0];

function numbers(pattern) {
  const match = section?.match(pattern);
  if (!match) throw new Error('Не знайдено очікуваного твердження в A.1');
  return match.slice(1).map(Number);
}

const [studyOneEstimate, studyOneObserved] = numbers(/Target estimate: \*\*(\d+)%\*\*\. Observer accuracy: \*\*(\d+)%/);
const [studyTwoEstimate, studyTwoObserved] = numbers(/Study 2[\s\S]*?Target estimate: \*\*(\d+)%\*\*\. Observer accuracy: \*\*(\d+)%/);
const [studyOneN] = numbers(/109 Cornell undergraduates: (\d+) targets/);
const [studyTwoN] = numbers(/79 participants, (\d+) targets/);
if (!section?.includes('Dropping the two smallest sessions')) {
  throw new Error('Невідома кількість вилучених сесій');
}
const omitted = 2;
const [studyOneLow, studyOneHigh] = numbers(/\*\*23 percentage points\*\*, 95% CI \*\*\[(\d+), (\d+)\]/);
const [subsetMean, subsetLow, subsetHigh] = numbers(/discrepancy \*\*(\d+) pp\*\*, CI \*\*\[(\d+), (\d+)\]/);
const [studyTwoLow, studyTwoHigh] = numbers(/\*\*40 pp\*\*, 95% CI \*\*\[(\d+), (\d+)\]/);
const [immediate, delayed, delayDf, delayT] = numbers(
  /Immediate condition estimate: \*\*(\d+)%\*\*\. Delayed condition: \*\*(\d+)%\*\*\. t\((\d+)\) = ([\d.]+)/,
);

// Квантилі t(0,975) для однакового двобічного рівня 95%.
const critical = new Map([[12, 2.1788128], [14, 2.1447867], [28, 2.0484071]]);
const round = number => number.toFixed(2);

const comparisons = [
  ['Дослід 1', studyOneN, studyOneEstimate - studyOneObserved, studyOneLow, studyOneHigh],
  ['Дослід 1 без двох сесій', studyOneN - omitted, subsetMean, subsetLow, subsetHigh],
  ['Дослід 2', studyTwoN, studyTwoEstimate - studyTwoObserved, studyTwoLow, studyTwoHigh],
];

for (const [label, n, mean, low, high] of comparisons) {
  // Обидва краї округлено до цілих. Різниця країв має похибку до 1 в. п.
  // Це обернений розрахунок можливого SE, якщо застосовано парний t-інтервал.
  const halfWidth = (high - low) / 2;
  const t = critical.get(n - 1);
  if (!t) throw new Error('Немає критичного t для n=' + n);
  const seLow = (halfWidth - 0.5) / t;
  const seHigh = (halfWidth + 0.5) / t;
  console.log(label + ': n=' + n + ', різниця ' + mean + ' в. п., записаний ДІ [' +
    low + '; ' + high + ']; можливий SE ' + round(seLow) + '–' + round(seHigh) + ' в. п.');
}
console.log('Агреговані середні не визначають розкид парних різниць і не відновлюють ДІ.');

const difference = immediate - delayed;
const se = difference / delayT;
const radius = critical.get(delayDf) * se;
console.log('Дослід 5, окремий приблизний ДІ з округлених t та середніх: ' +
  difference + ' в. п. [' + round(difference - radius) + '; ' + round(difference + radius) + '].');
