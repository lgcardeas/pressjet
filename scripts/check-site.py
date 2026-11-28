"""Verify static links and published benchmark data before deploying to Pages."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

site = Path("web").resolve()
class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.ids, f"Duplicate id {attrs['id']}"
            self.ids.add(attrs["id"])
        self.links.extend(attrs[key] for key in ("href", "src") if key in attrs)

pages = {}
for path in site.rglob("*.html"):
    parser = Links()
    parser.feed(path.read_text())
    pages[path] = parser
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
assert (site / "assets/native-html-rows-summary.csv").read_bytes() == Path("bench/results/native-html-rows-summary.csv").read_bytes()
print(f"Checked links for {len(pages)} static pages and the benchmark CSV.")
