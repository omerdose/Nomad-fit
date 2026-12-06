# Run queue, 3 km → 10 km — design and plan

**Date:** 2026-12-07 · **Size:** small change (design and plan in one file)

## Intent

Omer can run 3 km comfortably and wants a researched running progression in
the app, going past 5 km. He chose 10 km as the ceiling (15 km and a half
marathon were offered). He lifts three or four times a week alongside it and
travels, so runs must work on any day like the strength sessions do.

## What the research said

- A 2025 cohort study of about 5,200 runners (Br J Sports Med 59(17)) found
  overuse-injury rates rose when a single run was more than 10% longer than
  the longest run of the previous 30 days. Week-to-week totals mattered less.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC12421110
- Hal Higdon's novice 10K plan takes 8 weeks from a similar base, with a
  5.5-mile longest run, so a 15-week build is on the cautious side.
  https://trainingpeaks.com/training-plans/running/10km/tp-139211/hal-higdon-10k-novice
- Strength and endurance work interfere mainly inside the same session;
  sessions more than two hours apart did not show it, and lifting first
  protects lower-body strength. https://pmc.ncbi.nlm.nih.gov/articles/PMC8053170 ·
  https://pubmed.ncbi.nlm.nih.gov/28917030/

## Goals

- A 45-run plan: three runs a "week" for 15 weeks — two shorter easy runs,
  then a long run. Long runs: 3, 3.3, 3.6, 3.9, 4.2, 4.6, 5, 5.5, 6, 6.6,
  7.2, 7.9, 8.6, 9.4, 10 km. No long run is more than 10% above the previous
  one; no shorter run exceeds that week's long run.
- After run 45 the plan holds at the last week (5, 6, 10 km) on repeat.
- Runs are their **own next-in-line queue**, independent of strength: shown
  on any day, advanced only by "Mark run complete", undo the same day.
- Today tab shows the next run under the strength card. Train tab gets a
  Strength / Run switch.

## Non-goals

- Pace, time or GPS tracking; intervals or tempo runs.
- Going beyond 10 km (can be added later by extending the table).
- Stepping the plan backwards after a long break (the note tells the user to
  run shorter and leave the run unticked).

## Anti-goals

- A plan step that breaks the 10% rule.
- A run tick changing the strength queue, or the reverse.
- Old saved data or backups (no `runs` field) breaking.

## Approaches

1. **Second queue with its own log (chosen).** `state.runs = [{date, km}]`,
   position derived from its length, plan in one `runPlan` table of
   `[short, medium, long]` per week. Mirrors the strength queue.
2. **Interleave runs into the strength queue** (Full body, Run, Full body…).
   Forces an order between lifting and running that travel will break.
3. **Weekly calendar for runs.** Reintroduces the weekday problem.

## Builder's calls (not Omer's decisions)

- The shorter runs each week (the table's first two columns).
- Week 1 starts at 2.5 / 3 / 3 km so the first long run equals what he can
  already do.
- One run per day at most; the logged entry stores the distance.
- Today's run card is compact, not a second large card.
- Equipment switch gets class `modes`, view switch class `view`.
- Service-worker cache name goes to `nomad-fit-v6`.

## Plan

- [ ] Add run cases to `tests/check_sessions.py`, including a check that
      parses `runPlan` from `app.js` and asserts the 10% rule. Run: FAIL.
- [ ] `app.js`: `runPlan`, helpers (`runLog`, `runAt`, `runName`, `runDone`,
      `runCur`, `runLabel`), `trainHead`, `runPage`, Today card, handlers,
      `tview` view state. `style.css`: spacing for the view switch.
      `sw.js`: cache name. Run: PASS.
- [ ] Screenshot Today and the Run view. Commit, push, open pull request.
