# Exercise photos — design and plan

**Date:** 2026-12-07 · **Size:** small change (design and plan in one file)

## Intent

Omer asked for sourced illustrations for all of the exercises, so he can
recognise and check a movement without reading.

## Source

**Free Exercise DB**, https://github.com/yuhonas/free-exercise-db — 880
exercises, two photos each (start and finish position), released into the
public domain under the Unlicense. It restructures
https://github.com/wrkout/exercises.json. Neither repository documents who
took the photos, so "public domain" is the dataset's claim; `img/CREDITS.md`
says so and lists every file with its source folder and the commit used.

Chosen because it is the only openly licensed set reachable from the build
environment that covers gym, bodyweight and kettlebell movements, and because
its two-frame format shows a movement better than a single drawing.

## Decisions

- 65 of the app's 67 exercise texts have a photo, using 44 image files.
  25 are the same movement with the same equipment; the rest show the same
  movement with different equipment and say so ("Shown with dumbbells").
- **No photo** for "Pike push-ups" and "Kettlebell halo": the dataset has
  nothing close, and a misleading picture is worse than none.
- Each file joins the two frames side by side at 720×240, JPEG quality 70:
  about 1 MB in total.
- All files are precached by the service worker, so photos work offline.
- **UI:** a 76 px thumbnail (the start position) to the left of each exercise
  name. Tapping it opens the full start/finish photo under the name with a
  caption: what is shown, any equipment difference, and the credit. Tapping
  again closes it. One photo is open at a time; it closes when you change
  screen or equipment.
- Credit line with a link on the Progress tab; full table in
  `img/CREDITS.md`.

## Approaches considered

1. **Thumbnail plus tap to enlarge (chosen).** Recognition at a glance, detail
   on demand, list stays short.
2. **Large photo always shown for every exercise.** Doubles the scroll length
   and pushes set buttons apart.
3. **Link out to the dataset's site.** No bundle size, but needs a
   connection in the gym.

## Plan

- [ ] `scripts`-side build (not in the repo): map each exercise text to a
      dataset folder, check every match on a contact sheet, generate
      `img/*.jpg` and `img/CREDITS.md`.
- [ ] Tests: every exercise in every workout and mode has a loading photo
      except the two known gaps; open/close; captions; credit link; the
      precache list equals the files used and all are served. Run: FAIL.
- [ ] `app.js`: `pics` map, thumbnail, figure, handlers. `style.css`.
      `sw.js`: precache list, cache `nomad-fit-v8`. Run: PASS.
- [ ] Screenshot, commit, push.
