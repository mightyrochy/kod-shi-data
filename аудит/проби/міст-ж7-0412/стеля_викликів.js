// Стеля наряду: щонайбільше 2 виклики моста; третій — 599 без мережі.
const M = require('module'); const orig = M._load; let n = 0;
M._load = function(req, ...a){
  const m = orig.call(this, req, ...a);
  if (/справжній_міст\.js$/.test(req) && !m.__cap){
    const f = m.черезСправжнійМіст;
    m.черезСправжнійМіст = async (...x) => { if (++n > 2){ console.log('СТЕЛЯ: виклик ' + n + ' не пущено'); return {статус: 599, сире: '{"error":{"message":"стеля наряду: 2 виклики"}}', заголовки: {}, с: 0}; } console.log('МІСТ виклик №' + n); return f(...x); };
    m.__cap = true;
  }
  return m;
};
