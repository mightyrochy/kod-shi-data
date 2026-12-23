/* Крамниця, що віддає замість фото сторінку захисту (200 text/html), — відмова крамниці, а не втрата показом (#7002).
   Вхід — листи мережі, як їх пише стенд. Запуск: node --test аудит/проби/тест_стенд_кадри.js */
const {test} = require('node:test'), assert = require('node:assert');
const {кадриМережі} = require('./рв6_стенд.js');

test('200 із HTML — відмова, 200 із картинкою — прийшло', () => {
  const к = кадриМережі([
    'IMGRESP 200 https://alot.com.ua/imgs/b946.jpg text/html',
    'IMGRESP 200 https://rito.ua/a.webp image/webp',
    'IMGRESP 403 https://attico.ua/b.jpg text/html',
    'IMGFAIL https://x.ua/c.jpg · net::ERR_FAILED',
  ]);
  assert.deepEqual([...к.прийшли], ['https://rito.ua/a.webp']);
  assert.deepEqual([...к.відмовлені], ['https://alot.com.ua/imgs/b946.jpg', 'https://attico.ua/b.jpg', 'https://x.ua/c.jpg']);
});
