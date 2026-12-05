# Full-body restart phase — design

**Date:** 2026-12-05 · **Size:** small change

## Intent

Omer is returning to the gym after 4–5 months off. The app's four-day
upper/lower split is too much to restart on, so the first weeks should be a
gentler full-body routine that hands over to the split on its own.

## Goals

- Weeks 1–2 (default): one full-body session on Monday, Wednesday and Friday;
  walk + mobility on Tuesday, Thursday and Saturday; rest on Sunday.
- From the week after the restart phase: the existing Upper A / Lower A /
  Upper B / Lower B split, unchanged.
- A "Full-body restart phase" setting on the Progress tab: Off, 2, 3 or 4
  weeks. Default 2 (Omer's choice; 4 was proposed and rejected as too long).
- Gym and no-gym variants for every full-body exercise, like the other
  workouts.
- Today tab, Train tab and day chips all follow the same schedule.

## Non-goals

- No change to yoga, food, check-ins, backups or the 12-week start date.
- No new exercises beyond ones the app already uses.
- No weight/reps logging.

## Anti-goals

- The routine must never switch in the middle of a calendar week (that would
  put a full-body day right before a lower-body day).
- Existing saved data and old backups must keep working.

## The full-body session

| # | Slot | Gym | No gym | Sets × reps |
|---|------|-----|--------|-------------|
| 1 | Squat | Goblet squat | Backpack squat | 3 × 8–12 |
| 2 | Horizontal press | Dumbbell bench press | Push-ups (weighted or feet-elevated if easy) | 3 × 8–12 |
| 3 | Horizontal pull | Seated cable row | Loaded backpack row | 3 × 8–12 |
| 4 | Hip hinge | Romanian deadlift | Backpack Romanian deadlift | 3 × 8–12 |
| 5 | Vertical pull | Lat pulldown | Pull-ups at safe bar; otherwise extra backpack row | 3 × 8–12 |
| 6 | Shoulder press | Dumbbell shoulder press | Pike push-ups | 3 × 8–12 |
| 7 | Core | Plank | Plank | 2 × 30–45 sec |

The app's existing rule already caps every exercise at 2 sets in program
weeks 1–2, so the default two-week phase runs at 2 sets throughout. A longer
phase reaches the listed sets from week 3.

## Approaches

1. **Switch by program week, per calendar week (chosen).** A second weekday
   table for the restart phase; the app picks the table from the program week
   of that calendar week's Monday. Automatic, one setting, never switches
   mid-week. Smallest change that fits how the app already works.
2. **Manual toggle only** ("Full body" / "Split" button on Train). Simpler
   still, but Omer asked for the routine to transition by itself.
3. **Separate "program" picker with several named programs.** More than this
   needs; nothing else would use it.

## Builder's calls (not Omer's decisions)

- Phase is decided per calendar week (Monday-based), not per day.
- The setting is stored as `state.restart` (number of weeks); missing means 2.
- Service-worker cache name goes from `nomad-fit-v1` to `nomad-fit-v2` so
  installed phones pick up the new files.
- `docs/` and `tests/` are kept out of the deployed site with `.vercelignore`.
- The default 12-week start date is left alone.
