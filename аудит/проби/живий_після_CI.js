/* Записані сцени PR: регрес — падіння; застарілий запис лише друкується — його оновлює прогін пачки (власник 05.12). */
const fs = require('fs'), path = require('path');

async function перевірити(тека) {
  const підсумок = JSON.parse(fs.readFileSync(path.join(тека, 'підсумок.json'), 'utf8'));
  if (підсумок.some(р => р.стан === 'регрес')) throw new Error('Приймання виявило регрес');
  const застарілі = підсумок.filter(р => р.стан === 'запис застарів');
  if (застарілі.length)
    console.log('Запис застарів (оновить прогін пачки): ' + застарілі.map(р => р.сцена || р.id || '?').join(', '));
}

if (require.main === module) {
  перевірити(process.argv[2])
    .then(() => console.log('✔ записані сцени без регресу'))
    .catch(помилка => { console.error(помилка.message); process.exitCode = 1; });
}
module.exports = {перевірити};
