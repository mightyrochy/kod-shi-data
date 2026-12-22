// node аудит/дослідження_research/стилі-реєстри-огляд-gemini/перевірити.mjs
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

function audit(corpus, oldResult = null) {
  const blocks = [...corpus.matchAll(/^> ### (K-REG-(?:1\d|2[0-2]))\./gm)];
  const markers = new Map(blocks.map((match, index) => {
    const block = corpus.slice(match.index, blocks[index + 1]?.index);
    const lexicon = block.split("**Лексика-кандидат:**")[1].split("**Провенанс")[0];
    const words = [...lexicon.matchAll(/«([^»]+)»/g)].map(quoted => quoted[1].toLowerCase());
    return [match[1], words];
  }));
  const titles = [
    "Світшот чоловічий оверсайз без принта бавовна",
    "Чорна сукня-футляр з еко-шкіри ділова класична",
    "Лляна мінімалістична сукня максі бежева без принта",
    "Шкіряні лофери на грубій підошві бежеві",
    "В'язаний вовняний кардиган оверсайз бежевий",
    "Класична шкіряна сумка-шопер",
    "Сорочка у смужку",
    "Худі карго",
  ];
  const match = titles.map((title, i) => ({
    title,
    raw: Object.fromEntries([...markers].map(([id, words]) =>
      [id, words.filter(word => title.toLowerCase().includes(word))]).filter(([, words]) => words.length)),
    ...(oldResult ? { old: oldResult[i] } : {}),
  }));

  function tail(n, k, p) {
    let term = (1 - p) ** n;
    let total = 0;
    for (let i = 0; i <= n; i++) {
      if (i >= k) total += term;
      term *= (n - i) / (i + 1) * p / (1 - p);
    }
    return total;
  }

  function test(n) {
    let k = 0;
    while (tail(n, k, 0.5) > 0.05) k++;
    return { n, k, alpha: tail(n, k, 0.5), power: tail(n, k, 0.7) };
  }

  function wilson(n, hits) {
    const z = 1.959963984540054;
    const p = hits / n;
    const center = (p + z * z / (2 * n)) / (1 + z * z / n);
    const half = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n);
    return [center - half, center + half];
  }

  const first = Array.from({ length: 100 }, (_, i) => test(i + 1)).find(row => row.power >= 0.8);
  const equal = [23, 24, 30, 37].map(n => ({ ...test(n), wilson: wilson(n, Math.round(n * 0.7)) }));
  const rare = [0.01, 0.02, 0.04, 0.06].map(p => {
    const n = Math.round(300 * p);
    return { p, n, fewerThanFive: 1 - tail(300, 5, p), wilson: wilson(n, Math.round(n * 0.7)) };
  });
  // Ілюстрація, а не лічба каталогу. Суми частот дорівнюють 1,30 мітки/офер.
  const assumed = [0.28, 0.22, 0.19, 0.16, 0.09, 0.08, 0.07, 0.04, 0.04, 0.02, 0.04, 0.06, 0.01];
  const belowFirst = [300, 500].map(n => ({
    n,
    expected: assumed.map(p => n * p),
    below: assumed.filter(p => n * p < first.n).length,
  }));
  const worstCaseNormal = [0.1, 0.05].map(e => Math.ceil(1.959963984540054 ** 2 * 0.25 / (e * e)));
  const atPointSevenNormal = Math.ceil(1.959963984540054 ** 2 * 0.7 * 0.3 / 0.1 ** 2);

  const part = corpus.split("# ЧАСТИНА III — Пари реєстрів")[1].split("# ЧАСТИНА IV")[0];
  const positive = part.match(/Когерентні[^:]+:\s*([^]*?)\.\n\n/)[1].replace(/\n/g, " ");
  const negative = part.match(/Конфліктні[^:]+:\s*([^]*?)\.\n\n/)[1].replace(/\n/g, " ");
  const together = positive.split(" · ").map(row => row.trim());
  const conflicting = negative.split(" · ").map(row => row.trim());
  const condition = conflicting.pop();
  const bothPairs = [...together, ...conflicting];
  const triples = [
    ["quiet luxury", "преппі", "воркер"], ["бохо", "воркер", "преппі"],
  ].map(([a, b, c]) => {
    const relation = (one, two) => {
      const names = [one, two].sort().join(" × ");
      const has = pairs => pairs.some(row => row.replace(/ \([^)]*\)/g, "").split(" × ").sort().join(" × ") === names);
      return has(together) ? "+" : has(conflicting) ? "-" : "—";
    };
    return { a, b, c, ab: relation(a, b), bc: relation(b, c), ac: relation(a, c) };
  });
  const full = (markers.size * (markers.size - 1)) / 2;
  return {
    match, first, equal, rare, belowFirst, worstCaseNormal, atPointSevenNormal,
    pairs: { together, conflicting, condition, full, unspecified: full - bothPairs.length, triples },
    dominance: { twoOfThreeGap: (2 - 1) / 3, legacyThreshold: 0.34, elapsedM06: (Date.UTC(2026, 8, 5) - Date.UTC(2025, 11, 31)) / 86400000 },
    runwaySharePercent: 100 * 24 / 8703,
  };
}
const files = new URL("../../../джерела/", import.meta.url);
const corpus = readFileSync(new URL("тема-13_стилі-реєстри.md", files), "utf8");
const firstPass = audit(corpus);
const code = `
import json
import sys
from реєстри import реєстр_речі

titles = json.load(sys.stdin)
print(json.dumps([
    {key: result[key] for key in ("сирі", "збіги")}
    for result in (реєстр_речі({"назва": title}) for title in titles)
], ensure_ascii=False))
`;
const old = process.argv.includes("--без-старого-коду") ? null : spawnSync("python3", ["-B", "-c", code], {
  cwd: fileURLToPath(files),
  input: JSON.stringify(firstPass.match.map(row => row.title)),
  encoding: "utf8",
});
if (old?.error) throw old.error;
if (old && old.status !== 0) throw new Error(old.stderr);
const result = old ? audit(corpus, JSON.parse(old.stdout)) : firstPass;
console.log(JSON.stringify(result, null, 2));
