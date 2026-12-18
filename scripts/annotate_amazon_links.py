#!/usr/bin/env python3
"""Add data-section and data-label to Amazon links that would otherwise
report section "unknown" in assets/track.js.

data-section comes from the nearest previous h1–h3, then the page slug.
data-label is the visible link text. Idempotent. Skips redirect stubs.
"""
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_PREFIXES = ("app/", "extension/", "node_modules/", "images/", "_to_delete/", "dist/")
BLOCK_RE = re.compile(r"<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>", re.I | re.S)
TOKEN_RE = re.compile(
    r"<h([1-3])\b[^>]*>(.*?)</h\1>|<a\b([^>]*?)>(.*?)</a>",
    re.I | re.S,
)
TAG_RE = re.compile(r"<[^>]+>")
AMAZON_RE = re.compile(r"https?://(?:www\.)?(?:amazon\.com|amzn\.to)/", re.I)


def slugify(text):
    cleaned = re.sub(r"<[^>]+>", " ", text or "")
    cleaned = html.unescape(cleaned).lower()
    cleaned = re.sub(r"[^a-z0-9]+", "-", cleaned).strip("-")
    return cleaned[:60]


def visible_text(fragment):
    text = TAG_RE.sub(" ", fragment or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:120]


def has_attr(attrs, name):
    return re.search(rf"\b{name}\s*=", attrs, re.I) is not None


def annotate_html(source, default_section):
    blocks = []

    def hold(match):
        blocks.append(match.group(0))
        return f"%%BDOBLOCK{len(blocks) - 1}%%"

    masked = BLOCK_RE.sub(hold, source)
    section = default_section
    updated = 0

    def repl(match):
        nonlocal section, updated
        if match.group(1):
            heading = slugify(match.group(2))
            if heading:
                section = heading
            return match.group(0)
        attrs = match.group(3)
        inner = match.group(4)
        href_match = re.search(r"""href\s*=\s*['"]([^'"]+)['"]""", attrs, re.I)
        if not href_match or not AMAZON_RE.search(html.unescape(href_match.group(1))):
            return match.group(0)
        extra = ""
        if not has_attr(attrs, "data-section"):
            extra += f' data-section="{html.escape(section or default_section, quote=True)}"'
        if not has_attr(attrs, "data-label"):
            label = visible_text(inner) or "Amazon listing"
            extra += f' data-label="{html.escape(label, quote=True)}"'
        if not extra:
            return match.group(0)
        updated += 1
        return f"<a{attrs}{extra}>{inner}</a>"

    annotated = TOKEN_RE.sub(repl, masked)

    def restore(match):
        return blocks[int(match.group(1))]

    return re.sub(r"%%BDOBLOCK(\d+)%%", restore, annotated), updated


def should_skip(rel):
    if rel.startswith(SKIP_PREFIXES):
        return True
    if "/node_modules/" in rel:
        return True
    return False


def main():
    files = 0
    links = 0
    for path in sorted(ROOT.rglob("*.html")):
        rel = path.relative_to(ROOT).as_posix()
        if should_skip(rel):
            continue
        source = path.read_text(encoding="utf-8", errors="ignore")
        if 'http-equiv="refresh"' in source:
            continue
        default = "home" if path.name == "index.html" else slugify(path.stem)
        updated, count = annotate_html(source, default or "guide")
        if count and updated != source:
            path.write_text(updated, encoding="utf-8")
            files += 1
            links += count
    print(f"annotated amazon links: {links} across {files} files")


if __name__ == "__main__":
    main()
