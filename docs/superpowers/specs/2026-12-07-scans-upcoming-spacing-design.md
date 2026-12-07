# Scan count, remove button, coming up, icons, spacing — design and plan

**Date:** 2026-12-07 · **Size:** small changes, five of them (design and plan in one file)

## Intent

After the first day with the food log and photo scan, Omer asked for:
how many scans are left and when they reset; a way to remove a food once
added; a way to see the next workouts and when they will be; more icons on
the scan controls; and more white space throughout.

## Decisions

**Scans left.** Google does not report remaining quota on a successful call,
and the function keeps no state, so the count lives on the device
(`localStorage` key `nomadfit-scans`: day, used, limit). The Food tab shows
"17 of 20 scans left · resets in 5 h 12 min".

- The day is the Pacific-time date, because Google resets requests-per-day
  quotas at midnight Pacific time.
- A scan counts when the request reached Gemini (success, or a failure after
  the passcode was accepted). A refused passcode does not count.
- The daily limit starts at 20 (builder's assumption; Google's free limits
  vary by model and change). It can be set under Progress → Settings, and it
  is learned automatically: when Gemini answers 429, the function now passes
  on the daily limit and wait time from Google's error, and the app sets the
  count to zero left.
- A per-minute 429 shows "wait N seconds" and does not zero the day.
- Scans made from another device with the same key are not counted.

**Remove.** The minus button becomes a bin icon labelled "Remove" when the
count is 1. Above 1 it stays a minus. No extra button, so names keep their
width.

**Coming up.** A list on the Today tab of the next six days: day, Lift / Run
/ Rest, and which session or run. It is a projection, produced by running
the same rules that pick today's advice forward day by day, assuming today's
suggestion is followed. New rule shared by both: after six active days in a
row the next day is a rest day. A note says it shifts when he trains on a
different day.

**Icons.** Inline SVG, stroke style, in the text colour: camera on the scan
button (now "Scan food from a photo"), magnifier in the search field, clock
on the scans-left line, plus on "add as my own food", bin on remove.

**White space.** Page side padding 17 → 22 px, section gaps 24 → 40 px, card
padding 18 → 22 px, plan rows 10 → 14 px apart, taller rows in lists and
exercises, more room above full-width buttons and around notes.

## Approaches considered (scan count)

1. **Device count + limit learned from Google's 429 (chosen).** No storage
   to run, honest about being an estimate.
2. **Server-side count in a database.** Exact across devices, but adds a
   paid-tier-style dependency to a free, static app.
3. **Ask Google for remaining quota.** The Gemini API has no call for it.

## Plan

- [ ] Tests: scan line at start, after a scan, after reload, refused request,
      daily and per-minute limits, new day, setting; bin vs minus; icons;
      projected week in four situations; six-day rest rule; spacing
      minimums and no sideways scroll. Unit: quota details passed on. FAIL.
- [ ] `app.js`, `style.css`, `api/recognize.js`, cache `nomad-fit-v11`. PASS.
- [ ] Screenshots, commit, push, open pull request.
