/* Разовий локальний перегляд макета до надходження запису дня. Працює лише з копією HTML.
   node проби/макет_7837.cjs /tmp/показ.html /tmp/амара.html */
const fs = require('node:fs');
const path = require('node:path');
const {товари, ...запис} = require('../фікстури/макет_7837.json');
const [вхід, вихід] = process.argv.slice(2);
const фото = path.join(__dirname, '../../аудит/проби/люди-7813', запис.портрет);
запис.портрет = 'data:image/jpeg;base64,'+fs.readFileSync(фото).toString('base64');
const rows = товари.map(р=>[р.id,р.name,'','',р.shop,р.price,р.color,р.hue,'',[],'','',р.available]);
const полиця = Buffer.from(JSON.stringify({meta:{count:rows.length},rows})).toString('base64');
const сценарій = `<script>
window.MirrorFiles = {...window.MirrorFiles,'catalog.json.gz':'data:application/json;base64,${полиця}'};
ІСТОРІЇ_П.push(${JSON.stringify(запис).replaceAll('<','\\u003c')});
Екран.перемалювати('знайомство');
</script>`;
fs.writeFileSync(вихід,fs.readFileSync(вхід,'utf8').replace('</body>',()=>сценарій+'</body>'),{flag:'wx'});
