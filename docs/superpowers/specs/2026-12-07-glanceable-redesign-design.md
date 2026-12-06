# Glanceable redesign — design and plan

**Date:** 2026-12-07 · **Size:** medium (Today, Strength and Run screens; design and plan in one file)

## Intent

Omer wants the app to be easy to read when he is not focused: mid-set,
tired, phone at arm's length. He also asked whether runs and gym days are
synced, and whether he should lift on a day he runs. They were two
independent queues with no guidance, so the redesign also answers "what
should I do today?".

He asked for the redesign to be researched against other fitness apps and
for it to be tried, not specified up front. It was built on a branch and
shown as before/after screenshots; nothing ships until he merges.

## What the research said

- Design for the gym, not the desk: one-handed, mid-set, dim light. Oversized
  tap targets (well above the 44–48 px minimum), big numbers readable at
  arm's length, glanceable progress.
  https://madegooddesigns.com/fitness-app-design/
- The home screen should show today's planned workout and one obvious start
  action. One action per screen; during a session show the current move and
  the next one only. https://www.zfort.com/blog/How-to-Design-a-Fitness-App-UX-UI-Best-Practices-for-Engagement-and-Retention
- Apple's workout guidance: during a session people need only
  session-specific controls, in large buttons, with large type arranged so
  the most important information is easy to read.
  https://developer.apple.com/design/human-interface-guidelines/workouts
- What lifters praise in Hevy over busier trackers: "the exercise with reps
  and weight on one screen. Big, uncluttered", and seeing which set you are
  on. https://feedback.bevel.health/feature-requests/p/strength-trainer-ui
- Lift/run interference shows up when the two are back to back, not when
  they are 2+ hours apart, and lifting first protects leg strength
  (sources in `2026-12-07-run-queue-design.md`).

## What was wrong before

- Today led with a decorative headline ("One day at a time.") and three
  static numbers; the thing to do today was the second and third card down.
- On the workout screen the actual exercise ("Goblet squat") was 12 px grey
  text under a bold slot name ("1. Squat"); sets × reps were 12 px; set
  buttons were small 12 px pills.
- Instructions sat in paragraphs above the exercises on every visit.
- Nothing showed how far through the session you were or which exercise was
  next.

## Decisions

**Today answers one question.** The headline is the advice ("Lift day",
"Run day", "Rest day", "Lift done", "Run done", "All done") with one sentence
under it. Two large rows follow, Lift and Run, each a single tap target with
the session name or distance in 26 px type. The recommended row is filled
green; a finished row shows a tick and what comes next.

Advice rules, using today's and yesterday's ticks:

| Situation | Headline | Recommended row |
|---|---|---|
| Lift and run both done today | All done | none |
| Lift done today | Lift done (run only if easy and 2+ hours later) | none |
| Run done today | Run done (lifting is fine after a 2 hour gap) | none |
| Both done yesterday | Rest day | none |
| Lifted yesterday | Run day | Run |
| Ran yesterday | Lift day | Lift |
| Nothing yesterday | Lift day (lift first, run later if you feel good) | Lift |

The queues stay independent; the advice only recommends.

**Workout screen.** Exercise name 22 px bold, sets × reps 19 px in the accent
colour, slot name small beside it. Set buttons are full-width, 58 px tall,
showing the set number and turning into a tick. A progress bar and
"n of 7 exercises done" sit at the top. The current exercise (first one with
an unticked set) is highlighted; finished ones are dimmed. Instructions move
into a closed "How this plan works" disclosure.

**Run screen.** The distance is a 104 px number. One full-width "Finish run"
button. Instructions in a closed disclosure.

**Everywhere.** Smallest text raised to 14 px, checkboxes to 30 px, segment
buttons to 48 px. The "Play" link for yoga sits on its checklist row instead
of a separate card. The protein and energy targets moved to the Food tab.

## Not changed

Colours, font, the Food and Progress layouts, the tab bar, the sequence
logic, saved data.

## Approaches considered for the workout screen

1. **Scrolling list with a highlighted current exercise (chosen).** Keeps the
   whole session visible, which Hevy users prefer, and needs no extra
   navigation.
2. **One exercise per screen with Next/Back.** Largest possible type, but
   hides what is coming and adds a tap per exercise.
3. **Keep the layout and only enlarge the type.** Leaves the slot name
   louder than the exercise and the prose in the way.

## Plan

- [ ] Rewrite the affected cases in `tests/check_sessions.py` and add: advice
      for all seven situations, minimum type and tap-target sizes, no
      sideways scroll (including the longest kettlebell names), current and
      finished exercise states, collapsed instructions. Run: FAIL.
- [ ] `app.js`: `advise`, new `todayPage`, `trainHead`, `runPage`,
      `workoutPage`; targets line on Food. `style.css`: new rules.
      `sw.js`: cache `nomad-fit-v7`. Run: PASS.
- [ ] Before/after screenshots. Commit, push, open pull request.
