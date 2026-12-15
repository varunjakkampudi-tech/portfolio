"""Smoke-test the three static routes under a GitHub Pages-style subpath."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


FILES = (
    "index.html", "case-studies.html", "engineering-brief.html",
    "styles.css", "favicon.svg",
)
ROUTES = ("", "case-studies.html", "engineering-brief.html")
WIDTHS = (320, 390, 1440)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def verify_site(repo, chromium_path):
    with TemporaryDirectory(prefix="portfolio-browser-") as directory:
        subpath = Path(directory) / "portfolio"
        subpath.mkdir()
        for filename in FILES:
            copyfile(repo / filename, subpath / filename)

        handler = partial(QuietHandler, directory=directory)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{server.server_port}"
            origin = urlsplit(base).netloc
            try:
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(executable_path=chromium_path)
                    try:
                        for width in WIDTHS:
                            context = browser.new_context(
                                viewport={"width": width, "height": 900},
                                reduced_motion="reduce",
                                java_script_enabled=False,
                            )
                            context.route(
                                "**/*",
                                lambda route: (
                                    route.continue_()
                                    if urlsplit(route.request.url).netloc == origin
                                    else route.abort()
                                ),
                            )
                            try:
                                page = context.new_page()
                                for name in ROUTES:
                                    url = f"{base}/portfolio/{name}"
                                    response = page.goto(url)
                                    assert response is not None and response.ok, url
                                    assert page.evaluate(
                                        "(url) => [...document.styleSheets].some("
                                        "sheet => sheet.href === url && sheet.cssRules.length > 0)",
                                        f"{base}/portfolio/styles.css",
                                    ), f"{name or 'homepage'}: shared stylesheet not applied"
                                    assert page.evaluate(
                                        "matchMedia('(prefers-reduced-motion: reduce)').matches"
                                    )
                                    assert page.evaluate(
                                        "document.documentElement.scrollWidth"
                                    ) <= width, f"{name or 'homepage'} overflows at {width}px"
                                    assert page.evaluate(
                                        """() => document.getAnimations().every(
                                            animation => animation.playState !== 'running'
                                        )"""
                                    ), f"{name or 'homepage'} animates under reduced motion"

                                    skip = page.get_by_role("link", name="Skip to content")
                                    page.keyboard.press("Tab")
                                    expect(skip).to_be_focused()
                                    expect(skip).to_be_in_viewport()
                                    page.keyboard.press("Enter")
                                    expect(page.locator("main#main")).to_be_focused()
                                    assert urlsplit(page.url).fragment == "main"
                                    assert urlsplit(page.url).path == f"/portfolio/{name}"
                                    page.keyboard.press("Tab")
                                    assert page.evaluate(
                                        "document.querySelector('main#main').contains("
                                        "document.activeElement)"
                                    ), f"{name or 'homepage'} did not skip header navigation"
                                    if width in WIDTHS[:2]:
                                        # Exercise large browser text preferences on narrow screens.
                                        for size in (48, 64):
                                            page.evaluate(
                                                "(size) => document.documentElement.style.fontSize = size + 'px'",
                                                size,
                                            )
                                            try:
                                                assert page.evaluate(
                                                    "getComputedStyle(document.documentElement).fontSize"
                                                ) == f"{size}px"
                                                for extra_spacing in (False, True):
                                                    override = None
                                                    if extra_spacing:
                                                        override = page.evaluate_handle(
                                                            "(css) => { const style = document.createElement('style'); "
                                                            "style.textContent = css; return document.head.appendChild(style); }",
                                                            (
                                                            "* { letter-spacing: .12em !important; "
                                                            "word-spacing: .16em !important; }"
                                                            ),
                                                        )
                                                    try:
                                                        layout = page.evaluate("""() => ({
                                                            width: document.documentElement.scrollWidth,
                                                            outside: [...document.querySelectorAll('body *')]
                                                                .map(el => [el.tagName, String(el.className),
                                                                    Math.ceil(el.getBoundingClientRect().right)])
                                                                .filter(([, , right]) => right > innerWidth)
                                                                .slice(0, 12)
                                                        })""")
                                                        assert layout["width"] <= width, (
                                                            f"{name or 'homepage'} overflows with {size}px text at "
                                                            f"{width}px (extra spacing: {extra_spacing}): {layout}"
                                                        )
                                                    finally:
                                                        if override:
                                                            override.evaluate("node => node.remove()")
                                            finally:
                                                page.evaluate("document.documentElement.style.removeProperty('font-size')")
                                print(f"{width}px: three routes styled, no overflow, keyboard skip works")

                                if width == WIDTHS[-1]:
                                    verify_print(page)
                            finally:
                                context.close()
                    finally:
                        browser.close()
            finally:
                server.shutdown()
                thread.join()


def verify_print(page):
    page.emulate_media(media="print")
    expect(page.locator(".site-header")).to_be_hidden()
    expect(page.locator(".footer")).to_be_hidden()
    expect(page.locator(".brief-print-hint")).to_be_hidden()
    expect(page.locator("main h1")).to_be_visible()
    cards = page.locator(".brief-project")
    expect(cards).to_have_count(3)
    for card in cards.all():
        expect(card).to_be_visible()
    assert page.pdf(format="A4").startswith(b"%PDF-")
    print("Engineering brief: A4 PDF generated; all three cards remain visible in print media")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path.cwd())
    parser.add_argument("--chromium", help="use an existing Chromium executable")
    args = parser.parse_args()
    verify_site(args.root.resolve(), args.chromium)
