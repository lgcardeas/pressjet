"""Verify static links, search metadata and benchmark data before deploying."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

site = Path("web").resolve()
public_url = "https://tonysantana1492.github.io/pressjet/"


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()
        self.canonical = []
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.ids, f"Duplicate id {attrs['id']}"
            self.ids.add(attrs["id"])
        self.links.extend(attrs[key] for key in ("href", "src") if key in attrs)
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical.append(attrs["href"])
        if tag == "meta":
            key = attrs.get("property", attrs.get("name"))
            if key and "content" in attrs:
                assert key not in self.meta, f"Duplicate metadata {key}"
                self.meta[key] = attrs["content"]

pages = {}
canonical_urls = set()
for path in site.rglob("*.html"):
    parser = Links()
    parser.feed(path.read_text())
    pages[path] = parser
    url = public_url + path.relative_to(site).as_posix().removesuffix("index.html")
    canonical_urls.add(url)
    assert parser.canonical == [url], path
    assert parser.meta["og:url"] == url, path
    assert parser.meta["description"] and parser.meta["og:title"], path
    image_url = parser.meta["og:image"]
    assert image_url == parser.meta["twitter:image"], path
    assert image_url.startswith(public_url) and (site / image_url.removeprefix(public_url)).is_file(), path

sitemap = ElementTree.parse(site / "sitemap.xml")
entries = sitemap.findall("{*}url/{*}loc")
assert len(entries) == len(canonical_urls), "Sitemap has missing or duplicate URLs"
assert {entry.text for entry in entries} == canonical_urls, "Sitemap URLs must match canonicals"

for path, page in pages.items():
    for link in page.links:
        url = urlsplit(link)
        if url.scheme or url.netloc:
            continue
        target = (path.parent / unquote(url.path)).resolve() if url.path else path
        if target.is_dir():
            target /= "index.html"
        assert target.is_relative_to(site) and target.is_file(), f"{path}: {link}"
        if url.fragment and target in pages:
            assert unquote(url.fragment) in pages[target].ids, f"{path}: {link}"
assert (site / "assets/service-benchmark-summary.csv").read_bytes() == Path("bench/results/competitors-2026-11-29-summary.csv").read_bytes()
print(f"Checked links and metadata for {len(pages)} pages, the sitemap and benchmark CSV.")
