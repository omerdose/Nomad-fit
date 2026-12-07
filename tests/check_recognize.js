// Unit check for api/recognize.js with Gemini mocked. Run: node tests/check_recognize.js
const assert = require('node:assert/strict');
const path = require('node:path');

const KEY = 'test-key-123';
const PASS = 'open-sesame';
const IMG = Buffer.from([0xff, 0xd8, 0xff, 0xe0, 1, 2, 3, 4]).toString('base64');
let handler;
let failures = 0;
let ipCounter = 0;

function load() {
  const file = path.join(__dirname, '..', 'api', 'recognize.js');
  delete require.cache[require.resolve(file)];
  handler = require(file);
}

function call(method, body, headers = {}) {
  return new Promise((resolve) => {
    const res = {
      code: 200, headers: {},
      setHeader(k, v) { this.headers[k.toLowerCase()] = v; },
      status(c) { this.code = c; return this; },
      json(d) { resolve({ code: this.code, body: d, headers: this.headers }); return this; },
    };
    // A fresh address per call keeps the per-address rate limit out of the way.
    handler({ method, body, headers: { 'x-forwarded-for': `10.0.0.${++ipCounter}`, ...headers } }, res);
  });
}

function gemini(payload, status = 200) {
  return { ok: status >= 200 && status < 300, status, json: async () => payload };
}
const answer = (text) => gemini({ candidates: [{ content: { parts: [{ text }] } }] });

async function check(name, fn) {
  try { await fn(); console.log('PASS ', name); } catch (e) { failures++; console.log('FAIL ', name, '\n      ', e.message.split('\n')[0]); }
}

(async () => {
  try { load(); } catch (e) { console.log('FAIL  module loads\n      ', e.message.split('\n')[0]); process.exit(1); }
  const calls = [];
  let responder = () => answer('{"items":[],"note":""}');
  global.fetch = async (url, init) => { calls.push({ url, init }); return responder(url, init, calls.length); };
  const reset = () => { calls.length = 0; };

  delete process.env.GEMINI_API_KEY; delete process.env.FOOD_PASSCODE; delete process.env.GEMINI_MODEL;

  await check('status check reports not configured, without secrets', async () => {
    const r = await call('GET');
    assert.deepEqual(r.body, { ok: true, configured: false });
    assert.equal(r.headers['cache-control'], 'no-store');
  });
  await check('POST before setup is refused', async () => {
    assert.equal((await call('POST', { image: IMG, passcode: PASS })).code, 503);
  });

  process.env.GEMINI_API_KEY = KEY; process.env.FOOD_PASSCODE = PASS;

  await check('status check reports configured', async () => {
    assert.deepEqual((await call('GET')).body, { ok: true, configured: true });
  });
  await check('other methods are refused', async () => {
    assert.equal((await call('DELETE')).code, 405);
  });
  await check('wrong or missing passcode is refused and Gemini is not called', async () => {
    reset();
    assert.equal((await call('POST', { image: IMG, passcode: 'nope' })).code, 401);
    assert.equal((await call('POST', { image: IMG })).code, 401);
    assert.equal((await call('POST', { image: IMG, passcode: '' })).code, 401);
    assert.equal(calls.length, 0);
  });
  await check('missing, malformed and oversized images are refused', async () => {
    reset();
    assert.equal((await call('POST', { passcode: PASS })).code, 400);
    assert.equal((await call('POST', { passcode: PASS, image: 'not base64 !!' })).code, 400);
    assert.equal((await call('POST', { passcode: PASS, image: 'A'.repeat(2800004) })).code, 413);
    assert.equal(calls.length, 0);
  });
  await check('happy path: sends the image and key to Gemini, returns cleaned items', async () => {
    reset();
    responder = () => answer('```json\n{"items":[{"name":"Onigiri","serving":"1 piece","kcal":181.4,"protein":3.26},{"name":"","kcal":5,"protein":1},{"name":"Bad","kcal":-4,"protein":1},{"name":"Huge","kcal":99999,"protein":1}],"note":"Filling not visible."}\n```');
    const r = await call('POST', { image: IMG, passcode: PASS });
    assert.equal(r.code, 200);
    assert.deepEqual(r.body, { items: [{ name: 'Onigiri', serving: '1 piece', kcal: 181, protein: 3.3 }], note: 'Filling not visible.' });
    assert.equal(calls.length, 1);
    assert.equal(calls[0].url, 'https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent');
    assert.equal(calls[0].init.headers['x-goog-api-key'], KEY);
    const sent = JSON.parse(calls[0].init.body);
    assert.deepEqual(sent.contents[0].parts[0], { inline_data: { mime_type: 'image/jpeg', data: IMG } });
    assert.ok(sent.contents[0].parts[1].text.length > 50);
    assert.ok(!JSON.stringify(r.body).includes(KEY) && !JSON.stringify(r.body).includes(IMG));
  });
  await check('at most six items, long text trimmed', async () => {
    responder = () => answer(JSON.stringify({ items: Array.from({ length: 9 }, (_, i) => ({ name: 'Food ' + i + ' ' + 'x'.repeat(100), serving: 's'.repeat(100), kcal: 100, protein: 5 })), note: 'n'.repeat(500) }));
    const r = await call('POST', { image: IMG, passcode: PASS });
    assert.equal(r.body.items.length, 6);
    assert.ok(r.body.items[0].name.length <= 60 && r.body.items[0].serving.length <= 40 && r.body.note.length <= 160);
  });
  await check('quota error on every model becomes 429', async () => {
    reset(); responder = () => gemini({}, 429);
    const r = await call('POST', { image: IMG, passcode: PASS });
    assert.equal(r.code, 429); assert.equal(calls.length, 2);
  });
  await check('quota error passes on the daily limit and wait time Google reports', async () => {
    const quota = (id, value, delay) => gemini({ error: { code: 429, status: 'RESOURCE_EXHAUSTED', details: [
      { '@type': 'type.googleapis.com/google.rpc.QuotaFailure', violations: [{ quotaId: id, quotaValue: String(value) }] },
      { '@type': 'type.googleapis.com/google.rpc.RetryInfo', retryDelay: delay }] } }, 429);
    responder = (url) => url.includes('3.6') ? quota('GenerateRequestsPerDayPerProjectPerModel-FreeTier', 20, '3600s') : quota('GenerateRequestsPerDayPerProjectPerModel-FreeTier', 15, '1800.5s');
    let r = await call('POST', { image: IMG, passcode: PASS });
    assert.equal(r.code, 429);
    assert.deepEqual(r.body, { error: 'quota', daily: true, limit: 35, retry: 1801 });
    responder = () => quota('GenerateRequestsPerMinutePerProjectPerModel-FreeTier', 5, '40s');
    r = await call('POST', { image: IMG, passcode: PASS });
    assert.deepEqual(r.body, { error: 'quota', daily: false, limit: null, retry: 40 });
    responder = () => gemini({}, 429);
    r = await call('POST', { image: IMG, passcode: PASS });
    assert.deepEqual(r.body, { error: 'quota', daily: true, limit: null, retry: null });
  });
  await check('unknown model falls back to the next one', async () => {
    reset(); responder = (url) => url.includes('gemini-3.6-flash') ? gemini({}, 404) : answer('{"items":[{"name":"Banana","serving":"1 medium","kcal":105,"protein":1}]}');
    const r = await call('POST', { image: IMG, passcode: PASS });
    assert.equal(r.code, 200); assert.equal(r.body.items[0].name, 'Banana');
    assert.ok(calls[1].url.includes('gemini-3.8-flash'));
  });
  await check('GEMINI_MODEL overrides the model list', async () => {
    process.env.GEMINI_MODEL = 'my-model'; reset(); responder = () => answer('{"items":[]}');
    await call('POST', { image: IMG, passcode: PASS });
    assert.equal(calls.length, 1); assert.ok(calls[0].url.includes('/models/my-model:generateContent'));
    delete process.env.GEMINI_MODEL;
  });
  await check('a rejected request shape is retried once without the output settings', async () => {
    reset(); responder = (url, init, n) => n === 1 ? gemini({}, 400) : answer('{"items":[]}');
    const r = await call('POST', { image: IMG, passcode: PASS });
    assert.equal(r.code, 200); assert.equal(calls.length, 2);
    assert.ok('generationConfig' in JSON.parse(calls[0].init.body));
    assert.ok(!('generationConfig' in JSON.parse(calls[1].init.body)));
  });
  await check('unreadable answer and network failure become 502', async () => {
    responder = () => answer('I see a nice lunch.');
    assert.equal((await call('POST', { image: IMG, passcode: PASS })).code, 502);
    responder = () => { throw new Error('offline'); };
    assert.equal((await call('POST', { image: IMG, passcode: PASS })).code, 502);
  });
  await check('more than 20 requests a minute from one address are slowed', async () => {
    responder = () => answer('{"items":[]}');
    let last;
    for (let i = 0; i < 21; i++) last = await call('POST', { image: IMG, passcode: PASS }, { 'x-forwarded-for': '9.9.9.9' });
    assert.equal(last.code, 429);
  });
  await check('nothing about the request is logged', async () => {
    const seen = []; const orig = { log: console.log, error: console.error, warn: console.warn, info: console.info };
    console.log = console.error = console.warn = console.info = (...a) => seen.push(a.join(' '));
    responder = () => answer('{"items":[]}');
    await call('POST', { image: IMG, passcode: PASS });
    responder = () => gemini({}, 500);
    await call('POST', { image: IMG, passcode: PASS });
    Object.assign(console, orig);
    assert.ok(!seen.join('\n').includes(IMG) && !seen.join('\n').includes(KEY) && !seen.join('\n').includes(PASS));
  });

  console.log(failures ? `\n${failures} failed` : '\nall passed');
  process.exit(failures ? 1 : 0);
})();
