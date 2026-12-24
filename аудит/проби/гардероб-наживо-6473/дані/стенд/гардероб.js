const d=JSON.parse(fs.readFileSync('/tmp/w/наживо/шафа_ж1.json','utf8')); d.saved=[]; d.closet=JSON.parse(fs.readFileSync('/tmp/w/наживо/шафа50.json','utf8'));
await стор.evaluate(async d=>{await писатиКв('дзеркало:речі:1:'+MirrorRoom.activeProfile(),d)},d); await стор.reload(); await с(9000);
await стор.locator('[data-ux=closet]:visible').first().click(); await с(2500); return {файл:await знім('шафа'),в:await видно()};
