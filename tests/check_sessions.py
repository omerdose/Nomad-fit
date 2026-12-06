"""Browser check for the next-in-line session queue.

Usage:
  python3 -m http.server 8080 --directory <repo>   (in another shell)
  python3 tests/check_sessions.py http://localhost:8080/ [screenshot-dir]

Needs Python Playwright and Chrome (set CHROME to its path if not the default).
"""
import json
import os
import re
import sys
import tempfile
import urllib.request

from playwright.sync_api import sync_playwright

URL = sys.argv[1]
SHOTS = sys.argv[2] if len(sys.argv) > 2 else None
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
KEY = "nomadfit-v1"

failures = []
errors = []


def check(case, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {case}: {got!r}" + ("" if ok else f"  (wanted {want!r})"))
    if not ok:
        failures.append(case)


def check_in(case, needle, text):
    ok = needle in text
    print(f"{'PASS' if ok else 'FAIL'}  {case}: {needle!r}" + ("" if ok else f"  (not found in {text[:120]!r}...)"))
    if not ok:
        failures.append(case)


def past(n):
    """n sessions logged on earlier dates (the type is not what drives the queue)."""
    return [{"date": f"2026-11-{i + 1:02d}", "type": "fullBody"} for i in range(n)]


def open_app(browser, day="2026-12-07", state=None):
    """New isolated page with the clock fixed at local noon on `day`."""
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=2,
        timezone_id="Asia/Bangkok",
        service_workers="block",
    )
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("dialog", lambda d: d.accept())
    page.clock.install(time=f"{day}T12:00:00+07:00")
    if state is not None:
        # Only seed when empty so a reload keeps what the app saved.
        page.add_init_script(
            f"if(!localStorage.getItem('{KEY}'))localStorage.setItem('{KEY}',{json.dumps(json.dumps(state))})"
        )
    page.goto(URL, wait_until="load")
    return page


def card(page):
    return page.inner_text(".hero h2")


def pill(page):
    return page.inner_text(".hero .pill")


def train(page):
    page.click('[data-nav="workout"]')


def saved_sessions(page):
    return page.evaluate(f"(JSON.parse(localStorage.getItem('{KEY}'))||{{}}).sessions||[]")


def shot(page, name, full=False):
    if SHOTS:
        page.screenshot(path=os.path.join(SHOTS, name), full_page=full)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])

    for day, name in [("2026-12-07", "mon"), ("2026-12-08", "tue"), ("2026-12-13", "sun")]:
        check(f"any-day/{name}", card(open_app(b, day, {})), "Full body")

    pg = open_app(b, state={})
    check("today-fresh/pill", pill(pg), "YOUR NEXT SESSION")
    check("today-fresh/essentials", pg.locator(".task").count(), 3)
    check_in("today-fresh/count", "0/3", pg.inner_text(".metrics"))
    shot(pg, "today-next.png")

    train(pg)
    check("train-fresh/exercises", pg.locator(".exercise").count(), 7)
    check("train-fresh/set-buttons", pg.locator(".setbtn").count(), 14)
    body = pg.inner_text("#app")
    check_in("train-fresh/label", "Session 1 of 6", body)
    check_in("train-fresh/coming-up", "Coming up: Full body → Full body → Full body", body)
    check("train-fresh/no-day-chips", pg.locator(".daychips").count(), 0)
    shot(pg, "train-next.png", full=True)

    has_complete = pg.locator("[data-complete]").count() == 1
    check("complete/button-exists", has_complete, True)
    if has_complete:
        pg.click("[data-complete]")
        check_in("complete/train", "Completed today", pg.inner_text("#app"))
        check("double-complete/no-button", pg.locator("[data-complete]").count(), 0)
        check("complete/log", len(saved_sessions(pg)), 1)
        pg.click('[data-nav="today"]')
        check("complete/pill", pill(pg), "DONE TODAY ✓")
        check("complete/card", card(pg), "Full body")
        check_in("complete/next-up", "Next up: Full body", pg.inner_text(".hero"))
        shot(pg, "today-done.png")
        pg.reload(wait_until="load")
        check("complete/after-reload", pill(pg), "DONE TODAY ✓")
        train(pg)
        check_in("complete/label-stays", "Session 1 of 6", pg.inner_text("#app"))
        pg.click("[data-undo]")
        check_in("undo/label", "Session 1 of 6", pg.inner_text("#app"))
        check("undo/button-back", pg.locator("[data-complete]").count(), 1)
        check("undo/log", len(saved_sessions(pg)), 0)

    pg = open_app(b, state={"sessions": past(5)})
    check("last-restart/card", card(pg), "Full body")
    train(pg)
    body = pg.inner_text("#app")
    check_in("last-restart/label", "Session 6 of 6", body)
    check_in("last-restart/coming-up", "Coming up: Upper A → Lower A → Upper B", body)

    for n, want in [(6, "Upper A"), (7, "Lower A"), (8, "Upper B"), (9, "Lower B"), (10, "Upper A")]:
        check(f"split-cycle/{n}", card(open_app(b, state={"sessions": past(n)})), want)

    pg = open_app(b, state={"sessions": past(6)})
    train(pg)
    check("full-sets", pg.locator(".setbtn").count(), 18)
    check_in("full-sets/label", "Session 7 · upper/lower split", pg.inner_text("#app"))

    pg = open_app(b, state={"restart": 0})
    check("off/card", card(pg), "Upper A")
    train(pg)
    check("off/set-buttons", pg.locator(".setbtn").count(), 14)

    pg = open_app(b, state={"restart": 4, "sessions": past(6)})
    check("twelve/card", card(pg), "Full body")
    train(pg)
    check("twelve/set-buttons", pg.locator(".setbtn").count(), 20)

    pg = open_app(b, state={})
    pg.click('[data-nav="progress"]')
    check("setting/value", pg.input_value("#restart"), "2")
    check("setting/text", pg.locator("#restart option:checked").inner_text(), "6 sessions")
    pg.select_option("#restart", "0")
    pg.click('[data-nav="today"]')
    check("setting/off", card(pg), "Upper A")

    pg = open_app(b, state={"sessions": [{"date": "2026-12-07", "type": "zzz"}]})
    check("bad-type/card", card(pg), "Full body")
    check("bad-type/pill", pill(pg), "DONE TODAY ✓")

    pg = open_app(b, state={"sessions": past(3)})
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        # What the first version of the app exported: every original field, no `sessions` or `restart`.
        v1 = {"start": "2026-12-07", "mode": "gym", "region": "Chiang Mai",
              "checks": {}, "sets": {}, "logs": [], "groceries": {}}
        json.dump({"app": "nomad-fit", "version": 1, "data": v1}, f)
    pg.click('[data-nav="progress"]')
    pg.set_input_files("#import", f.name)
    pg.wait_for_timeout(300)
    os.unlink(f.name)
    pg.click('[data-nav="today"]')
    check("old-backup/card", card(pg), "Full body")
    check("old-backup/run-card", pg.locator(".run h3").count() and pg.inner_text(".run h3"), "2.5 km easy run")
    train(pg)
    check_in("old-backup/label", "Session 1 of 6", pg.inner_text("#app"))
    if pg.locator("[data-complete]").count():
        pg.click("[data-complete]")
    check("old-backup/complete", len(saved_sessions(pg)), 1)

    # --- runs: a second, independent queue ---------------------------------
    def run_card(page):
        return page.inner_text(".run h3") if page.locator(".run h3").count() else None

    def run_text(page):
        return page.inner_text(".run") if page.locator(".run").count() else ""

    def saved_runs(page):
        return page.evaluate(f"(JSON.parse(localStorage.getItem('{KEY}'))||{{}}).runs||[]")

    def past_runs(n):
        return [{"date": f"2026-10-{i % 28 + 1:02d}", "km": 3} for i in range(n)]

    pg = open_app(b, state={})
    check("run/today-card", run_card(pg), "2.5 km easy run")
    check_in("run/today-pill", "YOUR NEXT RUN", run_text(pg))
    check_in("run/today-label", "Run 1 of 45 · week 1 of 15", run_text(pg))
    shot(pg, "today-with-run.png")
    has_open = pg.locator('.run [data-view="run"]').count() == 1
    check("run/open-button", has_open, True)
    if has_open:
        pg.click('.run [data-view="run"]')
        check("run/view-active", pg.locator(".segment.view button.active").inner_text(), "Run")
        check("run/no-exercises", pg.locator(".exercise").count(), 0)
        body = pg.inner_text("#app")
        check_in("run/train-name", "2.5 km easy run", body)
        check_in("run/coming-up", "Coming up: 3 km → 3 km → 2.5 km", body)
        shot(pg, "train-run.png", full=True)
        pg.click("[data-run-complete]")
        check_in("run/completed", "Completed today", pg.inner_text("#app"))
        check("run/double-complete/no-button", pg.locator("[data-run-complete]").count(), 0)
        check("run/log", saved_runs(pg), [{"date": "2026-12-07", "km": 2.5}])
        check("run/sessions-untouched", len(saved_sessions(pg)), 0)
        pg.click('[data-tview="lift"]')
        check("run/back-to-strength", pg.locator(".exercise").count(), 7)
        check("run/strength-still-next", pg.locator("[data-complete]").count(), 1)
        pg.click('[data-nav="today"]')
        check_in("run/done-pill", "RUN DONE TODAY ✓", run_text(pg))
        check_in("run/next-up", "Next up: 3 km easy run", run_text(pg))
        check("run/strength-card-unchanged", pill(pg), "YOUR NEXT SESSION")
        pg.reload(wait_until="load")
        check_in("run/after-reload", "RUN DONE TODAY ✓", run_text(pg))
        pg.click('.run [data-view="run"]')
        pg.click("[data-run-undo]")
        check("run/undo", saved_runs(pg), [])
        check("run/undo-button-back", pg.locator("[data-run-complete]").count(), 1)

    ladder = {2: "3 km long run", 5: "3.3 km long run", 20: "5 km long run", 21: "3.5 km easy run",
              44: "10 km long run", 45: "5 km easy run", 47: "10 km long run"}
    for n, want in ladder.items():
        check(f"run/ladder/{n}", run_card(open_app(b, state={"runs": past_runs(n)})), want)
    check_in("run/last-label", "Run 45 of 45 · week 15 of 15", run_text(open_app(b, state={"runs": past_runs(44)})))
    check_in("run/hold-label", "holding at 10 km", run_text(open_app(b, state={"runs": past_runs(45)})))

    # --- equipment modes -------------------------------------------------
    def variants(page):
        return page.locator(".exercise h3 + .sub").all_inner_texts()

    pg = open_app(b, state={})
    train(pg)
    check("modes/buttons", pg.locator(".segment.modes button").all_inner_texts(), ["Gym", "No gym", "Kettlebell"])
    check("modes/gym-first", variants(pg)[0], "Goblet squat")
    pg.click('[data-mode="home"]')
    check("modes/home-first", variants(pg)[0], "Backpack squat")
    has_kb = pg.locator('[data-mode="kb"]').count() == 1
    check("modes/kb-button-exists", has_kb, True)
    if has_kb:
        pg.click('[data-mode="kb"]')
        check("modes/kb-first", variants(pg)[0], "Kettlebell goblet squat")
        check("modes/kb-active", pg.locator(".segment.modes button.active").inner_text(), "Kettlebell")
        shot(pg, "train-kettlebell.png", full=True)
        pg.reload(wait_until="load")
        train(pg)
        check("modes/kb-after-reload", variants(pg)[0], "Kettlebell goblet squat")

    # --- farmer's walk: last exercise of Lower A only ----------------------
    carry = {"gym": "Farmer’s walk (two heavy dumbbells or kettlebells)",
             "home": "Farmer’s walk (two loaded bags or water jugs)",
             "kb": "Kettlebell suitcase carry (one set per hand)"}
    for mode, want in carry.items():
        pg = open_app(b, state={"mode": mode, "sessions": past(7)})
        check(f"carry/{mode}/session", card(pg), "Lower A")
        train(pg)
        check(f"carry/{mode}/last-slot", pg.locator(".exercise h3").last.inner_text(), "7. Loaded carry")
        check(f"carry/{mode}/variant", variants(pg)[-1], want)
        if mode == "gym":
            check("carry/set-buttons", pg.locator(".setbtn").count(), 16)
            shot(pg, "train-lower-a.png", full=True)
    for n in (0, 6, 8, 9):
        pg = open_app(b, state={"sessions": past(n)})
        train(pg)
        check(f"carry/not-in/{n}", "carry" in pg.inner_text("#app").lower(), False)

    counts = {0: 7, 6: 7, 7: 7, 8: 7, 9: 6}
    for n, want in counts.items():
        pg = open_app(b, state={"mode": "kb", "sessions": past(n)})
        train(pg)
        texts = variants(pg)
        missing = [t for t in texts if not t.strip() or t.strip() == "undefined"]
        check(f"kb-complete/{n}/count", len(texts), want)
        check(f"kb-complete/{n}/missing", missing, [])

    pg = open_app(b, state={"mode": "zzz"})
    train(pg)
    check("modes/unknown-falls-back", variants(pg)[0], "Goblet squat")

    b.close()

sw = urllib.request.urlopen(URL.rstrip("/") + "/sw.js").read().decode()
check("cache-name", "nomad-fit-v6" in sw, True)
check("no-console-errors", errors, [])

# The safety rule the run plan is built on: no long run more than 10% above the previous one.
app = urllib.request.urlopen(URL.rstrip("/") + "/app.js").read().decode()
m = re.search(r"const runPlan=(\[\[.*?\]\]);", app)
plan = json.loads(m.group(1)) if m else []
longs = [w[2] for w in plan]
check("run/plan-weeks", len(plan), 15)
check("run/plan-longs", longs, [3, 3.3, 3.6, 3.9, 4.2, 4.6, 5, 5.5, 6, 6.6, 7.2, 7.9, 8.6, 9.4, 10])
check("run/long-steps-over-10pct", [y for x, y in zip(longs, longs[1:]) if y > x * 1.1 + 1e-9], [])
check("run/weeks-where-long-is-not-longest", [w for w in plan if max(w) != w[2]], [])

print(f"\n{len(failures)} failed" if failures else "\nall passed")
sys.exit(1 if failures else 0)
