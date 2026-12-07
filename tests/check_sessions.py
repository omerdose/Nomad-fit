"""Browser check for the next-in-line session queue.

Usage:
  python3 -m http.server 8080 --directory <repo>   (in another shell)
  python3 tests/check_sessions.py http://localhost:8080/ [screenshot-dir]

Needs Python Playwright and Chrome (set CHROME to its path if not the default).
"""
import base64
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
    # The browser logs every failed request; the mocked photo service fails on purpose in some cases.
    page.on("console", lambda m: errors.append(m.text)
            if m.type == "error" and "/api/recognize" not in (m.location or {}).get("url", "") else None)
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
    return page.inner_text(".planrow.lift strong")


def lift_state(page):
    return page.get_attribute(".planrow.lift", "data-state")


def headline(page):
    return page.inner_text("h1.heading")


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
    check("today-fresh/pill", lift_state(pg), "next")
    check("today-fresh/essentials", pg.locator(".task").count(), 3)
    check("today-fresh/no-metrics-row", pg.locator(".metrics").count(), 0)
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
        check("complete/undo-offered", pg.locator("[data-undo]").count(), 1)
        check("double-complete/no-button", pg.locator("[data-complete]").count(), 0)
        check("complete/log", len(saved_sessions(pg)), 1)
        pg.click('[data-nav="today"]')
        check("complete/pill", lift_state(pg), "done")
        check("complete/card", card(pg), "Full body")
        check_in("complete/next-up", "Next: Full body", pg.inner_text(".planrow.lift"))
        shot(pg, "today-done.png")
        pg.reload(wait_until="load")
        check("complete/after-reload", lift_state(pg), "done")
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
    check("bad-type/pill", lift_state(pg), "done")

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
    check("old-backup/run-card", pg.locator(".planrow.run strong").count() and pg.inner_text(".planrow.run strong"), "2.5 km")
    train(pg)
    check_in("old-backup/label", "Session 1 of 6", pg.inner_text("#app"))
    if pg.locator("[data-complete]").count():
        pg.click("[data-complete]")
    check("old-backup/complete", len(saved_sessions(pg)), 1)

    # --- runs: a second, independent queue ---------------------------------
    def run_card(page):
        if not page.locator(".planrow.run strong").count():
            return None
        kind = page.inner_text(".planrow.run small").split(" · ")[0].lower()
        return page.inner_text(".planrow.run strong") + " " + kind

    def run_text(page):
        return page.inner_text(".planrow.run") if page.locator(".planrow.run").count() else ""

    def run_state(page):
        return page.get_attribute(".planrow.run", "data-state") if page.locator(".planrow.run").count() else None

    def run_view(page):
        page.click(".planrow.run")
        return page.inner_text("#app")

    def saved_runs(page):
        return page.evaluate(f"(JSON.parse(localStorage.getItem('{KEY}'))||{{}}).runs||[]")

    def past_runs(n):
        return [{"date": f"2026-10-{i % 28 + 1:02d}", "km": 3} for i in range(n)]

    pg = open_app(b, state={})
    check("run/today-card", run_card(pg), "2.5 km easy run")
    check("run/today-state", run_state(pg), "next")
    check_in("run/today-label", "1 of 45", run_text(pg))
    shot(pg, "today-with-run.png")
    has_open = pg.locator('.planrow.run[data-view="run"]').count() == 1
    check("run/open-button", has_open, True)
    if has_open:
        pg.click('.planrow.run')
        check("run/view-active", pg.locator(".segment.view button.active").inner_text(), "Run")
        check("run/no-exercises", pg.locator(".exercise").count(), 0)
        body = pg.inner_text("#app")
        check("run/big-number", pg.inner_text(".bignum").replace("\n", "").replace(" ", ""), "2.5km")
        check_in("run/train-label", "Easy run · Run 1 of 45 · week 1 of 15", body)
        check_in("run/coming-up", "Coming up: 3 km → 3 km → 2.5 km", body)
        shot(pg, "train-run.png", full=True)
        pg.click("[data-run-complete]")
        check("run/undo-offered", pg.locator("[data-run-undo]").count(), 1)
        check("run/double-complete/no-button", pg.locator("[data-run-complete]").count(), 0)
        check("run/log", saved_runs(pg), [{"date": "2026-12-07", "km": 2.5}])
        check("run/sessions-untouched", len(saved_sessions(pg)), 0)
        pg.click('[data-tview="lift"]')
        check("run/back-to-strength", pg.locator(".exercise").count(), 7)
        check("run/strength-still-next", pg.locator("[data-complete]").count(), 1)
        pg.click('[data-nav="today"]')
        check("run/done-state", run_state(pg), "done")
        check_in("run/next-up", "Next: 3 km", run_text(pg))
        check("run/strength-card-unchanged", lift_state(pg), "next")
        pg.reload(wait_until="load")
        check("run/after-reload", run_state(pg), "done")
        pg.click('.planrow.run')
        pg.click("[data-run-undo]")
        check("run/undo", saved_runs(pg), [])
        check("run/undo-button-back", pg.locator("[data-run-complete]").count(), 1)

    ladder = {2: "3 km long run", 5: "3.3 km long run", 20: "5 km long run", 21: "3.5 km easy run",
              44: "10 km long run", 45: "5 km easy run", 47: "10 km long run"}
    for n, want in ladder.items():
        check(f"run/ladder/{n}", run_card(open_app(b, state={"runs": past_runs(n)})), want)
    check_in("run/last-label", "Run 45 of 45 · week 15 of 15", run_view(open_app(b, state={"runs": past_runs(44)})))
    check_in("run/hold-label", "holding at 10 km", run_view(open_app(b, state={"runs": past_runs(45)})))

    # --- what to do today: lift, run, both or rest ---------------------------
    lifted = lambda day: [{"date": day, "type": "fullBody"}]
    ran = lambda day: [{"date": day, "km": 3}]
    advice = [
        ("nothing-yet", {}, "Lift day", "lift"),
        ("lifted-yesterday", {"sessions": lifted("2026-12-06")}, "Run day", "run"),
        ("ran-yesterday", {"runs": ran("2026-12-06")}, "Lift day", "lift"),
        ("both-yesterday", {"sessions": lifted("2026-12-06"), "runs": ran("2026-12-06")}, "Rest day", None),
        ("lifted-today", {"sessions": lifted("2026-12-07")}, "Lift done", None),
        ("ran-today", {"runs": ran("2026-12-07")}, "Run done", None),
        ("both-today", {"sessions": lifted("2026-12-07"), "runs": ran("2026-12-07")}, "All done", None),
    ]
    for name, st, want_head, want_pick in advice:
        pg = open_app(b, state=st)
        check(f"advice/{name}/headline", headline(pg), want_head)
        picked = pg.locator(".planrow.pick")
        check(f"advice/{name}/pick", picked.get_attribute("data-view") if picked.count() else None, want_pick)
    check_in("advice/gap-rule", "2 hour", open_app(b, state={"runs": ran("2026-12-07")}).inner_text(".lead"))

    # --- readable at a glance ------------------------------------------------
    def px(page, sel, prop="fontSize"):
        return float(page.locator(sel).first.evaluate(f"e => getComputedStyle(e).{prop}").replace("px", ""))

    def height(page, sel):
        return page.locator(sel).first.bounding_box()["height"]

    def overflow(page):
        return page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")

    pg = open_app(b, state={})
    check("glance/today/headline-size>=40", px(pg, "h1.heading") >= 40, True)
    check("glance/today/row-title-size>=22", px(pg, ".planrow strong") >= 22, True)
    check("glance/today/row-height>=80", height(pg, ".planrow") >= 80, True)
    check("glance/today/checkbox>=28", height(pg, ".check") >= 28, True)
    check("glance/today/smallest-text>=14", px(pg, ".task small") >= 14, True)
    check("glance/today/no-sideways-scroll", overflow(pg), 0)
    shot(pg, "after-today.png")
    train(pg)
    check("glance/train/exercise-name-size>=20", px(pg, ".exname") >= 20, True)
    check("glance/train/set-button-height>=52", height(pg, ".setbtn") >= 52, True)
    check("glance/train/prose-collapsed", pg.locator("details.more").count() == 1 and not pg.locator("details.more[open]").count(), True)
    check("glance/train/no-sideways-scroll", overflow(pg), 0)
    check("glance/train/current-is-first", pg.locator(".exercise.now .exname").all_inner_texts(), ["Goblet squat"])
    check_in("glance/train/progress-start", "0 of 7 exercises done", pg.inner_text("#app"))
    pg.locator(".exercise").first.locator(".setbtn").nth(0).click()
    pg.locator(".exercise").first.locator(".setbtn").nth(1).click()
    check("glance/train/first-marked-done", pg.locator(".exercise.done .exname").all_inner_texts(), ["Goblet squat"])
    check("glance/train/current-moves-on", pg.locator(".exercise.now .exname").all_inner_texts(), ["Dumbbell bench press"])
    check_in("glance/train/progress-one", "1 of 7 exercises done", pg.inner_text("#app"))
    shot(pg, "after-train.png", full=True)
    pg.click('[data-tview="run"]')
    check("glance/run/number-size>=80", px(pg, ".bignum") >= 80, True)
    check("glance/run/no-sideways-scroll", overflow(pg), 0)
    shot(pg, "after-run.png")
    pg = open_app(b, state={"mode": "kb", "sessions": past(8)})
    train(pg)
    check("glance/train/long-names-no-sideways-scroll", overflow(pg), 0)

    # --- exercise photos -------------------------------------------------------
    NO_PHOTO = {"Pike push-ups", "Kettlebell halo (alternate directions)"}
    seen, without, broken = set(), set(), []
    for mode in ("gym", "home", "kb"):
        for n in (0, 6, 7, 8, 9):
            pg = open_app(b, state={"mode": mode, "sessions": past(n)})
            train(pg)
            pg.wait_for_load_state("networkidle")
            for ex in pg.locator(".exercise").all():
                name = ex.locator(".exname").inner_text()
                seen.add(name)
                img = ex.locator(".thumb img")
                if not img.count():
                    without.add(name)
                elif img.evaluate("i => i.complete && i.naturalWidth") != 720:
                    broken.append(name)
    check("photos/exercise-texts-covered", len(seen), 67)
    check("photos/only-known-gaps", without, NO_PHOTO)
    check("photos/none-broken", broken, [])

    pg = open_app(b, state={"mode": "home"})
    train(pg)
    check("photos/closed-by-default", pg.locator(".pic").count(), 0)
    check("photos/thumb-size>=72", height(pg, ".thumb") >= 72, True)
    pg.locator(".thumb").first.click()
    pg.wait_for_load_state("networkidle")
    check("photos/opens", pg.locator(".pic img").count(), 1)
    check("photos/large-loads", pg.locator(".pic img").evaluate("i => i.complete && i.naturalWidth"), 720)
    cap = pg.inner_text(".pic figcaption")
    check_in("photos/similar-note", "Shown without the backpack", cap)
    check_in("photos/credit", "Free Exercise DB", cap)
    check("photos/open-no-sideways-scroll", overflow(pg), 0)
    shot(pg, "photos-open.png")
    pg.locator(".thumb").first.click()
    check("photos/closes", pg.locator(".pic").count(), 0)
    pg = open_app(b, state={})
    train(pg)
    pg.locator(".thumb").first.click()
    check("photos/exact-match-has-no-note", "Shown" in pg.inner_text(".pic figcaption"), False)
    pg.click('[data-nav="progress"]')
    check("photos/credit-link", pg.locator('a[href="https://github.com/yuhonas/free-exercise-db"]').count(), 1)

    # --- food log --------------------------------------------------------------
    def food(page):
        page.click('[data-nav="food"]')

    def totals(page):
        return page.inner_text("h1.heading").replace("\n", " "), page.inner_text(".meter .mval").replace("\n", " ")

    def suggestions(page):
        return page.locator("#sugg .sugg:not(.own) strong").all_inner_texts()

    def saved_food(page, day="2026-12-07"):
        return page.evaluate(f"((JSON.parse(localStorage.getItem('{KEY}'))||{{}}).food||{{}})['{day}']||[]")

    ZERO = ("0 / 150 g protein", "0 / 2,200 kcal")
    ONI = "Onigiri, plain or pickled plum"
    pg = open_app(b, state={})
    food(pg)
    check("food/start-totals", totals(pg), ZERO)
    check("food/plan-kept", pg.locator(".meal").count(), 4)
    check("food/grocery-kept", pg.locator("[data-grocery]").count(), 9)
    check("food/location-kept", pg.locator("#region").count(), 1)
    check("food/no-suggestions-yet", suggestions(pg), [])
    pg.fill("#foodsearch", "onig")
    check_in("food/suggests-onigiri", ONI, suggestions(pg))
    check("food/typing-keeps-focus", pg.evaluate("document.activeElement.id + '|' + document.activeElement.value"), "foodsearch|onig")
    for q, want in [("edamame 7eleven", "Edamame in pods, small bag"), ("smoothie protein", "Vegan protein smoothie"),
                    ("peanuts small", "Peanuts, small bag"), ("SOY milk", "Soy milk, unsweetened"), ("rice ball", ONI)]:
        pg.fill("#foodsearch", q)
        got = suggestions(pg)
        check(f"food/search/{q}", got[0] if got else None, want)
    pg.fill("#foodsearch", "onig")
    check("glance/food/search-height>=52", height(pg, "#foodsearch") >= 52, True)
    check("glance/food/suggestion-height>=56", height(pg, "#sugg .sugg") >= 56, True)
    check("glance/food/no-sideways-scroll-typing", overflow(pg), 0)
    shot(pg, "food-search.png")
    pg.locator("#sugg .sugg", has_text=ONI).click()
    check("food/added-row", pg.locator(".logrow strong").all_inner_texts(), [ONI])
    check("food/added-totals", totals(pg), ("3 / 150 g protein", "180 / 2,200 kcal"))
    check("food/search-cleared", pg.input_value("#foodsearch"), "")
    check("food/saved", saved_food(pg), [{"n": ONI, "s": "1 piece", "k": 180, "p": 3, "q": 1}])
    check("food/recent-offered", suggestions(pg), [ONI])
    pg.click("[data-inc]")
    check("food/plus", totals(pg), ("6 / 150 g protein", "360 / 2,200 kcal"))
    pg.locator("#sugg .sugg").first.click()
    check("food/recent-adds-to-same-row", (pg.locator(".logrow").count(), saved_food(pg)[0]["q"]), (1, 3))
    check("glance/food/qty-button>=48", height(pg, ".qbtn") >= 48, True)
    pg.click("[data-dec]")
    pg.click("[data-dec]")
    check("food/minus", totals(pg), ("3 / 150 g protein", "180 / 2,200 kcal"))
    pg.click("[data-dec]")
    check("food/minus-removes", (pg.locator(".logrow").count(), totals(pg)), (0, ZERO))

    pg.check('[data-check="meal0"]')
    check("food/plan-meal-counts", totals(pg), ("39 / 150 g protein", "540 / 2,200 kcal"))
    pg.click('[data-nav="today"]')
    check("food/today-row", pg.inner_text(".planrow.food strong"), "39 / 150 g")
    check("food/today-oats-is-the-same-tick", pg.is_checked('[data-check="meal0"]'), True)
    pg.click(".planrow.food")
    check("food/today-row-opens-food", pg.locator("#foodsearch").count(), 1)
    pg.click('[data-mealday="1"]')
    check("food/other-day-empty", totals(pg), ZERO)
    pg.click('[data-mealday="5"]')
    pg.check('[data-check="meal2"]')
    check("food/restaurant-dinner-not-counted", totals(pg), ZERO)
    pg.click('[data-mealday="0"]')
    for q in ("edamame 7eleven", "peanuts small", "smoothie protein"):
        pg.fill("#foodsearch", q)
        pg.locator("#sugg .sugg").first.click()
    check("food/day-total", totals(pg), ("90 / 150 g protein", "1,155 / 2,200 kcal"))
    check("glance/food/no-sideways-scroll-log", overflow(pg), 0)
    check("glance/food/number-size>=40", px(pg, "h1.heading") >= 40, True)
    shot(pg, "food-log.png")

    pg = open_app(b, state={})
    food(pg)
    pg.fill("#foodsearch", "zzbar")
    check("food/own/no-match", suggestions(pg), [])
    pg.click("[data-own]")
    check("food/own/name-prefilled", pg.input_value("#ff-n"), "zzbar")
    pg.fill("#ff-s", "1 bar")
    pg.fill("#ff-k", "200")
    pg.fill("#ff-p", "20")
    pg.click('#foodform button[type="submit"]')
    check("food/own/logged", totals(pg), ("20 / 150 g protein", "200 / 2,200 kcal"))
    pg.reload(wait_until="load")
    food(pg)
    pg.fill("#foodsearch", "zzb")
    check("food/own/suggested-after-reload", suggestions(pg), ["zzbar"])
    check_in("food/own/tagged", "yours", pg.inner_text("#sugg"))
    pg.fill("#foodsearch", "")
    pg.click("details.myfoods summary")
    pg.click("[data-delfood]")
    pg.fill("#foodsearch", "zzb")
    check("food/own/removed-from-suggestions", suggestions(pg), [])
    check("food/own/log-kept", totals(pg)[0], "20 / 150 g protein")

    # --- photo recognition (server mocked) -------------------------------------
    PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
    with tempfile.NamedTemporaryFile("wb", suffix=".png", delete=False) as imgf:
        imgf.write(PNG)
    FOUND = {"items": [{"name": "Onigiri, salmon", "serving": "1 piece", "kcal": 190, "protein": 6},
                       {"name": "<b>Green tea</b>", "serving": "500 ml bottle", "kcal": 0, "protein": 0}],
             "note": "Portion judged from the wrapper."}

    def photo_app(responses):
        """Open the Food tab with /api/recognize answered from `responses` (status, body) in order."""
        page = open_app(b, state={})
        sent = []

        def handle(route):
            sent.append(json.loads(route.request.post_data))
            status, body = responses[min(len(sent), len(responses)) - 1]
            if status is None:
                route.abort()
            else:
                route.fulfill(status=status, content_type="application/json", body=json.dumps(body))

        page.route("**/api/recognize", handle)
        food(page)
        return page, sent

    def photo_text(page):
        return page.inner_text("#photoarea")

    pg, sent = photo_app([(200, FOUND)])
    check("photo/button-exists", pg.locator("#photofile").count(), 1)
    check("glance/photo/button-height>=52", height(pg, ".photobtn") >= 52, True)
    pg.evaluate("localStorage.setItem('nomadfit-photo-pass', 'open-sesame')")
    pg.set_input_files("#photofile", imgf.name)
    pg.wait_for_selector("[data-ppick]")
    check("photo/one-request", len(sent), 1)
    check("photo/sends-passcode", sent[0].get("passcode"), "open-sesame")
    check("photo/sends-jpeg", base64.b64decode(sent[0].get("image", ""))[:3], b"\xff\xd8\xff")
    check("photo/results", pg.locator("[data-ppick] strong").all_inner_texts(), ["Onigiri, salmon", "<b>Green tea</b>"])
    check_in("photo/estimate-label", "Estimates", photo_text(pg))
    check_in("photo/note", "Portion judged from the wrapper.", photo_text(pg))
    check("photo/markup-not-injected", pg.locator("#photoarea b").count(), 0)
    shot(pg, "photo-results.png")
    pg.locator("[data-ppick]").first.click()
    check("photo/adds-to-log", pg.locator(".logrow strong").all_inner_texts(), ["Onigiri, salmon"])
    check("photo/totals", totals(pg), ("6 / 150 g protein", "190 / 2,200 kcal"))
    check("photo/other-result-stays", pg.locator("[data-ppick] strong").all_inner_texts(), ["<b>Green tea</b>"])
    pg.click("[data-photoclose]")
    check("photo/done-clears", photo_text(pg).strip(), "")
    stored = pg.evaluate("Object.keys(localStorage).map(k => localStorage.getItem(k)).join('|')")
    check("photo/image-not-stored", sent[0]["image"][:40] in stored or "data:image" in stored, False)
    check("photo/passcode-not-in-backup-data", "open-sesame" in pg.evaluate(f"localStorage.getItem('{KEY}')"), False)

    pg, sent = photo_app([(401, {"error": "passcode"}), (200, FOUND)])
    pg.set_input_files("#photofile", imgf.name)
    pg.wait_for_selector("#passform")
    check("photo/asks-for-passcode", sent[0].get("passcode"), "")
    pg.fill("#pp", "open-sesame")
    pg.click('#passform button[type="submit"]')
    pg.wait_for_selector("[data-ppick]")
    check("photo/retries-with-passcode", (len(sent), sent[1].get("passcode"), sent[1].get("image") == sent[0].get("image")), (2, "open-sesame", True))
    check("photo/passcode-remembered", pg.evaluate("localStorage.getItem('nomadfit-photo-pass')"), "open-sesame")

    for name, resp, want in [("limit", (429, {"error": "quota"}), "used up"), ("not-set-up", (503, {"error": "not_configured"}), "set up"),
                             ("server-error", (502, {"error": "upstream"}), "search"), ("offline", (None, None), "connection"),
                             ("nothing-found", (200, {"items": [], "note": ""}), "No food")]:
        pg, sent = photo_app([resp])
        pg.evaluate("localStorage.setItem('nomadfit-photo-pass', 'x')")
        pg.set_input_files("#photofile", imgf.name)
        pg.wait_for_selector("#photoarea [role=alert]")
        check_in(f"photo/message/{name}", want, photo_text(pg))
        check(f"photo/message/{name}/search-still-works", pg.locator("#foodsearch").count(), 1)

    # --- scans left today ------------------------------------------------------
    # The test clock is 12:00 in Bangkok = 21:00 the previous evening in California, where Google's daily quota resets.
    def scan_line(page):
        return page.inner_text(".scanleft").strip()

    pg, sent = photo_app([(200, FOUND)])
    check("scans/start", scan_line(pg), "20 of 20 scans left · resets in 3 h 0 min")
    pg.evaluate("localStorage.setItem('nomadfit-photo-pass', 'x')")
    pg.set_input_files("#photofile", imgf.name)
    pg.wait_for_selector("[data-ppick]")
    check("scans/after-one", scan_line(pg), "19 of 20 scans left · resets in 3 h 0 min")
    pg.reload(wait_until="load")
    food(pg)
    check("scans/survives-reload", scan_line(pg), "19 of 20 scans left · resets in 3 h 0 min")

    pg, sent = photo_app([(401, {"error": "passcode"})])
    pg.set_input_files("#photofile", imgf.name)
    pg.wait_for_selector("#passform")
    pg.click("[data-photoclose]")
    check("scans/refused-request-not-counted", scan_line(pg), "20 of 20 scans left · resets in 3 h 0 min")

    pg, sent = photo_app([(429, {"error": "quota", "daily": True, "limit": 15, "retry": None})])
    pg.evaluate("localStorage.setItem('nomadfit-photo-pass', 'x')")
    pg.set_input_files("#photofile", imgf.name)
    pg.wait_for_selector("#photoarea [role=alert]")
    check("scans/limit-learned-from-google", scan_line(pg), "0 of 15 scans left · resets in 3 h 0 min")
    check_in("scans/limit-message-says-when", "3 h 0 min", photo_text(pg))

    pg, sent = photo_app([(429, {"error": "quota", "daily": False, "limit": None, "retry": 40})])
    pg.evaluate("localStorage.setItem('nomadfit-photo-pass', 'x')")
    pg.set_input_files("#photofile", imgf.name)
    pg.wait_for_selector("#photoarea [role=alert]")
    check_in("scans/per-minute-message", "40 seconds", photo_text(pg))
    check("scans/per-minute-keeps-daily-count", scan_line(pg), "19 of 20 scans left · resets in 3 h 0 min")

    pg = open_app(b, state={})
    pg.evaluate("""localStorage.setItem('nomadfit-scans', JSON.stringify({day: '2026-12-01', used: 9, limit: 30}))""")
    food(pg)
    check("scans/new-day-resets-count-keeps-limit", scan_line(pg), "30 of 30 scans left · resets in 3 h 0 min")
    pg.click('[data-nav="progress"]')
    pg.fill("#scanlimit", "50")
    pg.locator("#scanlimit").dispatch_event("change")
    food(pg)
    check("scans/limit-setting", scan_line(pg), "50 of 50 scans left · resets in 3 h 0 min")

    os.unlink(imgf.name)

    # --- removing a logged food ------------------------------------------------
    pg = open_app(b, state={})
    food(pg)
    pg.fill("#foodsearch", "onig")
    pg.locator("#sugg .sugg").first.click()
    check("remove/bin-at-one", (pg.locator("[data-dec] svg").count(), pg.get_attribute("[data-dec]", "aria-label")), (1, f"Remove {ONI}"))
    pg.click("[data-inc]")
    check("remove/minus-above-one", (pg.locator("[data-dec] svg").count(), pg.inner_text("[data-dec]").strip(), pg.get_attribute("[data-dec]", "aria-label")), (0, "−", f"One less {ONI}"))
    pg.click("[data-dec]")
    shot(pg, "food-remove.png")
    pg.click("[data-dec]")
    check("remove/removes", (pg.locator(".logrow").count(), totals(pg)), (0, ZERO))

    # --- icons on the scan and search controls ---------------------------------
    check("icons/scan-button", pg.locator(".photobtn svg").count(), 1)
    check("icons/search-field", pg.locator(".searchwrap svg").count(), 1)
    check("icons/scans-left", pg.locator(".scanleft svg").count(), 1)
    check_in("icons/scan-button-label", "Scan", pg.inner_text(".photobtn"))
    pg.fill("#foodsearch", "zz")
    check("icons/own-food", pg.locator("[data-own] svg").count(), 1)

    # --- coming up ---------------------------------------------------------------
    def coming(page):
        return [" | ".join(x.strip() for x in r.split("\n") if x.strip()) for r in page.locator(".uprow").all_inner_texts()]

    WEEK = ["Tue 8 | Run | 2.5 km easy run", "Wed 9 | Lift | Full body", "Thu 10 | Run | 3 km easy run",
            "Fri 11 | Lift | Full body", "Sat 12 | Run | 3 km long run", "Sun 13 | Rest | Day off"]
    pg = open_app(b, state={})
    check("upcoming/fresh", coming(pg), WEEK)
    check_in("upcoming/explains", "shifts", pg.inner_text(".upnote"))
    shot(pg, "today-v11.png", full=True)
    check("upcoming/after-lifting-today", coming(open_app(b, state={"sessions": lifted("2026-12-07")})), WEEK)
    check("upcoming/after-running-today", coming(open_app(b, state={"runs": ran("2026-12-07")}))[:3],
          ["Tue 8 | Lift | Full body", "Wed 9 | Run | 3 km easy run", "Thu 10 | Lift | Full body"])
    check("upcoming/into-the-split", coming(open_app(b, state={"sessions": past(5)}))[:4],
          ["Tue 8 | Run | 2.5 km easy run", "Wed 9 | Lift | Upper A", "Thu 10 | Run | 3 km easy run", "Fri 11 | Lift | Lower A"])
    six = {"sessions": [{"date": f"2026-12-0{i}", "type": "fullBody"} for i in range(1, 7)]}
    pg = open_app(b, state=six)
    check("advice/six-days-in-a-row/headline", headline(pg), "Rest day")
    check("advice/six-days-in-a-row/pick", pg.locator(".planrow.pick").count(), 0)

    # --- breathing room ----------------------------------------------------------
    pg = open_app(b, state={})
    check("space/page-side-padding>=22", px(pg, "#app", "paddingLeft") >= 22, True)
    check("space/section-gap>=36", px(pg, ".section", "marginTop") >= 36, True)
    check("space/card-padding>=22", px(pg, ".card", "paddingLeft") >= 22, True)
    check("space/plan-row-gap>=14", px(pg, ".plan", "rowGap") >= 14, True)
    check("space/today-no-sideways-scroll", overflow(pg), 0)
    train(pg)
    check("space/exercise-padding>=24", px(pg, ".exercise:not(.now)", "paddingTop") >= 24, True)
    check("space/current-exercise-fills-card", pg.evaluate("(() => { const c = document.querySelector('.exercise.now').getBoundingClientRect(), k = document.querySelector('.exercise.now').parentElement.getBoundingClientRect(); return Math.round(c.left - k.left) + ',' + Math.round(k.right - c.right) })()"), "1,1")
    check("space/train-no-sideways-scroll", overflow(pg), 0)
    shot(pg, "train-v11.png")
    food(pg)
    check("space/food-no-sideways-scroll", overflow(pg), 0)
    shot(pg, "food-v11.png", full=True)

    # --- equipment modes -------------------------------------------------
    def variants(page):
        return page.locator(".exercise .exname").all_inner_texts()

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
        check(f"carry/{mode}/last-slot", pg.locator(".exercise .slot").last.inner_text(), "Loaded carry")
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
check("cache-name", "nomad-fit-v11" in sw, True)
check("no-console-errors", errors, [])

# Every photo the app refers to is precached for offline use, and nothing else is.
app_src = urllib.request.urlopen(URL.rstrip("/") + "/app.js").read().decode()
pics_src = re.search(r"const pics=(\{.*?\});", app_src)
used = {v[0] for v in json.loads(pics_src.group(1)).values()} if pics_src else set()
cached = set(re.findall(r"'\./img/([a-z0-9-]+)\.jpg'", sw))
check("photos/files-used", len(used), 44)
check("photos/precached-equals-used", cached == used and bool(used), True)
missing = []
for name in sorted(cached):
    try:
        urllib.request.urlopen(URL.rstrip("/") + f"/img/{name}.jpg").read(16)
    except Exception:
        missing.append(name)
check("photos/all-files-served", missing, [])

# Built-in food list: enough entries, unique names, and no row claiming more protein than its calories allow.
foods_src = re.search(r"const foods=(\[\[.*?\]\]);", app_src)
db = json.loads(foods_src.group(1)) if foods_src else []
check("food/db-size>=95", len(db) >= 95, True)
check("food/db-unique-names", len({f[0] for f in db}), len(db))
check("food/db-bad-rows", [f[0] for f in db if not (f[0] and f[1] and f[2] > 0 and f[3] >= 0 and f[3] * 4 <= f[2] * 1.1)], [])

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
