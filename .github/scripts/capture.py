from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

PREVIEWS = Path(__file__).resolve().parents[2] / "static" / "previews"
PROJECTS = (
    ("venus-hot-yoga", "https://venushotyoga.hr/", "venus"),
    ("mobile-blood-clinic", "https://mobilebloodclinic.ie/", "mobile blood clinic"),
)
SIZE = (960, 600)


def capture(browser, url, expected):
    with browser.new_context(
        viewport={"width": 1440, "height": 900},
        device_scale_factor=1,
        locale="en-IE",
        color_scheme="light",
        reduced_motion="reduce",
    ) as context:
        page = context.new_page()
        response = page.goto(url, wait_until="load", timeout=60_000)
        if response is None or not response.ok:
            raise RuntimeError(f"Unsuccessful response from {url}")
        host = urlsplit(url).hostname
        if urlsplit(page.url).hostname not in {host, f"www.{host}"}:
            raise RuntimeError(f"Unexpected redirect from {url}: {page.url}")
        page.locator("body").wait_for(state="visible")
        if host == "venushotyoga.hr":
            reject = page.locator('button[data-consent="denied"]')
            if reject.is_visible():
                reject.click()
                reject.wait_for(state="hidden")
        page.evaluate("document.fonts.ready")
        if expected not in (page.title() + " " + page.locator("body").inner_text()).casefold():
            raise RuntimeError(f"Unexpected page content from {url}")
        screenshot = page.screenshot(animations="disabled", timeout=30_000)
        with Image.open(BytesIO(screenshot)) as image:
            preview = image.convert("RGB").resize(SIZE, Image.Resampling.LANCZOS)
        if max(ImageStat.Stat(preview).stddev) < 10:
            raise RuntimeError(f"Blank or incomplete screenshot from {url}")
        output = BytesIO()
        preview.save(output, format="WEBP", quality=82, method=6)
        return output.getvalue()


def materially_changed(previous, current):
    if not previous.exists():
        return True
    with Image.open(previous) as old, Image.open(BytesIO(current)) as new:
        if old.size != new.size:
            return True
        old_small = old.convert("RGB").resize((240, 150))
        new_small = new.convert("RGB").resize((240, 150))
        difference = ImageChops.difference(old_small, new_small)
        return max(ImageStat.Stat(difference).mean) > 1.0


def main():
    with sync_playwright() as playwright:
        with playwright.chromium.launch() as browser:
            screenshots = {
                name: capture(browser, url, expected)
                for name, url, expected in PROJECTS
            }
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    for name, image in screenshots.items():
        path = PREVIEWS / f"{name}.webp"
        if materially_changed(path, image):
            path.write_bytes(image)
            print(f"Updated {path.name}")
        else:
            print(f"Unchanged {path.name}")


if __name__ == "__main__":
    main()
