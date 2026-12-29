"""Run against a clean local or deployed Compass with Playwright and Chrome."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
out = Path(".work/motion")
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(reduced_motion="no-preference")
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.set_default_timeout(15000)
    page.goto(url)
    page.evaluate("document.fonts.ready")
    sky = page.locator(".sky")
    toggle = page.locator("#motion")

    def sky_states():
        return sky.evaluate("s=>s.getAnimations({subtree:true}).map(a=>a.playState)")

    assert sky_states() == ["running"] * 6
    for width, height in [(1440, 900), (1024, 768), (768, 960), (390, 844), (320, 640)]:
        page.set_viewport_size({"width": width, "height": height})
        sky.evaluate("""s=>s.getAnimations({subtree:true}).forEach(a=>{
            a.pause(); a.currentTime=960;
        })""")
        page.screenshot(path=out / f"{width}.png")
        assert page.evaluate("""() => {
          const header = document.querySelector("header");
          return header.scrollWidth <= innerWidth && document.body.scrollWidth <= innerWidth &&
            [...header.querySelectorAll("button")].every(b=>b.offsetWidth>=44 && b.offsetHeight>=44)
        }"""), width
    page.reload()
    page.evaluate("document.fonts.ready")
    cdp = page.context.new_cdp_session(page)
    cdp.send("Performance.enable")

    def metrics():
        data = cdp.send("Performance.getMetrics")["metrics"]
        return {m["name"]: m["value"] for m in data}

    page.wait_for_timeout(300)
    start = metrics()
    page.wait_for_timeout(2000)
    end = metrics()
    print(
        "2 s, including meteor",
        {
            k: end[k] - start[k]
            for k in ["LayoutCount", "RecalcStyleCount", "ScriptDuration"]
        },
    )
    assert end["LayoutCount"] == start["LayoutCount"]
    assert not page.evaluate(
        "performance.getEntriesByType('resource').some(r=>r.initiatorType==='video' || r.name.endsWith('.mp4'))"
    )
    page.locator('[data-do="menu"]').click()
    assert sky_states() == ["paused"] * 6
    page.locator('#side [data-do="close"]').click()
    assert sky_states() == ["running"] * 6
    page.evaluate("""() => {
        Object.defineProperty(document,'hidden',{configurable:true, value:true});
        document.dispatchEvent(new Event('visibilitychange'))
    }""")
    assert sky_states() == ["paused"] * 6
    page.evaluate("""() => {
        delete document.hidden; document.dispatchEvent(new Event('visibilitychange'))
    }""")
    toggle.click()
    page.reload()
    assert toggle.get_attribute("aria-label") == "Play animations" and not sky_states()
    toggle.click()
    assert sky_states() == ["running"] * 6
    page.emulate_media(reduced_motion="reduce")
    toggle.wait_for(state="hidden")
    assert not page.evaluate("document.getAnimations().length")
    page.emulate_media(reduced_motion="no-preference")
    toggle.wait_for(state="visible")
    page.locator("#theme").click()
    assert not sky_states()
    page.locator("#theme").click()
    page.locator(".quick button").first.click()
    page.locator(".reply.arrive").wait_for()
    assert not sky_states()
    page.locator(".rate button").first.click()
    assert not page.locator(".arrive").count()
    page.locator("#new").click()
    assert sky_states() == ["running"] * 6
    page.add_init_script(
        "Object.defineProperty(navigator.connection,'saveData',{value:true})"
    )
    page.reload()
    assert toggle.is_hidden() and not sky_states()
    assert not errors, errors
    browser.close()
    print("PASS · motion, pause, preferences, disabled states and chat replay")
