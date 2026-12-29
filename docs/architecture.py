"""Print the same charts as the app, using only checked-in local assets."""

import shutil
from pathlib import Path
from subprocess import run
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from pypdf import PdfReader

DOCS = Path(__file__).resolve().parent
PUBLIC = DOCS.parent / "public"
PDF = DOCS / "compass-architecture.pdf"


def serve(route):
    path = urlsplit(route.request.url).path.lstrip("/") or "index.html"
    local = (PUBLIC / path).resolve()
    if local.parent == PUBLIC and local.is_file():
        route.fulfill(path=local)
    else:
        route.abort()


def build():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(
            viewport={"width": 1000, "height": 1414}, reduced_motion="reduce"
        )
        page.route("**/*", serve)
        page.goto("https://compass.local/")
        page.emulate_media(media="print")
        page.add_style_tag(path=DOCS / "print.css")
        page.evaluate("""async () => {
            const report=await import('/report.js');
            document.title='Alumnx Compass | Architecture, benchmarks and capacity';
            document.body.innerHTML=await report.printReport();
            document.body.className='book';
            await Promise.all([...document.images].map(i=>i.decode()));
            await document.fonts.ready;
        }""")
        spaces = page.locator(".sheet").evaluate_all("""pages => pages.map(page =>
            page.querySelector('footer').getBoundingClientRect().top -
            page.querySelector('.sheetBody').getBoundingClientRect().bottom)""")
        print("Space before footers", spaces)
        assert min(spaces) >= 8, "Report exceeds the page height"
        page.pdf(
            path=PDF, prefer_css_page_size=True, print_background=True, tagged=True
        )
        browser.close()
    assert len(PdfReader(PDF).pages) == 3
    shutil.copyfile(PDF, PUBLIC / PDF.name)
    run(
        [
            "pdftoppm",
            "-singlefile",
            "-scale-to",
            "1500",
            "-png",
            str(PDF),
            str(PDF.with_suffix("")),
        ],
        check=True,
    )


if __name__ == "__main__":
    build()
