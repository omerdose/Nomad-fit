# Flexible sessions Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Show the next workout in a fixed sequence on any day; advance only when a session is marked complete.

**Architecture:** `app.js` drops the weekday tables (`schedule`, `restartPlan`, `plan`) and derives the current workout from a session log in `state.sessions`. Today and Train both read the same helpers.

**Tech Stack:** Plain HTML/CSS/JS, no build. Test: Python Playwright driving Chrome against a local static server.

**Spec:** `docs/superpowers/specs/2026-12-05-flexible-sessions-design.md`

## Global Constraints

- No dependencies, no build step, existing minified style.
- Restart default 6 sessions (`state.restart` = 2 weeks × 3). Setting values 0, 2, 3, 4 (weeks) labelled Off / 6 / 9 / 12 sessions.
- First 6 logged sessions: at most 2 sets per exercise.
- localStorage key stays `nomadfit-v1`; new field `sessions: [{date:'YYYY-MM-DD', type}]`.
- Service-worker cache name `nomad-fit-v3`.

## Review Focus

1. Saved state or imported backup with no `sessions` field: behaves as an empty log.
2. Restart setting changed mid-program: next workout follows the new setting, no crash.
3. A logged entry whose `type` is unknown (hand-edited backup): falls back to the sequence.
4. Completing twice on one day: second tap does nothing (one session per day).
5. Undo, then complete again: same session number, no gap.

1, 2, 4 and 5 are pinned in `tests/check_sessions.py`; 3 is covered by the `curType` fallback and checked by the `bad-type` case.

---

### Task 1: Session queue

**Files:**
- Create: `tests/check_sessions.py` · Delete: `tests/check_restart.py`
- Modify: `app.js`, `sw.js`, `README.md`

**Interfaces (inside the `app.js` closure):**
- `names: {fullBody, upperA, lowerA, upperB, lowerB → display name}`, `split: string[4]`
- `restartN(): number` — restart sessions (`restartWeeks()*3`)
- `log(): {date, type}[]` — `state.sessions`, created if missing
- `typeAt(i: number): string` — workout type at sequence position `i`
- `doneIdx(ds: string): number` — index of the entry dated `ds`, or -1
- `curIdx(ds): number`, `curType(ds): string` — session shown for date `ds`
- `label(i): string` — "Session 3 of 6 · restart phase" / "Session 9 · upper/lower split"
- Buttons: `data-complete="<date>"`, `data-undo="<date>"`

- [ ] **Step 1:** Write `tests/check_sessions.py` (cases below).
- [ ] **Step 2:** Run against the current app. Expected: FAIL.
- [ ] **Step 3:** Implement; bump cache name; update README.
- [ ] **Step 4:** Run the test. Expected: all PASS, no console errors.
- [ ] **Step 5:** Look at phone-sized screenshots of Today and Train.
- [ ] **Step 6:** Commit, push branch, open pull request.

**Test cases** (N = sessions already logged on earlier dates):

| Case | Setup | Expect |
|------|-------|--------|
| any-day | N=0; Mon, Tue, Sun | Today card "Full body" on all three |
| today-fresh | N=0 | pill "YOUR NEXT SESSION"; 3 essentials; "0/3" |
| train-fresh | N=0 | 7 exercises, 14 set buttons, "Session 1 of 6", coming up "Full body → Full body → Full body" |
| complete | tap complete | Train shows "Completed today"; Today pill "DONE TODAY ✓", "Next up: Full body"; survives reload; log length 1 |
| double-complete | no complete button once done | log length stays 1 |
| undo | tap undo | back to "Session 1 of 6", log length 0 |
| last-restart | N=5 | "Full body", "Session 6 of 6", coming up "Upper A → Lower A → Upper B" |
| split-cycle | N=6..10 | Upper A, Lower A, Upper B, Lower B, Upper A |
| full-sets | N=6 | 18 set buttons |
| off | restart 0, N=0 | "Upper A", 14 set buttons |
| twelve | restart 4, N=6 | "Full body", 20 set buttons |
| setting | Progress | value "2", option text "6 sessions"; pick Off → Today "Upper A" |
| bad-type | today's entry has type "zzz" | page renders, card shows "Full body" |
| old-backup | import backup without `sessions` | Today "Full body", complete works |
| cache-name | — | `sw.js` contains `nomad-fit-v3` |
