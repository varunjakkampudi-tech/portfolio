"""Verify the portfolio's local navigation without a network or web server."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.duplicate_ids = set()
        self.references = []
        self.main_count = 0
        self.main_is_focusable = False
        self.skip_link = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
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


def verify(root):
    pages = {file.resolve(): Page(file) for file in sorted(root.glob("*.html"))}
    errors = []
    checked = 0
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