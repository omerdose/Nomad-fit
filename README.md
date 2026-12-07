# Nomad Fit — offline-first 12-week travel fitness MVP

## What's included
- Mobile-first daily dashboard and daily task checkmarks
- Flexible training: the app shows the next session in line on any day and moves on only when you mark it complete, so travel days never skip a workout
- Full-body restart phase (6 sessions by default) that hands over automatically to the Upper A → Lower A → Upper B → Lower B rotation; change its length or turn it off under Progress → Settings
- Today screen that says what to do (lift, run, both or rest) from what you ticked today and yesterday; large type and tap targets on the workout and run screens for reading mid-session
- Run plan from 3 km to 10 km (45 runs, three a week over 15 weeks) as its own next-in-line queue beside the strength sessions; each long run is at most 10% longer than the last, then the plan holds at 10 km
- Start and finish photos for the exercises (tap the thumbnail), bundled for offline use; sources and licence in `img/CREDITS.md`
- Food log: search a built-in list of about 100 vegan-friendly travel foods (typical values), add your own, and see protein and calories for the day against the targets; ticked plan meals count too
- Optional photo recognition on the Food tab: a photo is analysed by Google's Gemini API through a small Vercel Function and the estimated foods can be added to the log; the photo itself is not saved (see "Photo recognition setup")
- Three equipment choices for every exercise: gym, **no-gym/no-band**, and a single kettlebell
- Set completion tracking, same-day undo, and adjustable 12-week start date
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
No cross-device sync, push notifications, meal ingredient calculator, workout weight/reps logging, or automatic location-based food prices. Workouts follow a fixed sequence, one session per day at most, and cannot be done out of order or back-dated. Yoga is still anchored to weekdays. Changing the start date only changes the displayed program week.

## Tests
Serve the folder (`python3 -m http.server 8080`), then run `python3 tests/check_sessions.py http://localhost:8080/` (needs Python Playwright and Chrome).

## Photo recognition setup
The rest of the app is static and works without this. To turn the photo button on:

1. Create a Gemini API key in Google AI Studio (https://aistudio.google.com). The free tier is enough for a few photos a day; its limits are shown there.
2. In the Vercel project's settings, add two environment variables for Production: `GEMINI_API_KEY` (the key) and `FOOD_PASSCODE` (any phrase you choose). Optionally `GEMINI_MODEL` to pick a specific model.
3. Redeploy, then open `/api/recognize` in a browser: it should show `"configured": true`.
4. In the app, take a photo on the Food tab and enter the passcode once when asked. It is kept on the device, outside backups.

The Food tab shows how many scans are left today and when the count resets (midnight Pacific time, when Google resets daily quotas). The count is kept on the device; set your real limit under Progress → Settings.

`api/recognize.js` passes the photo to Gemini and returns the answer. It stores and logs nothing. Google handles the photo under the Gemini API terms for your tier. Results are estimates.

Unit check for the function: `node tests/check_recognize.js`.
