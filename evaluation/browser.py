"""Optional browser acceptance test. Use a local server or the public demo."""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
d = Path(".work/checks")
d.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True)
    p = b.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    p.on("pageerror", lambda error: errors.append(str(error)))
    p.set_default_timeout(34000)
    p.goto(url)
    p.wait_for_selector(".welcome")

    def click(selector):
        p.locator(selector).first.click()

    def shot(name):
        p.wait_for_function("document.fonts.status==='loaded'")
        p.screenshot(path=d / (str(p.viewport_size["width"]) + name + ".png"))
        assert p.evaluate(
            "document.body.scrollWidth<=innerWidth && [...document.querySelectorAll('dialog[open],.reply,.job')].every(e=>e.scrollWidth<=e.clientWidth+1)"
        )

    def send(text):
        count = p.locator(".reply").count()
        p.fill("#q", text)
        p.press("#q", "Enter")
        p.locator(".reply").nth(count).wait_for()
        return p.locator(".reply").last.inner_text()

    assert "26 February" in send("What are the fees and when does the course start?")
    click(".rate button")
    assert "couldn’t" in send("Who founded Google?")
    click('[data-do="sample"]')
    click('[data-do="demo"]')
    p.locator(".job").first.wait_for()
    assert "Saved listings" not in p.locator(".reply").last.inner_text()
    assert p.locator(".job").count() == 4
    for w, h in [(1440, 900), (1024, 768), (768, 960), (390, 844)]:
        p.set_viewport_size({"width": w, "height": h})
        p.locator(".mine").last.evaluate("e=>e.scrollIntoView({block:'start'})")
        shot("jobs")
        click('[data-do="compare"]')
        assert p.locator(".compareRow").count() >= 4
        p.select_option("#simulate", index=1)
        assert "Scenario only" in p.inner_text("#comparison")
        p.check("#strong")
        assert all(
            "Within experience range" in text
            for text in p.locator(".compareRow").all_inner_texts()
        )
        assert (
            p.locator(".compareRow a")
            .first.get_attribute("href")
            .startswith("https://alumnx.com/jobs/")
        )
        shot("compare")
        p.keyboard.press("Escape")
        click('[data-do="profile"]')
        p.wait_for_selector("#years")
        assert p.input_value("#years") == "2"
        shot("profile")
        p.keyboard.press("Escape")
        print("Checked job cards, comparison, profile at", w, flush=True)
    click('[data-do="nextJobs"]')
    assert p.locator(".job").count() > 4
    click('[data-do="profile"]')
    p.fill("#years", "3")
    click("#rematch")
    p.locator(".reply").nth(3).wait_for()
    assert p.locator(".reply").last.locator(".job").count()
    p.reload()
    p.wait_for_selector(".job")
    assert p.locator(".rate [aria-pressed=true]").count() == 1
    p.locator('[data-do="profile"]').last.click()
    assert p.input_value("#years") == "3"
    p.keyboard.press("Escape")
    click("header [data-do=menu]")
    click("nav [data-do=analytics]")
    with p.expect_download() as file:
        click("#export")
    report = json.loads(file.value.path().read_text())
    assert (
        report["turns"] == 4
        and report["human"] == {"Happy": 1}
        and report["portal"] == {"live": 2}
    )
    assert "Google" not in str(report) and "Python" not in str(report)
    for w, h in [(390, 844), (768, 960), (1024, 768), (1440, 900)]:
        p.set_viewport_size({"width": w, "height": h})
        p.locator("#analysis").evaluate("e=>e.scrollTop=0")
        shot("analytics")
    assert not errors, errors
    print("PASS", report)
    b.close()
