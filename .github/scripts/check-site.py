"""Verify the portfolio's local navigation without a network or web server."""
import argparse
import struct
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.open_graph = {}
        self.canonicals = []
        self.duplicate_ids = set()
        self.references = []
        self.main_count = 0
        self.main_is_focusable = False
        self.skip_link = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        prop = attrs.get("property") or ""
        if tag == "meta" and prop.startswith("og:"):
            self.open_graph.setdefault(prop, []).append(attrs.get("content"))
        if tag == "link" and "canonical" in (attrs.get("rel") or "").split():
            self.canonicals.append(attrs.get("href"))
        element_id = attrs.get("id")
        if element_id:
            if element_id in self.ids:
                self.duplicate_ids.add(element_id)
            self.ids.add(element_id)
        if tag == "main":
            self.main_count += 1
            self.main_is_focusable = element_id == "main" and attrs.get("tabindex") == "-1"
        if tag == "a" and attrs.get("href") == "#main":
            self.skip_link |= "skip" in (attrs.get("class") or "").split()
        for attr in ("href", "src"):
            if attrs.get(attr):
                self.references.append(attrs[attr])


def verify_home_share(root, page):
    site = "https://varunjakkampudi-tech.github.io/portfolio/"
    image_path = "docs/portfolio-preview.png"
    expected = {"og:type": "website", "og:url": site, "og:image": site + image_path}
    errors = []
    if page.canonicals != [site]:
        errors.append("index.html: expected a single canonical GitHub Pages URL")
    for prop in ("og:title", "og:description", "og:image:alt"):
        values = page.open_graph.get(prop, [])
        if len(values) != 1 or not (values[0] or "").strip():
            errors.append(f"index.html: expected one nonempty {prop}")
    header = b""
    try:
        with (root / image_path).open("rb") as image:
            header = image.read(24)
    except OSError:
        pass
    if len(header) != 24 or header[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR":
        errors.append("index.html: shared preview must point to the tracked PNG")
    else:
        width, height = struct.unpack(">II", header[16:24])
        expected.update({"og:image:width": str(width), "og:image:height": str(height)})
    for prop, value in expected.items():
        if page.open_graph.get(prop) != [value]:
            errors.append(f"index.html: {prop} must match the published site or image")
    return errors


def verify(root):
    pages = {file.resolve(): Page(file) for file in sorted(root.glob("*.html"))}
    errors = []
    checked = 0
    home = pages.get(root / "index.html")
    if home:
        errors.extend(verify_home_share(root, home))
    for name in ("index.html", "case-studies.html"):
        if root / name not in pages:
            errors.append(f"{name}: required HTML page missing")
    for file, page in pages.items():
        if page.duplicate_ids:
            errors.append(f"{file.name}: duplicate IDs {', '.join(sorted(page.duplicate_ids))}")
        if not (page.main_count == 1 and page.main_is_focusable and page.skip_link):
            errors.append(f"{file.name}: expected a working skip link and one focusable main")
        for ref in page.references:
            url = urlsplit(ref)
            if url.scheme or url.netloc:
                continue
            target_path = unquote(url.path)
            if target_path.startswith("/"):
                errors.append(f"{file.name}: root-relative reference breaks subpath hosting: {ref}")
                continue
            target = (file.parent / target_path).resolve() if target_path else file
            if not target.is_relative_to(root):
                errors.append(f"{file.name}: reference outside the site root: {ref}")
                continue
            if target.is_dir():
                target /= "index.html"
            checked += 1
            if not target.is_file():
                errors.append(f"{file.name}: missing local target: {ref}")
            elif target in pages and url.fragment and unquote(url.fragment) not in pages[target].ids:
                errors.append(f"{file.name}: missing local fragment: {ref}")
    return errors, len(pages), checked


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path.cwd())
    args = parser.parse_args()
    errors, pages, refs = verify(args.root.resolve())
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Checked {pages} HTML pages and {refs} local references.")