# Food log — design and plan

**Date:** 2026-12-07 · **Size:** medium (Food tab; design and plan in one file)

## Intent

Omer travels and cannot always get the planned meals, or good food at all.
He wants to pick what he actually ate from a search bar with suggestions
(his examples: a vegan protein smoothie, an onigiri, a small bag of edamame
from 7-Eleven, a small bag of peanuts), without losing the existing meal
plan. He chose a built-in list plus his own foods over an online lookup.

## Goals

- **Totals for the day:** protein and calories so far against the existing
  targets (150 g, about 2,200 kcal), as the first thing on the Food tab.
- **Search with instant suggestions** from a built-in list of about 100
  vegan-friendly travel foods, working offline. Each has a typical serving
  with rough calories and protein. Tap to add; +/− changes the amount.
- **Own foods:** anything not listed can be added once with its numbers and
  is suggested from then on. Removable.
- **Recent foods** are offered when the search box is empty.
- **The plan stays:** the four planned meals keep their "Eaten" ticks and now
  count toward the same totals. The grocery list, location and food-safety
  notes stay.
- The Today tab shows protein so far and opens the Food tab.

## Non-goals

- Carbs, fat, fibre or micronutrients.
- Brand-exact values, barcode scanning, photo recognition.
- Online product lookup (option B; can be added later behind a button, since
  Open Food Facts forbids using its search for search-as-you-type).
- Editing targets.

## Anti-goals

- Typing in the search box losing focus or the typed text.
- A food logged on one day changing when the built-in list is edited later
  (entries store their own numbers).
- Old saved data or backups breaking.

## Approaches

1. **Built-in list + own foods + recents (chosen).** Instant, offline, small
   (about 6 KB of data).
2. **Same, plus an online lookup button.** Deferred.
3. **Free-text entry only** (name, calories, protein each time). No list to
   maintain, but slow to use and nothing to suggest.

## Builder's calls (not Omer's decisions)

- The food list and its values are typical figures from general nutrition
  knowledge, spot-checked for onigiri (about 180 kcal, 3–4 g protein) and
  convenience-store edamame (about 94 kcal a pack). They are not taken from
  a cited database, and the page says so.
- Search matches every typed word against the name, serving and hidden
  keywords ("7eleven" matches "7-Eleven"); names starting with the first
  word rank first; own foods rank above built-in ones.
- Adding the same food again raises its count instead of adding a row;
  "−" at 1 removes it.
- The restaurant dinner on Saturdays keeps its tick but adds nothing to the
  totals, since its values are unknown; the text says to log it by search.
- Today's "Protein overnight oats" tick and the plan's breakfast tick are now
  the same tick.
- The static "modeled day" numbers and the daily budget moved into the note
  under the plan.
- Opening the Food tab always starts on today.
- State: `food: {date: [{n, s, k, p, q}]}`, `myFoods: [{n, s, k, p}]`.
- Service-worker cache name `nomad-fit-v9`.

## Plan

- [ ] Tests: totals, the four example searches, focus kept while typing,
      add / plus / minus / remove, recents, plan meal counting, per-day logs,
      own food add / persist / remove, sizes and no sideways scroll, and a
      sanity check on the built-in list (unique names, no row with more
      protein calories than total calories). Run: FAIL.
- [ ] `app.js`: `foods`, search and totals helpers, `foodTop`, handlers,
      Today row. `style.css`. `sw.js`. Run: PASS.
- [ ] Screenshots, commit, push, open pull request.
