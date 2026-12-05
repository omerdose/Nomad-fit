"""Browser check for the full-body restart phase.

Usage:
  python3 -m http.server 8080 --directory <repo>   (in another shell)
  python3 tests/check_restart.py http://localhost:8080/ [screenshot-dir]

Needs Python Playwright and Chrome (set CHROME to its path if not the default).
"""
import json
import os
import sys
import urllib.request

from playwright.sync_api import sync_playwright

URL = sys.argv[1]
SHOTS = sys.argv[2] if len(sys.argv) > 2 else None
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
KEY = "nomadfit-v1"
MON_START = {"start": "2026-12-07"}

failures = []
errors = []


def check(case, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {case}: {got!r}" + ("" if ok else f"  (wanted {want!r})"))
    if not ok:
        failures.append(case)


def open_app(browser, day, state=None):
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
    page.clock.install(time=f"{day}T12:00:00+07:00")
    if state is not None:
        # Only seed when empty so a reload keeps what the app saved.
        page.add_init_script(
            f"if(!localStorage.getItem('{KEY}'))localStorage.setItem('{KEY}',{json.dumps(json.dumps(state))})"
        )
    page.goto(URL, wait_until="load")
    return page


def today_title(page):
    return page.inner_text(".hero h2")


def train(page):
    page.click('[data-nav="workout"]')


def chips(page):
    return [t.split("\n")[-1] for t in page.locator(".daychips button").all_inner_texts()]


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])

    pg = open_app(b, "2026-12-07", MON_START)
    check("monday-full-body/today", today_title(pg), "Full body")
    train(pg)
    check("monday-full-body/exercises", pg.locator(".exercise").count(), 7)
    check("monday-full-body/set-buttons", pg.locator(".setbtn").count(), 14)
    check("monday-full-body/first", pg.locator(".exercise .sub").first.inner_text(), "Goblet squat")
    check("monday-full-body/chips", chips(pg),
          ["Full body", "Walk", "Full body", "Walk", "Full body", "Walk", "Rest"])
    if SHOTS:
        pg.screenshot(path=os.path.join(SHOTS, "train-full-body.png"), full_page=True)

    pg = open_app(b, "2026-12-07", {**MON_START, "mode": "home"})
    train(pg)
    check("no-gym/first", pg.locator(".exercise .sub").first.inner_text(), "Backpack squat")

    check("tuesday-walk", today_title(open_app(b, "2026-12-08", MON_START)), "Cardio + mobility")
    check("last-restart-day", today_title(open_app(b, "2026-12-18", MON_START)), "Full body")

    pg = open_app(b, "2026-12-21", MON_START)
    check("switch-to-split/today", today_title(pg), "Upper A")
    train(pg)
    check("switch-to-split/chips", chips(pg),
          ["Upper A", "Lower A", "Walk", "Upper B", "Walk", "Lower B", "Rest"])

    pg = open_app(b, "2026-12-07", MON_START)
    pg.click('[data-nav="progress"]')
    has_setting = pg.locator("#restart").count() == 1
    check("off/setting-exists", has_setting, True)
    if has_setting:
        check("off/setting-default", pg.input_value("#restart"), "2")
        if SHOTS:
            pg.locator("#restart").scroll_into_view_if_needed()
            pg.screenshot(path=os.path.join(SHOTS, "setting.png"))
        pg.select_option("#restart", "0")
        pg.click('[data-nav="today"]')
        check("off/today", today_title(pg), "Upper A")
        pg.reload(wait_until="load")
        check("off/after-reload", today_title(pg), "Upper A")

    pg = open_app(b, "2026-12-21", {**MON_START, "restart": 4})
    check("four-weeks/today", today_title(pg), "Full body")
    train(pg)
    check("four-weeks/set-buttons", pg.locator(".setbtn").count(), 20)

    tue = {"start": "2026-12-01"}
    check("tuesday-start/mon-14", today_title(open_app(b, "2026-12-14", tue)), "Full body")
    check("tuesday-start/tue-15", today_title(open_app(b, "2026-12-15", tue)), "Cardio + mobility")
    check("tuesday-start/mon-21", today_title(open_app(b, "2026-12-21", tue)), "Upper A")

    check("before-start", today_title(open_app(b, "2026-12-05", MON_START)), "Cardio + mobility")
    check("default-state", today_title(open_app(b, "2026-12-07")), "Full body")

    b.close()

sw = urllib.request.urlopen(URL.rstrip("/") + "/sw.js").read().decode()
check("cache-name", "nomad-fit-v2" in sw, True)
check("no-console-errors", errors, [])

print(f"\n{len(failures)} failed" if failures else "\nall passed")
sys.exit(1 if failures else 0)
