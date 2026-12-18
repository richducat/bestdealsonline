#!/usr/bin/env python3
"""Rewrite every redirect stub (root *.html containing http-equiv="refresh") into a
minimal, fast redirect page.

Why: GitHub Pages cannot send HTTP 301s, so the retired doorway URLs are
served as HTML stubs. Older stubs loaded fonts, CSS, gtag.js and track.js
before the hop, and a later version still fired GA4 (G-6GD5DK8067) on the
dead URL. Those hits polluted landing-page reports. Stubs now redirect only.

Design of the stub:
- <meta http-equiv="refresh" content="0;url=..."> + rel=canonical: works with
  JS off. Google treats an instant meta refresh as a permanent redirect.
- noindex so the "Moved" URL is not a landing page.
- location.replace() immediately, carrying query string and hash. No GA4,
  no fonts, no CSS, no track.js.

Idempotent. Run from the repo root: python3 scripts/rewrite_redirect_stubs.py
"""
import glob
import html
import re
import sys

BASE = "https://bestdealsonline.us"

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Moved: {title}</title>
<link rel="canonical" href="{canon}">
<meta name="robots" content="noindex, follow">
<meta http-equiv="refresh" content="0;url={target}">
<script>
(function(){{
  var target='{target}';
  try {{ location.replace(target+(location.search||'')+(location.hash||'')); }}
  catch (e) {{ location.href=target; }}
}})();
</script>
</head>
<body>
<p>This guide moved to <a href="{target}">{base}{target}</a>.</p>
</body>
</html>
"""

REFRESH_RE = re.compile(r'content="0;url=([^"]+)"')


def read(path):
    return open(path, encoding="utf-8", errors="ignore").read()


def main():
    stubs = []
    for f in sorted(glob.glob("*.html")):
        src = read(f)
        if 'http-equiv="refresh"' not in src:
            continue
        m = REFRESH_RE.search(src)
        if not m:
            print("SKIP (no refresh target):", f)
            continue
        target = m.group(1)
        if not target.startswith("/"):
            target = "/" + target
        if not target.endswith(".html"):
            target += ".html"
        stubs.append((f, target))

    missing = sorted({t for _, t in stubs if not glob.glob(t.lstrip("/"))})
    if missing:
        print("ERROR: refresh targets missing:", missing[:10])
        sys.exit(1)
    chains = [(f, t) for f, t in stubs if 'http-equiv="refresh"' in read(t.lstrip("/"))]
    if chains:
        print("ERROR: stub -> stub chains:", chains[:10])
        sys.exit(1)

    rewritten = 0
    for f, target in stubs:
        slug = target[1:-5].replace("-", " ")
        out = TEMPLATE.format(
            title=html.escape(slug), canon=BASE + target, target=target, base=BASE,
        )
        if read(f) != out:
            open(f, "w", encoding="utf-8").write(out)
            rewritten += 1
    print(f"stubs: {len(stubs)}, rewritten: {rewritten}")


if __name__ == "__main__":
    main()
