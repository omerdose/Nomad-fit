# Kettlebell mode Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add "Kettlebell" as a third equipment choice with a single-kettlebell version of every exercise.

**Architecture:** Each exercise object gains a `kb` string next to `gym` and `home`. The Train tab's segment gets a third `data-mode="kb"` button; the existing mode handler and `state.mode` do the rest.

**Tech Stack:** Plain HTML/CSS/JS, no build. Test: Python Playwright.

**Spec:** `docs/superpowers/specs/2026-12-06-kettlebell-mode-design.md`

## Global Constraints

- `state.mode` values: `gym`, `home`, `kb`. Button labels: `Gym`, `No gym`, `Kettlebell`.
- One kettlebell only. Sets and reps unchanged.
- Service-worker cache name `nomad-fit-v4`.

## Review Focus

1. Any of the 33 exercises missing its `kb` text (would render "undefined").
2. Saved `mode` that is not one of the three: shows the gym version.
3. Three buttons fitting a 390 px-wide phone without wrapping.
4. Old state/backup with `mode: "home"`: still shows the no-gym version.
5. Mode surviving a reload.

1, 2, 4 and 5 are pinned in `tests/check_sessions.py`; 3 is checked on a screenshot.

---

### Task 1: Kettlebell variants

**Files:** Modify `app.js`, `sw.js`, `README.md`, `tests/check_sessions.py`

**Interfaces:** `E(name, gym, home, sets, reps, kb) → {name, gym, home, sets, reps, kb}`; exercise text shown is `e[state.mode] || e.gym`.

- [ ] **Step 1:** Add the kettlebell cases to `tests/check_sessions.py`.
- [ ] **Step 2:** Run. Expected: FAIL (two buttons, no kettlebell text).
- [ ] **Step 3:** Implement with the picks below; bump cache; update README.
- [ ] **Step 4:** Run. Expected: all PASS.
- [ ] **Step 5:** Screenshot the Train tab in kettlebell mode.
- [ ] **Step 6:** Commit, push branch, open pull request.

**Kettlebell picks** (gym exercise → kettlebell version):

| Workout | Gym | Kettlebell |
|---|---|---|
| Full body | Goblet squat | Kettlebell goblet squat |
| | Dumbbell bench press | One-arm kettlebell floor press |
| | Seated cable row | One-arm kettlebell row |
| | Romanian deadlift | Kettlebell Romanian deadlift |
| | Lat pulldown | Pull-ups at safe bar; otherwise kettlebell pullover on the floor |
| | Dumbbell shoulder press | One-arm kettlebell overhead press |
| | Plank | Plank |
| Upper A | Dumbbell bench press | One-arm kettlebell floor press |
| | Seated cable row | One-arm kettlebell row |
| | Lat pulldown | Pull-ups at safe bar; otherwise kettlebell pullover on the floor |
| | Dumbbell shoulder press | One-arm kettlebell overhead press |
| | Dumbbell lateral raise | Kettlebell halo (alternate directions) |
| | Cable face pull | Bent-over kettlebell high row (elbow out) |
| | Dead bug | Dead bug |
| Lower A | Goblet squat | Kettlebell goblet squat |
| | Romanian deadlift | Kettlebell Romanian deadlift |
| | Reverse lunge | Goblet reverse lunge |
| | Hip thrust | Glute bridge with the kettlebell on your hips |
| | Standing calf raise | Single-leg calf raise holding the kettlebell |
| | Plank | Plank |
| Upper B | Pull-ups / assisted pull-ups | Pull-ups at safe bar; otherwise kettlebell pullover on the floor |
| | Incline dumbbell press | Feet-elevated push-ups (no kettlebell needed) |
| | One-arm dumbbell row | One-arm kettlebell row |
| | Reverse pec deck | Bent-over kettlebell high row (elbow out) |
| | Dumbbell lateral raise | Kettlebell halo (alternate directions) |
| | Dumbbell curl | Kettlebell curl (both hands on the handle) |
| | Cable triceps pushdown | Overhead kettlebell triceps extension (both hands) |
| Lower B | Trap-bar deadlift | Kettlebell deadlift (bell between your feet) |
| | Bulgarian split squat | Goblet Bulgarian split squat (stable support) |
| | Leg curl machine | Single-leg kettlebell Romanian deadlift |
| | Hip abduction machine | Side-lying hip raises (no kettlebell needed) |
| | Standing calf raise | Single-leg calf raise holding the kettlebell |
| | Cable Pallof press | Kettlebell suitcase hold |
