const http = require('http'), fs = require('fs'), path = require('path');
const dir = process.env.CAPTURE_DIR;
if (dir) {
  const orig = http.request;
  http.request = function (...a) {
    const o = typeof a[0] === 'object' && !(a[0] instanceof URL) ? a[0] : {};
    const p = o.path || '';
    const req = orig.apply(this, a);
    if (!/\/v1\/(chat|completions|messages|responses)/.test(p)) return req;
    const chunks = [], resp = [];
    const w = req.write.bind(req), e = req.end.bind(req);
    req.write = (c, ...r) => { if (c) chunks.push(Buffer.from(c)); return w(c, ...r); };
    req.end = (c, ...r) => { if (c && typeof c !== 'function') chunks.push(Buffer.from(c)); return e(c, ...r); };
    req.on('response', r => {
      r.on('data', d => resp.push(Buffer.from(d)));
      r.on('end', () => {
        try {
          fs.mkdirSync(dir, { recursive: true });
          const n = String(fs.readdirSync(dir).length + 1).padStart(5, '0');
          fs.writeFileSync(path.join(dir, n + '.json'), JSON.stringify({
            шлях: p, метод: o.method, статус: r.statusCode, час: new Date().toISOString(),
            запит: Buffer.concat(chunks).toString('utf8'), відповідь: Buffer.concat(resp).toString('utf8') }));
        } catch (x) {}
      });
    });
    return req;
  };
}
