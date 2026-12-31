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
        self.meta = {}
        self.alternates = {}
        self.schemas = []
        self.schema_text = None
        self.headings = []
        self.favicons = []
        self.stylesheets = []
        self.theme_icons = set()
        self.theme_toggles = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "a":
            self.anchor = {"attributes": attrs, "icons": []}
            self.anchors.append(self.anchor)
        if tag == "svg" and self.anchor is not None and "i-external" in attrs.get("class", "").split():
            self.anchor["icons"].append(attrs)
        if tag == "link" and attrs.get("rel") == "stylesheet":
            self.stylesheets.append(attrs.get("href"))
        if "data-theme-icon" in attrs:
            self.theme_icons.add(attrs["data-theme-icon"])
        if tag == "button" and "data-theme-toggle" in attrs:
            self.theme_toggles.append(attrs)
        if tag == "a" and attrs.get("hreflang"):
            self.language_links.append(attrs)
        if tag == "html":
            self.lang = attrs.get("lang")
        if "id" in attrs:
            assert attrs["id"] not in self.ids, attrs["id"]
            self.ids.add(attrs["id"])
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append(int(tag[1]))
        if tag == "meta":
            self.meta[attrs.get("name") or attrs.get("property")] = attrs.get("content")
        if tag == "link" and attrs.get("hreflang"):
            self.alternates[attrs["hreflang"]] = attrs.get("href")
        if tag == "link" and attrs.get("rel") == "icon":
            self.favicons.append(attrs.get("href"))
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self.schema_text = []
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs.get("href"))
        if tag == "img" and attrs.get("src", "").startswith("/technologies/"):
            self.technology[attrs["src"]] = attrs.get("alt")
        if tag == "img":
            assert "alt" in attrs, attrs
            if attrs.get("src", "").startswith("/previews/"):
                variants = [item.strip().split() for item in attrs["srcset"].split(",")]
                self.previews[variants[-1][0]] = attrs
                self.links.extend(url for url, _ in variants)
        for key in ("href", "src"):
            if key in attrs:
                self.links.append(attrs[key])

    def handle_data(self, data):
        if self.schema_text is not None:
            self.schema_text.append(data)

    def handle_endtag(self, tag):
        if tag == "a":
            self.anchor = None
        if tag == "script" and self.schema_text is not None:
            self.schemas.append(json.loads("".join(self.schema_text)))
            self.schema_text = None


def check_page(root, relative, language, translation):
    file = root / relative / "index.html"
    page = Page(file)
    assert page.lang == language
    canonical = f"https://mmatokovic.dev/{relative}"
    assert page.canonicals == [canonical]
    assert page.headings and page.headings[0] == 1
    assert page.headings.count(1) == 1
    assert all(next_level <= level + 1 for level, next_level in zip(page.headings, page.headings[1:])), page.headings
    assert page.theme_icons == {"moon", "sun"}
    assert len(page.theme_toggles) == 1
    assert page.theme_toggles[0]["aria-pressed"] == "false"
    assert len(page.stylesheets) == 1
    css = (root / page.stylesheets[0].lstrip("/")).read_text()
    assert "@view-transition" in css
    assert "navigation:auto" in "".join(css.split())
    assert "prefers-reduced-motion" in css
    assert page.meta["robots"] == "noindex"
    assert page.meta["description"]
    assert page.meta["og:url"] == canonical
    assert page.meta["og:image"] == "https://mmatokovic.dev/social/portfolio.png"
    assert page.meta["twitter:image"] == page.meta["og:image"]
    assert page.meta["twitter:card"] == "summary_large_image"
    assert page.favicons == ["/favicon.svg"]
    assert page.alternates == {
        "hr-HR": "https://mmatokovic.dev/",
        "en-US": "https://mmatokovic.dev/en/",
        "x-default": "https://mmatokovic.dev/",
    }
    assert len(page.schemas) == 1
    schema = page.schemas[0]
    assert schema["@context"] == "https://schema.org"
    graph = {node["@type"]: node for node in schema["@graph"]}
    assert set(graph) == {"Person", "WebSite", "ProfilePage"}
    person, website, profile = (graph[key] for key in ("Person", "WebSite", "ProfilePage"))
    assert person["@id"] == "https://mmatokovic.dev/#person"
    assert person["name"] == "Mislav Matoković"
    assert person["jobTitle"] and person["knowsAbout"]
    assert person["sameAs"] == ["https://github.com/mmatokovic"]
    assert website["@id"] == "https://mmatokovic.dev/#website"
    assert set(website["inLanguage"]) == {"hr-HR", "en-US"}
    assert website["publisher"] == {"@id": person["@id"]}
    assert profile["mainEntity"] == {"@id": person["@id"]}
    assert profile["isPartOf"] == {"@id": website["@id"]}
    assert profile["url"] == canonical and profile["inLanguage"] == language
    assert translation in page.links
    assert any(
        link.get("href") == translation
        and "data-language-switch" in link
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
        assert attrs["decoding"] == "async" and attrs["sizes"]
        variants = [item.strip().split() for item in attrs["srcset"].split(",")]
        assert [width for _, width in variants] == ["480w", "768w", "960w"]
        assert attrs["src"] == variants[0][0]
        original_data = (root / preview.lstrip("/")).read_bytes()
        for url, width in variants:
            data = (root / url.lstrip("/")).read_bytes()
            assert data[:4] == b"RIFF" and data[8:12] == b"WEBP"
            assert 1024 < len(data) < 250_000
            if width == "480w":
                assert len(data) < len(original_data), url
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
    headers = (root / "_headers").read_text()
    for header in (
        "X-Robots-Tag: noindex",
        "Cross-Origin-Opener-Policy: same-origin",
        "Strict-Transport-Security: max-age=31536000",
        "require-trusted-types-for 'script'",
        "frame-ancestors 'none'",
        "Cache-Control: public, max-age=31536000, immutable",
    ):
        assert header in headers, header
    assert (root / "favicon.svg").is_file()
    image = (root / "social/portfolio.png").read_bytes()
    assert image[:8] == b"\x89PNG\r\n\x1a\n"
    assert int.from_bytes(image[16:20], "big") == 1200
    assert int.from_bytes(image[20:24], "big") == 630
    print("Both portfolio languages, links, assets and isolation verified.")
