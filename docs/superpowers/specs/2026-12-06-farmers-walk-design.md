# Farmer's walk — design and plan

**Date:** 2026-12-06 · **Size:** small change (design and plan in one file)

## Intent

Omer wants farmer's walks in the program, placed where they fit and checked
against the other exercises so they don't double up. Placement is the
builder's call; he asked for it to be checked, not chosen by him.

## What a farmer's walk trains

Grip, upper back and traps, and the trunk (bracing against the load). It
taxes grip the most, so it belongs at the end of a session and away from
sessions that already hammer grip and traps.

## Overlap check

| Session | Grip / trap / carry work already there | Verdict |
|---|---|---|
| Full body (restart) | Cable row, Romanian deadlift, lat pulldown; plank for trunk; 7 exercises | No. Three grip-taxing lifts already, and the restart sessions are meant to stay short and easy. |
| Upper A | Cable row, lat pulldown; 7 exercises | No. Two pulling lifts already; would be an 8th exercise. |
| **Lower A** | Romanian deadlift only; plank for trunk; 6 exercises | **Yes.** Least grip and upper-back work of any session, has room for a 7th, and a carry complements the plank instead of repeating it. |
| Upper B | Pull-ups, one-arm row, curls; 7 exercises | No. The most grip-heavy session. |
| Lower B | Trap-bar deadlift (the same pattern as picking up a carry); kettlebell version of the core slot is already a suitcase hold | No. Direct overlap. |

## Decision

Add one slot at the end of **Lower A**:

- Slot name: `Loaded carry` · 2 sets × `30–45 sec`
- Gym: `Farmer’s walk (two heavy dumbbells or kettlebells)`
- No gym: `Farmer’s walk (two loaded bags or water jugs)`
- Kettlebell: `Kettlebell suitcase carry (one set per hand)`

It comes round once per four-session rotation. Time is used instead of
distance because hotel gyms and rooms rarely give a measured lane.

## Approaches considered

1. **End of Lower A (chosen)** — see table.
2. **Replace the plank in the full-body session.** Gets it into the first
   six sessions, but removes the only dedicated trunk exercise there and adds
   grip load to a session that already has three pulling/hinge lifts.
3. **A separate "carry" finisher on every session.** Overlaps on four of five
   sessions.

## Plan

- [ ] Add cases to `tests/check_sessions.py`: Lower A's last exercise is
      "7. Loaded carry" with the right text in each mode, 16 set buttons at
      full sets, and no carry in the other four sessions. Run: FAIL.
- [ ] Add the `E(...)` entry to `workouts.lowerA` in `app.js`; cache name to
      `nomad-fit-v5` in `sw.js`. Run: PASS.
- [ ] Screenshot Lower A. Commit, push, merge to `main`.
