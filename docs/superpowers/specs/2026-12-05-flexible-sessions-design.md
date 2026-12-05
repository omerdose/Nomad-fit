# Flexible sessions (next in line) — design

**Date:** 2026-12-05 · **Size:** small change · **Supersedes** the weekday
parts of `2026-12-05-full-body-restart-design.md` (the full-body session
itself and the restart setting stay).

## Intent

Omer travels, so a plan pinned to weekdays means missed sessions. He wants to
train on whichever day suits him. He chose "next in line" over "pick any
workout".

## Goals

- The app shows the **next session in the sequence** on any day. It moves
  forward only when a session is marked complete. Days without a session are
  rest days; nothing is skipped.
- Sequence: the restart phase's full-body sessions first, then Upper A →
  Lower A → Upper B → Lower B on repeat.
- The restart phase counts **sessions, not weeks**: 6 by default (the old
  "2 weeks × 3"). Setting: Off, 6, 9 or 12 sessions.
- The first 6 sessions of the program are capped at 2 sets per exercise
  (replaces the "weeks 1–2" rule).
- Today tab says whether today's session is done and what comes next.
- A completed session can be undone on the same day.

## Non-goals

- Picking an arbitrary workout out of order (option B, rejected).
- More than one session per day; back-dating a session.
- Changes to yoga (still by weekday), food, check-ins, backups.

## Anti-goals

- Losing the full-body → split progression when travel causes a gap.
- Breaking saved data or old backups that have no session log.

## Approaches

1. **Session log + derived position (chosen).** Store completed sessions as
   `state.sessions = [{date, type}]`. The next workout is a pure function of
   how many are logged and the restart setting. Undo is removing today's
   entry. No weekday tables.
2. **Counter only** (`state.done = n`). Smaller, but cannot show "done today"
   or undo safely, and loses the history.
3. **Keep weekday tables and add a "shift by N days" offset.** Still
   calendar-bound; a missed week still skips sessions.

## Builder's calls (not Omer's decisions)

- The Train tab shows only the current session (today's if done, otherwise
  the next) plus a "Coming up" line; the weekday chips are removed.
- The workout is no longer one of "Today's essentials" (3 items instead of
  4); the card at the top of Today carries its state instead, so rest days
  can reach 3/3.
- Setting is still stored as `state.restart` in weeks (×3 = sessions), so
  existing saved settings carry over.
- Service-worker cache name goes to `nomad-fit-v3`.
- The header's "WEEK n / 12" stays calendar-based from the start date.
