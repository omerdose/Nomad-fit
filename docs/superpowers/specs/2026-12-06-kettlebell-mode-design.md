# Kettlebell mode — design

**Date:** 2026-12-06 · **Size:** small change

## Intent

Omer sometimes has a kettlebell and nothing else. He wants the app to give
him a kettlebell version of his workouts. He chose a third equipment choice
covering every workout over a single standalone kettlebell session.

## Goals

- The Train tab's equipment switch has three choices: Gym, No gym,
  Kettlebell.
- Every exercise in all five workouts (full body and the four split days)
  has a kettlebell version using **one** kettlebell.
- Slots, order, sets and reps stay the same; only the exercise changes.
- The choice is remembered like the existing two.

## Non-goals

- Two-kettlebell or kettlebell-sport programming (swings, cleans, snatches as
  main lifts).
- Recording which kettlebell weight was used.
- Any change to the session sequence.

## Anti-goals

- A slot showing nothing, or "undefined", in any mode.
- Old saved data or backups breaking.

## Approaches

1. **Third variant on each exercise (chosen).** `E(...)` gains a `kb` field
   beside `gym` and `home`; the existing mode switch gets a third button.
   Fits how the app already swaps exercises.
2. **Separate kettlebell workouts** (own exercise lists). Duplicates sets,
   reps and slot names for no gain.
3. **Standalone swap-in session** (option B). Rejected by Omer.

## Builder's calls (not Omer's decisions)

- The exercise picks (listed in the plan). Where one kettlebell cannot train
  a slot well, the pick is a bodyweight move or pull-ups, and says so.
- Vertical pull uses a floor pullover, with pull-ups preferred when a safe
  bar exists.
- The middle button's label is shortened from "No gym · no bands" to
  "No gym" so three fit on a phone.
- An unknown saved mode falls back to the gym version.
- Service-worker cache name goes to `nomad-fit-v4`.
