"""Exercise the opening screen, program tools and local application tracker."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
out = Path(".work/workspace")
out.mkdir(parents=True, exist_ok=True)
sizes = [(1440, 900), (1024, 768), (768, 960), (390, 844)]
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    p = browser.new_page(
        permissions=["clipboard-read", "clipboard-write"], color_scheme="light"
    )
    p.set_default_timeout(15000)
    errors = []
    p.on("pageerror", lambda exc: errors.append(str(exc)))
    p.goto(url)
    p.wait_for_selector(".welcome")

    def click(q):
        p.locator(q).first.click()

    def shot(name):
        p.evaluate("document.fonts.ready")
        p.screenshot(path=out / f"{p.viewport_size['width']}-{name}.png")
        result = p.evaluate(
            """()=>[...document.querySelectorAll('button,a,select,.savedRole,.home,.job')].filter(el=>el.clientHeight>0 && (el.scrollWidth>el.clientWidth+2||el.offsetHeight<44||el.offsetWidth<44)).map(el=>[el.className,el.textContent.slice(0,28),el.scrollWidth,el.clientWidth,el.offsetHeight])"""
        )
        assert not result, (name, result)
        assert p.evaluate("document.body.scrollWidth<=innerWidth")

    assert p.locator("html").get_attribute("data-theme") == "dark"
    for width, height in sizes:
        p.set_viewport_size({"width": width, "height": height})
        shot("home")
    click(".quick button:nth-child(3)")
    with p.expect_download() as data:
        click("[data-do=calendar]")
    content = data.value.path().read_text()
    assert (
        content.count("BEGIN:VEVENT") == 2
        and "COUNT=30" in content
        and "COUNT=6" in content
    )
    click("#new")
    click(".quick button")
    click(".suggest button")
    p.wait_for_selector(".plans")
    shot("plans")
    click(".plans button:last-child")
    p.wait_for_selector(".reply:nth-of-type(3)")
    assert "21,186" in p.locator(".reply").last.inner_text()
    click("#new")
    p.set_viewport_size({"width": 1440, "height": 900})
    click("header [data-do=menu]")
    shot("history")
    p.fill("#filter", "compare")
    assert p.locator(".entry").count() == 1
    click(".entry")
    click("#new")
    click("[data-do=sample]")
    p.wait_for_selector(".job", timeout=30000)
    p.locator(".job .bookmark").nth(0).click()
    p.locator(".job .bookmark").nth(1).click()
    assert p.inner_text("#savedCount") == "2"
    click("nav [data-do=saved]")
    assert p.locator(".savedRole").count() == 2
    p.select_option('[data-stage="0"]', label="Applied")
    click("[data-do=copyList]")
    assert "https://alumnx.com/jobs/" in p.evaluate("navigator.clipboard.readText()")
    p.reload()
    click("nav [data-do=saved]")
    assert p.input_value('[data-stage="0"]') == "Applied"
    for width, height in sizes:
        p.set_viewport_size({"width": width, "height": height})
        shot("saved")
    p.select_option("#stageFilter", label="Applied")
    assert p.locator(".savedRole").count() == 1
    p.select_option("#stageFilter", label="All")
    click(".jumpInsights")
    click(".gaps [data-do=study]")
    p.locator(".reply").filter(has_text="Accelerator week").last.wait_for()
    click("nav [data-do=saved]")
    click(".savedRole .bookmark")
    assert p.locator(".savedRole").count() == 1
    click("[data-do=source]")
    click("#theme")
    click("#new")
    p.reload()
    assert p.locator("html").get_attribute("data-theme") == "light"
    shot("light")
    click("#theme")
    click("header [data-do=menu]")
    click(".entry")
    click("[data-do=more]")
    click("[data-do=delete]")
    click("[data-do=confirm]")
    click("nav [data-do=saved]")
    assert p.locator("#saved .empty").count() == 1
    click("#new")
    p.evaluate("""async () => {
         const blob=await (await fetch('/sample.pdf')).blob();
         const transfer=new DataTransfer();
         transfer.items.add(new File([blob],"fictional.pdf",{type:"application/pdf"}));
         document.dispatchEvent(new DragEvent("drop",{dataTransfer:transfer,bubbles:true,cancelable:true}));
    }""")
    click("#attachNow")
    p.wait_for_selector(".job", timeout=30000)
    assert not errors, errors
    print(
        "PASS · layout, calendar, prices, history, saving, filtering, notes, links, persistence and deletion"
    )
    browser.close()
