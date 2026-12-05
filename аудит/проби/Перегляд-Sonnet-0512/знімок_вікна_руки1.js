// Прилад проби: після знімка елемента картки руки 1 — ще знімки вікна 390×844 (як бачить телефон).
const pw = require('playwright');
let пропатчено = false;
function patchEl(proto) {
  if (пропатчено) return; пропатчено = true;
  const orig = proto.screenshot;
  proto.screenshot = async function (opts) {
    const r = await orig.call(this, opts);
    const p = (opts && opts.path) || '';
    if (/kartka_poz\d+_ruka1_/.test(p)) {
      const page = (await this.ownerFrame()).page();
      await page.evaluate(() => { const s = document.getElementById('стенд-знімок'); if (s) s.remove(); });
      await this.evaluate(e => e.scrollIntoView({block: 'start'}));
      await page.waitForTimeout(800);
      await page.screenshot({path: p.replace('.png', '_vikno1.png')});
      await this.evaluate(e => { const h = [...e.querySelectorAll('*')].find(x => /^Чому цей образ$/.test((x.textContent || '').trim()) && x.children.length === 0); if (h) h.scrollIntoView({block: 'start'}); });
      await page.waitForTimeout(800);
      await page.screenshot({path: p.replace('.png', '_vikno2.png')});
      await page.evaluate(() => { const с = document.createElement('style'); с.id = 'стенд-знімок'; с.textContent = '.панель, #ші-пілюля { visibility: hidden !important }'; document.head.appendChild(с); });
      console.log('   знімки вікна (прилад перегляду):', p.replace('.png', '_vikno{1,2}.png'));
    }
    return r;
  };
}
function hookPage(pg) {
  const o$ = pg.$.bind(pg);
  pg.$ = async (...a) => { const e = await o$(...a); if (e) patchEl(Object.getPrototypeOf(e)); return e; };
}
const ol = pw.chromium.launch;
pw.chromium.launch = async function (...a) {
  const b = await ol.apply(this, a);
  const onp = b.newPage.bind(b);
  b.newPage = async (...x) => { const pg = await onp(...x); hookPage(pg); return pg; };
  const onc = b.newContext.bind(b);
  b.newContext = async (...x) => { const c = await onc(...x); c.on('page', hookPage); const cnp = c.newPage.bind(c); c.newPage = async (...y) => { const pg = await cnp(...y); hookPage(pg); return pg; }; return c; };
  return b;
};
