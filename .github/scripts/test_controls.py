"""Browser regression checks for portfolio controls and project previews."""
from pathlib import Path
from subprocess import Popen
from time import sleep
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright


BASE_URL = "http://127.0.0.1:8080/"


def wait_for_server():
    for _ in range(50):
        try:
            with urlopen(BASE_URL, timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            sleep(0.1)
    raise RuntimeError("The portfolio server did not start")


def verify_controls(browser, motion):
    with browser.new_context(color_scheme="light", reduced_motion=motion) as context:
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(BASE_URL)
        toggle = page.locator("[data-theme-toggle]")
        moon = toggle.locator('[data-theme-icon="moon"]')
        sun = toggle.locator('[data-theme-icon="sun"]')
        language = page.locator("[data-language-switch]")
        expect(toggle).to_have_attribute("aria-pressed", "false")
        expect(moon).to_have_css("opacity", "1")
        expect(sun).to_have_css("opacity", "0")

        durations = moon.evaluate(
            "(element) => getComputedStyle(element).transitionDuration"
        ).split(",")
        animated = any(float(duration.strip().removesuffix("s")) > 0 for duration in durations)
        assert animated == (motion == "no-preference"), durations

        original_size = toggle.bounding_box()
        toggle.focus()
        page.keyboard.press("Space")
        expect(toggle).to_have_attribute("aria-pressed", "true")
        expect(moon).to_have_css("opacity", "0")
        expect(sun).to_have_css("opacity", "1")
        assert page.evaluate("localStorage.getItem('theme')") == "dark"
        dark_size = toggle.bounding_box()
        assert (original_size["width"], original_size["height"]) == (
            dark_size["width"], dark_size["height"]
        )

        language.hover()
        icon = language.locator("svg")
        if motion == "reduce":
            expect(icon).to_have_css("transform", "none")
        else:
            expect(icon).not_to_have_css("transform", "none")

        language.click()
        expect(page).to_have_url(BASE_URL + "en/")
        expect(toggle).to_have_attribute("aria-pressed", "true")
        expect(sun).to_have_css("opacity", "1")
        toggle.click()
        expect(toggle).to_have_attribute("aria-pressed", "false")
        expect(moon).to_have_css("opacity", "1")
        assert page.evaluate("localStorage.getItem('theme')") == "light"
        assert not errors, errors


def verify_external_links(browser, viewport, color_scheme):
    mobile = viewport["width"] < 640
    with browser.new_context(viewport=viewport, color_scheme=color_scheme, is_mobile=mobile,
                             has_touch=mobile, device_scale_factor=2.5 if mobile else 1) as context:
        page = context.new_page()
        for path in ("", "en/"):
            page.goto(BASE_URL + path)
            badges = page.locator("article > a > span:has(svg.i-external)")
            assert badges.count() > 0
            for badge in badges.all():
                expect(badge).to_be_visible()
                expect(badge).to_have_attribute("aria-hidden", "true")
                box = badge.bounding_box()
                icon = badge.locator("svg").bounding_box()
                assert box["width"] == box["height"] == 24, box
                assert icon["width"] == icon["height"] == 14, icon
                assert abs(icon["x"] + icon["width"] / 2 - box["x"] - box["width"] / 2) <= 0.5
                assert abs(icon["y"] + icon["height"] / 2 - box["y"] - box["height"] / 2) <= 0.5
            inline_links = page.locator("a:has(> svg.i-external):has(> span.sr-only)")
            assert inline_links.count() > 0
            for link in inline_links.all():
                assert link.evaluate("""(element) => {
                    const icon = element.querySelector("svg.i-external");
                    const label = element.lastElementChild;
                    return label.matches("span.sr-only") && icon.nextSibling === label &&
                        element.lastChild === label;
                }"""), link.evaluate("(element) => element.outerHTML")


if __name__ == "__main__":
    with Popen(["python3", str(Path(__file__).with_name("serve.py"))]) as server:
        try:
            wait_for_server()
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                try:
                    for motion in ("no-preference", "reduce"):
                        verify_controls(browser, motion)
                        print(f"Header controls passed: {motion}")
                    for viewport in ({"width": 390, "height": 844}, {"width": 1280, "height": 800}):
                        for color_scheme in ("light", "dark"):
                            verify_external_links(browser, viewport, color_scheme)
                            print(f"External link layout passed: {viewport}, {color_scheme}")
                finally:
                    browser.close()
        finally:
            server.terminate()
