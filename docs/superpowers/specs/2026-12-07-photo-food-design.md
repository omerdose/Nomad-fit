# Photo food recognition — design and plan

**Date:** 2026-12-07 · **Size:** medium (first server-side piece; design and plan in one file)

## Intent

Omer wants to take a picture of food and have the app recognise it, keeping
only the result and not the image. He chose a cloud vision model over an
on-device one, and asked for the free option: Google's Gemini API free tier.

## Goals

- A "Recognise from a photo" button on the Food tab. The photo is shrunk on
  the phone, sent for analysis, and the answer comes back as tappable rows
  (name, serving, estimated calories and protein) that add to the food log.
- The image is never stored: not in the app's saved data, not by the server
  piece, not in logs.
- Free to run: Vercel Hobby function plus Gemini free tier.
- Strangers cannot use Omer's key: the function requires a passcode.
- Everything else keeps working offline and without this set up.

## Non-goals

- Offline recognition. Barcode scanning. Editing an estimate before adding.
- Guaranteeing what Google does with the photo: on the free tier Google's
  own terms apply, and the app says the photo is sent for analysis.

## Anti-goals

- The API key reaching the browser or a response.
- An open endpoint.
- Model output being inserted into the page as markup.

## Design

**Server:** `api/recognize.js`, a Vercel Node.js function (zero config for a
project without a framework).

- `GET` returns `{ok, configured}` so setup can be checked without secrets.
- `POST {image, passcode}`: checks setup (503), a soft per-address rate limit
  (429), the passcode in constant time (401), and the image (400/413), then
  calls `POST https://generativelanguage.googleapis.com/v1beta/models/<model>:generateContent`
  with the image as `inline_data` and a prompt asking for JSON.
- Models: `GEMINI_MODEL` if set, otherwise `gemini-3.6-flash` then
  `gemini-3.8-flash`. A 404 (model gone) or 429 (quota) moves to the next.
  A 400 is retried once without the output settings.
- The answer is parsed leniently and cleaned: at most 6 items, names and
  servings trimmed, calories 0–3000, protein 0–200.
- Environment variables: `GEMINI_API_KEY`, `FOOD_PASSCODE`, optional
  `GEMINI_MODEL`.

**App:** the file input opens the camera or photo library. The image is drawn
to a canvas at up to 1024 px and sent as JPEG. States: looking, results,
passcode needed, error (limit reached, not set up, no connection, nothing
found). The passcode is kept in its own localStorage key so it stays out of
exported backups. The image lives in a variable only until the answer
arrives.

## Approaches considered

1. **Vercel function + Gemini free tier (chosen).**
2. **On-device model.** Free and private, but knows about a hundred dishes
   and cannot judge portions. Rejected by Omer.
3. **Calling Gemini straight from the browser.** No server, but the key
   would be readable by anyone who opens the app.

## What could not be tested here

The real call to Gemini. There is no key in the build environment and it
cannot reach Google. The request shape follows Google's current image
understanding documentation; the function is unit-tested against a mocked
Gemini and the app against a mocked function. The first real photo after
setup is the live test.

## Plan

- [ ] `tests/check_recognize.js`: status check, setup refusal, passcode,
      image validation, happy path (URL, key header, body, cleaned output),
      caps, quota, model fallback, override, 400 retry, bad answer, network
      failure, rate limit, nothing logged. Run: FAIL (no module).
- [ ] Browser cases with the function mocked: request contents, results,
      markup not injected, add to log, image and passcode not in saved data,
      passcode flow, each error message. Run: FAIL.
- [ ] `api/recognize.js`; app button, states and handlers; cache
      `nomad-fit-v10`; README setup section. Run: PASS.
- [ ] Commit, push, open pull request. After merge: check `GET /api/recognize`
      on the live site.
