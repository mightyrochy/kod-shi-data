/* ПРОБА з GET зібраного worker.js. Замість моделі — відповідь із #7679. */
const assert = require("node:assert/strict");
const {JSDOM} = require("jsdom");

(async () => {
  const збірка = require("node:fs").readFileSync(require.resolve("../worker.js"));
  const {default: міст} = await import("data:text/javascript;base64," + збірка.toString("base64"));
  const адреса = "https://bridge.example/", сторінка = "https://app.example";
  const стор = await міст.fetch(new Request(адреса), {});
  const {window} = new JSDOM(await стор.text(), {url:сторінка, runScripts:"dangerously"});
  const поле = і => window.document.getElementById(і);
  const токен = "test-only";
  const env = {ALLOWED_ORIGINS:сторінка, TESTER_TOKENS:токен, ANTHROPIC_API_KEY:"mock"};
  поле("адреса").value = адреса;
  поле("токен").value = токен;
  поле("модель").value = "claude-sonnet-5-6";

  /** Передає запит із проби у Worker і відтворює заголовки Cloudflare. */
  window.fetch = async (url, дані) => {
    const запит = new Request(url, дані);
    запит.headers.set("Origin", сторінка);
    запит.cf = {colo:"VIE"};
    const відп = await міст.fetch(запит, env);
    відп.headers.set("cf-ray", "abcd-VIE");
    return відп;
  };
  let викликів = 0;
  globalThis.fetch = async () => {
    викликів++;
    return Response.json({error:{type:"forbidden",message:"Request not allowed"}}, {status:403});
  };
  /** Читає висновок, який справді побачить людина. */
  async function висновок() {
    await поле("пуск").onclick();
    const текст = поле("вивід").textContent;
    assert.ok(!текст.includes(токен));
    assert.equal(поле("пуск").disabled, false);
    return текст;
  }

  const запис = await висновок();
  assert.match(запис, /Anthropic/);
  assert.match(запис, /Відень.*VIE/);
  assert.doesNotMatch(запис, /впиши|походження|ALLOWED_ORIGINS/i);
  assert.equal(викликів, 1);

  env.ALLOWED_ORIGINS = "";
  assert.match(await висновок(), /ALLOWED_ORIGINS/);
  assert.equal(викликів, 1);

  window.fetch = async () => { throw new TypeError("Failed to fetch"); };
  assert.doesNotMatch(await висновок(), /впиши|ALLOWED_ORIGINS/i);
  window.fetch = async () => new Response("Forbidden", {status:403});
  assert.doesNotMatch(await висновок(), /впиши|ALLOWED_ORIGINS/i);
  window.fetch = async () => Response.json({error:{type:"permission_error"}},
    {status:403, headers:{"x-provider":"gemini"}});
  assert.match(await висновок(), /Gemini/);
  window.fetch = async () => Response.json({content:[{text:"Осінь"}]},
    {headers:{"cf-placement":"remote-CMH", "x-bridge-colo":"VIE"}});
  assert.match(await висновок(), /Колумбус.*CMH/);
  window.close();
  console.log("ПРОБА відрізняє 403 моста від відмови провайдера та показує місце.");
})().catch(e => {console.error(e); process.exitCode = 1;});
