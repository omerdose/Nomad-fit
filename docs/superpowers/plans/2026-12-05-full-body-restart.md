# Full-body restart phase Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Weeks 1–2 show a Mon/Wed/Fri full-body routine, then the app switches to the existing upper/lower split by itself.

**Architecture:** `app.js` gets a second weekday table (`restartPlan`) and one lookup, `plan(date)`, that returns the restart table or the existing `schedule` table depending on the program week of that calendar week's Monday. Every place that read `schedule[day]` reads `plan(date)` instead.

**Tech Stack:** Plain HTML/CSS/JS, no build. Test: Python Playwright driving Chrome against a local static server.

**Spec:** `docs/superpowers/specs/2026-12-05-full-body-restart-design.md`

## Global Constraints

- No dependencies, no build step, files stay minified one-liners in the existing style.
- Default restart length: 2 weeks. Setting values: 0 (off), 2, 3, 4.
- localStorage key stays `nomadfit-v1`; new field `restart`.
- Service-worker cache name becomes `nomad-fit-v2`.

## Review Focus

1. Start date that is not a Monday: the routine must not change mid-week.
2. Saved state or imported backup with no `restart` field: behaves as 2 weeks.
3. Dates before the start date: treated as week 1 (restart phase).
4. Restart set to Off: Monday shows Upper A exactly as before.
5. Longer phase (4 weeks): week 3+ full-body days show the full listed sets.

All five are pinned by cases in `tests/check_restart.py`.

---

### Task 1: Restart phase

**Files:**
- Create: `tests/check_restart.py`, `.vercelignore`
- Modify: `app.js`, `sw.js`, `README.md`

**Interfaces (all inside the `app.js` closure):**
- `restartPlan: {0..6: {name, short, type}}` — type `'fullBody'` on 1, 3, 5.
- `workouts.fullBody` — seven exercises from the spec table.
- `monday(d: Date): Date`, `restartWeeks(): number`, `inRestart(d: Date): boolean`, `plan(d: Date): {name, short, type}`.
- Settings control: `<select id="restart">` with option values `0, 2, 3, 4`.

- [ ] **Step 1:** Write `tests/check_restart.py` (cases below). Each case fixes the clock, optionally presets localStorage, and asserts on the Today card title, the Train tab, or the setting.
- [ ] **Step 2:** Run it against the unchanged app. Expected: FAIL (Monday shows "Upper A").
- [ ] **Step 3:** Implement in `app.js`; bump cache name in `sw.js`; add `.vercelignore` (`docs`, `tests`); update README.
- [ ] **Step 4:** Run the test. Expected: every case PASS, no console errors.
- [ ] **Step 5:** Look at a phone-sized screenshot of the Train tab and the setting.
- [ ] **Step 6:** Commit, push branch, open pull request.

**Test cases** (start `2026-12-07`, a Monday, unless stated):

| Case | Clock | State | Expect |
|------|-------|-------|--------|
| monday-full-body | Mon 2026-12-07 | start | Today "Full body"; Train: 7 exercises, 14 set buttons, first "Goblet squat"; chips Full body/Walk/Full body/Walk/Full body/Walk/Rest |
| no-gym | Mon 2026-12-07 | start, mode home | first exercise "Backpack squat" |
| tuesday-walk | Tue 2026-12-08 | start | "Cardio + mobility" |
| last-restart-day | Fri 2026-12-18 | start | "Full body" |
| switch-to-split | Mon 2026-12-21 | start | "Upper A"; Tue chip "Lower A" |
| off | Mon 2026-12-07 | start; pick Off in setting | "Upper A"; still after reload |
| four-weeks | Mon 2026-12-21 | start, restart 4 | "Full body", 20 set buttons |
| tuesday-start | Mon 12-14, Tue 12-15, Mon 12-21 | start 2026-12-01 | "Full body", "Cardio + mobility", "Upper A" |
| before-start | Sat 2026-12-05 | start | "Cardio + mobility" |
| default-state | Mon 2026-12-07 | none | "Full body"; setting shows 2 |
| cache-name | — | — | `sw.js` contains `nomad-fit-v2` |
