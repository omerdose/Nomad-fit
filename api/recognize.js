// Vercel Function: POST a food photo, get back estimated foods.
//
// The photo is passed to Google's Gemini API for analysis and is not written
// anywhere by this function: no storage, no logging of the request.
//
// Environment variables (set in the Vercel project):
//   GEMINI_API_KEY  key from Google AI Studio
//   FOOD_PASSCODE   any phrase; the app must send the same one
//   GEMINI_MODEL    optional; overrides the model list below
const crypto = require('crypto');

const DEFAULT_MODELS = ['gemini-3.6-flash', 'gemini-3.8-flash'];
const MAX_BASE64 = 2800000; // about 2 MB of image
const WINDOW_MS = 60000;
const MAX_PER_WINDOW = 20;

const PROMPT = [
  'Look at this photo and list each distinct food or drink you can see, at most 6.',
  'For each one give: "name" (short, plain English; include a brand or filling only if it is clearly visible),',
  '"serving" (the portion visible, for example "1 piece" or "1 bowl, about 300 g"),',
  '"kcal" (a number: your best estimate of the calories in that portion) and',
  '"protein" (a number: grams of protein in that portion).',
  'If packaging in the photo shows nutrition values, use those.',
  'If there is no food or drink, return an empty list.',
  'Reply with JSON only, in this shape:',
  '{"items":[{"name":"","serving":"","kcal":0,"protein":0}],"note":"one short sentence on what you were unsure about, or an empty string"}',
].join(' ');

// Soft limit per address. It lives in memory, so it only holds within one warm instance.
const hits = new Map();
function limited(ip) {
  const now = Date.now();
  const recent = (hits.get(ip) || []).filter((t) => now - t < WINDOW_MS);
  recent.push(now);
  if (hits.size > 500) hits.clear();
  hits.set(ip, recent);
  return recent.length > MAX_PER_WINDOW;
}

function samePasscode(given, expected) {
  const digest = (s) => crypto.createHash('sha256').update(String(s)).digest();
  return crypto.timingSafeEqual(digest(given), digest(expected));
}

function parseItems(text) {
  const raw = String(text || '');
  const start = raw.indexOf('{');
  const end = raw.lastIndexOf('}');
  if (start < 0 || end <= start) return null;
  let data;
  try {
    data = JSON.parse(raw.slice(start, end + 1));
  } catch {
    return null;
  }
  const items = (Array.isArray(data.items) ? data.items : [])
    .map((x) => ({
      name: String((x && x.name) || '').trim().slice(0, 60),
      serving: String((x && x.serving) || '').trim().slice(0, 40) || '1 serving',
      kcal: Math.round(Number(x && x.kcal)),
      protein: Math.round(Number(x && x.protein) * 10) / 10,
    }))
    .filter((x) => x.name && x.kcal >= 0 && x.kcal <= 3000 && x.protein >= 0 && x.protein <= 200)
    .slice(0, 6);
  return { items, note: String(data.note || '').trim().slice(0, 160) };
}

// What a 429 from Gemini says about the quota: is it the daily one, how large is it, how long to wait.
function quotaInfo(data) {
  const details = (data && data.error && Array.isArray(data.error.details)) ? data.error.details : [];
  const violations = details.flatMap((d) => (d && Array.isArray(d.violations) ? d.violations : []));
  const perDay = violations.find((v) => /PerDay/i.test(String((v && v.quotaId) || '')));
  const retryText = (details.find((d) => d && typeof d.retryDelay === 'string') || {}).retryDelay;
  const seconds = Math.ceil(parseFloat(retryText));
  const limit = perDay ? Math.round(Number(perDay.quotaValue)) : NaN;
  return {
    daily: violations.length ? Boolean(perDay) : true, // no detail given: assume the daily quota
    limit: limit > 0 ? limit : null,
    retry: seconds > 0 ? seconds : null,
  };
}

function askGemini(model, key, image, withOutputSettings) {
  const body = { contents: [{ parts: [{ inline_data: { mime_type: 'image/jpeg', data: image } }, { text: PROMPT }] }] };
  if (withOutputSettings) body.generationConfig = { responseMimeType: 'application/json', temperature: 0.2 };
  return fetch(`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
    body: JSON.stringify(body),
  });
}

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  const key = process.env.GEMINI_API_KEY;
  const passcode = process.env.FOOD_PASSCODE;
  const configured = Boolean(key && passcode);

  if (req.method === 'GET') return res.status(200).json({ ok: true, configured });
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'GET, POST');
    return res.status(405).json({ error: 'method' });
  }
  if (!configured) return res.status(503).json({ error: 'not_configured' });

  const ip = String((req.headers && req.headers['x-forwarded-for']) || '').split(',')[0].trim() || 'unknown';
  if (limited(ip)) return res.status(429).json({ error: 'slow_down' });

  const body = req.body && typeof req.body === 'object' ? req.body : {};
  if (typeof body.passcode !== 'string' || !samePasscode(body.passcode, passcode)) {
    return res.status(401).json({ error: 'passcode' });
  }
  const image = body.image;
  if (typeof image !== 'string' || !image) return res.status(400).json({ error: 'image' });
  if (image.length > MAX_BASE64) return res.status(413).json({ error: 'too_large' });
  if (!/^[A-Za-z0-9+/]+={0,2}$/.test(image)) return res.status(400).json({ error: 'image' });

  const models = process.env.GEMINI_MODEL ? [process.env.GEMINI_MODEL] : DEFAULT_MODELS;
  let failure = 502;
  const quotas = [];
  for (const model of models) {
    let reply;
    try {
      reply = await askGemini(model, key, image, true);
      // Some model versions reject the output settings; the prompt alone still asks for JSON.
      if (reply.status === 400) reply = await askGemini(model, key, image, false);
    } catch {
      failure = 502;
      continue;
    }
    if (reply.status === 429) { // out of free quota on this model
      failure = 429;
      let info;
      try {
        info = quotaInfo(await reply.json());
      } catch {
        info = quotaInfo(null);
      }
      quotas.push(info);
      continue;
    }
    if (reply.status === 404) { failure = 502; continue; } // model name no longer exists
    if (!reply.ok) { failure = 502; break; }
    let data;
    try {
      data = await reply.json();
    } catch {
      failure = 502;
      break;
    }
    const parts = ((((data.candidates || [])[0] || {}).content || {}).parts) || [];
    const result = parseItems(parts.map((p) => (p && p.text) || '').join(''));
    if (!result) { failure = 502; break; }
    return res.status(200).json(result);
  }
  if (failure !== 429) return res.status(failure).json({ error: 'upstream' });
  const daily = quotas.some((q) => q.daily);
  const limits = quotas.filter((q) => q.daily && q.limit).map((q) => q.limit);
  const waits = quotas.map((q) => q.retry).filter(Boolean);
  return res.status(429).json({
    error: 'quota',
    daily,
    limit: daily && limits.length ? limits.reduce((a, b) => a + b, 0) : null,
    retry: waits.length ? Math.min(...waits) : null,
  });
};
