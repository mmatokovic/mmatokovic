import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.anchors = []
        self.anchor = None
        self.ids = set()
        self.canonicals = []
        self.previews = {}
        self.technology = {}
        self.language_links = []
        self.lang = None
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "a":
            self.anchor = {"attributes": attrs, "icons": []}
            self.anchors.append(self.anchor)
        if tag == "svg" and self.anchor is not None and "i-external" in attrs.get("class", "").split():
            self.anchor["icons"].append(attrs)
        if tag == "a" and attrs.get("hreflang"):
            self.language_links.append(attrs)
        if tag == "html":
            self.lang = attrs.get("lang")
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs.get("href"))
        if tag == "img" and attrs.get("src", "").startswith("/technologies/"):
            self.technology[attrs["src"]] = attrs.get("alt")
        if tag == "img" and attrs.get("src", "").startswith("/previews/"):
            self.previews[attrs["src"]] = attrs
        for key in ("href", "src"):
            if key in attrs:
                self.links.append(attrs[key])

    def handle_endtag(self, tag):
        if tag == "a":
            self.anchor = None


def check_page(root, relative, language, translation):
    file = root / relative / "index.html"
    page = Page(file)
    assert page.lang == language
    assert page.canonicals == [f"https://mmatokovic.dev/{relative}"]
    assert translation in page.links
    assert any(
        link.get("href") == translation
        and link.get("title")
        and link.get("lang") == link.get("hreflang")
        for link in page.language_links
    )
    assert "mailto:me@mmatokovic.dev" in page.links
    assert {"main", "title", "services", "skills", "projects", "contact"} <= page.ids
    assert "https://github.com/mmatokovic" in page.links
    assert "https://github.com/mmatokovic/pantrio" in page.links
    assert "https://github.com/mmatokovic/sleeve" in page.links
    assert "https://mobilebloodclinic.ie/" in page.links
    groups = json.loads(Path("data/technologies.json").read_text())["groups"]
    expected = {
        f"/technologies/{icon['slug']}.svg": icon["name"]
        for group in groups for icon in group["icons"]
    }
    assert page.technology == expected
    assert set(page.previews) == {
        "/previews/venus-hot-yoga.webp",
        "/previews/mobile-blood-clinic.webp",
    }
    for preview, attrs in page.previews.items():
        assert attrs["width"] == "960" and attrs["height"] == "600"
        assert attrs["loading"] == "lazy" and "alt" in attrs
        data = (root / preview.lstrip("/")).read_bytes()
        assert data[:4] == b"RIFF" and data[8:12] == b"WEBP"
        assert 1024 < len(data) < 250_000
    assert not {"https://thestination.com/", "https://github.com/mmatokovic/thestination", "https://github.com/mmatokovic/neving"} & set(page.links)
    html = file.read_text(encoding="utf-8")
    assert "Ⰿ" not in html and "↗" not in html
    assert "Pantrio" in html and "Sleeve" in html
    assert not any(name in html for name in ("Misli", "BookDrop", "misli.mmatokovic.dev", "github.com/mmatokovic/book-drop", "github.com/mmatokovic/pantrio-mobile"))
    for anchor in page.anchors:
        attrs = anchor["attributes"]
        url = urlsplit(attrs.get("href", ""))
        external = url.scheme in ("http", "https") and url.netloc != "mmatokovic.dev"
        if external:
            assert attrs.get("target") == "_blank", attrs
        if attrs.get("target") == "_blank":
            assert {"noopener", "noreferrer"} <= set(attrs.get("rel", "").split()), attrs
            assert len(anchor["icons"]) == 1, attrs
            icon = anchor["icons"][0]
            assert icon.get("width") == icon.get("height") == "14", icon
            assert icon.get("aria-hidden") == "true", icon
        else:
            assert not anchor["icons"], attrs
    for link in page.links:
        url = urlsplit(link)
        if not url.scheme and url.path.startswith("/"):
            target = root / url.path.lstrip("/")
            assert target.is_file() or (target / "index.html").is_file(), link


if __name__ == "__main__":
    root = Path("public")
    check_page(root, "", "hr-HR", "/en/")
    check_page(root, "en/", "en-US", "/")
    assert not (root / "objave").exists()
    assert not (root / "en/posts").exists()
    assert not (root / "_redirects").exists()
    assert "X-Robots-Tag: noindex" in (root / "_headers").read_text()
    print("Both portfolio languages, links, assets and isolation verified.")
