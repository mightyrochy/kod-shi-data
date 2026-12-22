// З теки огляду — node розрахунки.mjs. Без пакетів, файлів і мережі.
// Вхід — надруковані числа огляду. Координат кольорів та сирих спостережень у ньому немає.
const assert = (test, what) => { if (!test) throw new Error(what) }
const mean = xs => xs.reduce((a, b) => a + b, 0) / xs.length
const fmt = x => x.toFixed(6)
function distances(points) {
  return points.flatMap((x, i) => points.slice(i + 1).map(y =>
    Math.hypot(...x.map((v, j) => v - y[j]))))
}
function summary(name, xs) {
  const m = mean(xs)
  const sd = Math.sqrt(mean(xs.map(x => (x - m) ** 2))) // усі пари, дільник 6
  console.log(name, xs.map(fmt).join(' '), 'середнє', fmt(m), 'σ', fmt(sd))
  return [Math.min(...xs), m, Math.max(...xs), sd]
}

// Рядки 494–519, 526–542. Власний приклад ΔE76 зі збігом до сотих.
// Крок √369, викид √4100. Назв речей цим точкам не приписуємо.
const A = distances([0, 1, 2, 3].map(i => [85 - 15 * i, 0, 12 * i]))
const B = distances([[10, 0, 0], [10, 0, 0], [10, 0, 0], [60, 40, 0]])
const a = summary('А', A)
const b = summary('Б', B)
assert(a.map(x => x.toFixed(2)).join() === '19.21,32.02,57.63,14.32', 'А')
assert(b.map(x => x.toFixed(2)).join() === '0.00,32.02,64.03,32.02', 'Б')
assert(Math.abs(a[1] - b[1]) < 1e-12, 'Середні відстані')
for (const sim of [d => 1 - d / 100, d => 1 / (1 + d)]) {
  console.log('Середня схожість А, Б', fmt(mean(A.map(sim))), fmt(mean(B.map(sim))))
}

// Рядки 468–488, 544–568. Верхня і нижня частини умовно мають спільну повну висоту.
// Порівнюємо нижні частки з наведеними в огляді, не переобчислюємо ANSUR II.
const phi = (1 + Math.sqrt(5)) / 2
for (const [top, bottom, ref] of [[1, 2, 60.2], [1, phi, 60.2], [2, 3, 60.2],
                                 [3, 5, 60.2], [1, 1, 48.1]]) {
  const part = 100 * bottom / (top + bottom)
  console.log(top, bottom, 'верх, низ (%)', fmt(100 - part), fmt(part), 'Δ в.п.', fmt(part - ref))
}

// Рядки 570–583. Шкала й добуток з огляду, не з корпусу.
for (const [height, bone, features] of [[3, 3, 3], [5, 2, 2.7], [1.8, 3, 5]]) {
  const product = height * bone * features
  assert(Math.abs(product - 27) < 1e-12, 'Добуток')
  console.log(height, bone, features, '→', product)
}

// Рядки 585–596. Логічний приклад для вільного верху і низу.
const shoulder = true, waist = true, closePiece = false, exposed = false
console.log('Якір K-SIL-03, тест K-FIT-06', waist || exposed, shoulder && closePiece && exposed)

// Рядки 294–314, 352. Перевіряємо арифметику за t, F, df, без поправки на множинність.
// Двобічне p(t) = відношення інтегралів cos(θ)^(df−1) після x = √df tan θ.
// Рекурентна формула для парних df і степеня n = df−1.
function tail(t, df) {
  const theta = Math.atan(Math.abs(t) / Math.sqrt(df))
  const s = Math.sin(theta), c = Math.cos(theta)
  let upper = 1 - s, total = 1
  for (let k = 3; k < df; k += 2) {
    upper = ((k - 1) * upper - s * c ** (k - 1)) / k
    total *= (k - 1) / k
  }
  return upper / total
}
const p = tail(3.64, 44)
assert(Math.abs(tail(1, 2) - (1 - 1 / Math.sqrt(3))) < 1e-12, 't(2)')
console.log('t(44) = 3.64, d_z, p, 6p', fmt(3.64 / Math.sqrt(45)), fmt(p), fmt(6 * p))
const F = 9.04, df1 = 2, df2 = 36
const eta = df1 * F / (df1 * F + df2)
console.log('F(2,36) = 9.04, часткова η², p', fmt(eta), fmt((1 - eta) ** (df2 / 2)))

// Рядки 373–377. Чи можливі наведені відсотки при одному знаменнику, без зважування?
for (const n of [725, 316 + 419]) {
  const pct = [69.25, 21.36, 9.39]
  const counts = pct.map(x => Math.round(n * x / 100))
  const rounded = counts.map(k => (100 * k / n).toFixed(2))
  console.log(n, counts.join(' '), rounded.join(' '), rounded.join() === pct.join())
}

// Рядки 394–399. Лише для простої лінійної регресії з константою.
console.log('r² від 0.95', fmt(0.95 ** 2))
