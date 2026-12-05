# Nomad Fit — offline-first 12-week travel fitness MVP

## What's included
- Mobile-first daily dashboard and daily task checkmarks
- Full-body restart phase (Mon/Wed/Fri, 2 weeks by default) that hands over automatically to the four-day upper/lower program; change its length or turn it off under Progress → Settings
- Gym and **no-gym/no-band** substitutions for every exercise
- Set completion tracking and adjustable 12-week start date
- Yoga With Adriene links (Monday/Wednesday/Friday hips; Tuesday/Thursday/Saturday morning; Sunday rest)
- Seven-day Chiang Mai vegan meal rotation, macro estimates and weekly grocery checklist
- Progress check-ins (weight, waist, pull-ups), trend chart, JSON backup/restore
- Local-first persistence and service-worker caching for offline use

## Run locally
From this folder, run `python3 -m http.server 8080`, then open `http://localhost:8080`.

## Install on iPhone
Deploy the folder to an **HTTPS static host** (e.g. GitHub Pages, Netlify or Vercel), visit the HTTPS URL in Safari, then use **Share → Add to Home Screen**. Open once online so assets can cache. The Yoga videos require internet.

## Data and privacy
No account, backend, analytics, or external data collection. All check-ins, set completion, meal checkboxes, and settings are stored in browser localStorage. Clearing browser data or switching devices can lose data; export a JSON backup regularly. Importing replaces current local data.

## Nutrition caveat
Calories, macros and prices are estimates, not live store listings or verified restaurant nutrition. Check tofu and soy milk labels; consult a qualified clinician for medical restrictions.

## Limitations of MVP
No cross-device sync, push notifications, meal ingredient calculator, workout weight/reps logging, or automatic location-based food prices. The weekly plan is anchored to weekdays; changing start date changes displayed program week, not the weekday split. The restart phase is decided per calendar week (by the program week of its Monday), so the routine never changes mid-week.

## Tests
Serve the folder (`python3 -m http.server 8080`), then run `python3 tests/check_restart.py http://localhost:8080/` (needs Python Playwright and Chrome).
