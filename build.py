#!/usr/bin/env python3
"""Build the King's Pine Technologies static site.

Assembles src/partials/{base,header,footer}.html with each page in src/pages/
and writes the result to site/, which nginx serves. Header and footer live in
one place only. Run `python3 build.py`, then commit site/ along with src/.
"""
import hashlib
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
OUT = ROOT / "site"
DOMAIN = "https://kingspine.app"


def short_hash(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()[:8]


def parse_page(text: str):
    """Pages start with a block of `key: value` lines, then `---`, then body."""
    head, body = text.split("\n---\n", 1)
    meta = {}
    for line in head.strip().splitlines():
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip()
    return meta, body


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SRC / "static", OUT)

    tokens = {
        "CSS_V": short_hash(OUT / "assets/site.css"),
        "ICON_V": short_hash(OUT / "favicon.svg"),
        "OG_V": short_hash(OUT / "assets/og.png"),
    }
    base = (SRC / "partials/base.html").read_text()
    header = (SRC / "partials/header.html").read_text()
    footer = (SRC / "partials/footer.html").read_text()

    sitemap_urls = []
    for page in sorted((SRC / "pages").glob("*.html")):
        meta, body = parse_page(page.read_text())
        path = meta["path"]
        canonical = DOMAIN + path
        html = base
        for key, value in {
            "TITLE": meta["title"],
            "DESCRIPTION": meta["description"],
            "CANONICAL": canonical,
            "ROBOTS": meta.get("robots", "index, follow"),
            "BODY_CLASS": meta.get("class", ""),
            "HEADER": header,
            "FOOTER": footer,
            "BODY": body,
        }.items():
            html = html.replace("{{" + key + "}}", value)
        for key, value in tokens.items():
            html = html.replace("{{" + key + "}}", value)
        leftover = re.findall(r"\{\{[A-Z_]+\}\}", html)
        if leftover:
            raise SystemExit(f"{page.name}: unreplaced tokens {leftover}")
        if "—" in html or "–" in html:
            raise SystemExit(f"{page.name}: contains an em or en dash")

        if meta.get("out"):
            target = OUT / meta["out"]
        elif path == "/":
            target = OUT / "index.html"
        else:
            target = OUT / path.strip("/") / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html)
        if meta.get("sitemap", "yes") == "yes":
            sitemap_urls.append((canonical, meta.get("priority", "0.5")))

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, priority in sitemap_urls:
        lines.append(f"  <url><loc>{url}</loc><lastmod>2026-11-27</lastmod>"
                     f"<priority>{priority}</priority></url>")
    lines.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(lines) + "\n")
    print(f"Built {len(list(OUT.rglob('*.html')))} pages into {OUT}")


if __name__ == "__main__":
    main()
