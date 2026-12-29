"""Chrome smoke tests for the public report, filters, calculator and private chat metrics."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

url = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
out = Path(".work/insights")
out.mkdir(parents=True, exist_ok=True)


def check_viewport(browser, w, h):
    page = browser.new_page(viewport={"width": w, "height": h}, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_default_timeout(15000)

    def shot(name, anchor=None):
        page.evaluate("document.fonts.ready")
        if anchor:
            page.locator(anchor).first.evaluate("e=>e.scrollIntoView({block:'start'})")
        bad = page.evaluate("""()=>[...document.querySelectorAll(
          '#analysis, .reportBody, .reportBody article, .flowNode, .cardHead, .subNav, .measure, .auditRows>div, .insights a, .insights select, .insights button, .insights summary'
        )].filter(e=>e.offsetWidth && (e.scrollWidth>e.clientWidth+2 ||
          (e.matches('a,select,button,summary')&&(e.offsetHeight<44||e.offsetWidth<44)))).map(e=>[e.className,e.textContent.slice(0,24),e.offsetHeight,e.scrollWidth,e.clientWidth])""")
        assert not bad, (w, name, bad)
        assert page.evaluate("document.body.scrollWidth<=innerWidth")
        page.screenshot(path=out / f"{w}-{name}.png")

    page.goto(url + "/#benchmarks")
    page.wait_for_selector(".lift")
    assert "23 / 32" in page.inner_text(".lift")
    assert "26 / 26" in page.inner_text(".quality")
    shot("benchmarks")
    page.select_option("#cohort", "holdout")
    assert "7 / 16" in page.inner_text(".lift")
    page.select_option("#criterion", "1")
    assert page.locator(".profileRow").count() == 4
    assert "3 → 1" in page.locator(".profileRow").nth(2).inner_text()
    page.select_option("#cohort", "development")
    assert "16 / 16" in page.inner_text(".lift")
    shot("speed", ".benchPair")
    page.select_option("#timing", "server")
    assert "excludes" in page.inner_text(".speed")
    page.click(".audit summary")
    assert page.locator(".auditRows>div").count() == 36
    shot("audit", ".audit")
    page.click(".audit summary")
    assert "1,092" in page.inner_text(".calculator")
    shot("cost", ".costGrid")
    page.press("#turns", "End")
    assert "327 chats" in page.inner_text(".calculator")
    page.press("#turns", "Home")
    assert "3,277 chats" in page.inner_text(".calculator")
    page.click(".subNav [data-do=architecture]")
    page.wait_for_selector(".lanes")
    assert page.locator(".flowNode").count() == 9
    shot("architecture")
    if w == 1440:
        with page.expect_download() as pdf:
            page.click(".downloadPdf")
        assert (
            pdf.value.path().read_bytes()
            == Path("docs/compass-architecture.pdf").read_bytes()
        )
    page.reload()
    page.wait_for_selector(".lanes")
    page.click("#theme")
    page.click(".subNav [data-do=benchmarks]")
    page.wait_for_selector(".lift")
    shot("light")
    page.click(".subNav [data-do=personal]")
    page.wait_for_selector("#reportBody .empty")
    page.click(".empty [data-do=chats]")
    page.fill("#q", "Who founded Alumnx?")
    page.press("#q", "Enter")
    page.wait_for_selector(".reply")
    page.click("nav [data-do=analytics]")
    page.wait_for_selector(".timeline")
    assert page.locator(".stats").count() == 1
    assert "tokens" in page.inner_text(".readTime")
    shot("personal")
    assert not errors, errors
    print(w, "passed", flush=True)
    page.close()


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    for w, h in [(1440, 900), (1024, 768), (768, 960), (390, 844)]:
        check_viewport(browser, w, h)
    browser.close()
