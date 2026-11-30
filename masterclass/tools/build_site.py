#!/usr/bin/env python3
"""Make the website copy of a Masterclass deck.

The deck in masterclass/01-basics/slides.html is one file that works on its own. The website allows
only its own separate files (no inline script, no inline style, no pictures or sound stored in the
page), so this splits the deck into site/masterclass/: the page, deck.css, deck.js, the pictures
and the sound clip. Run it again after the deck changes.

    python3 masterclass/tools/build_site.py
"""

import base64
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / "masterclass" / "01-basics" / "slides.html"
OUT = ROOT / "site" / "masterclass"

CSP = (
    "default-src 'none'; img-src 'self'; font-src 'self'; media-src 'self'; style-src 'self'; "
    "script-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'"
)
FONTS = """@font-face{font-family:"Atkinson Hyperlegible Next";src:url(../fonts/atkinson-hyperlegible-next.woff2) format("woff2");font-display:swap}
@font-face{font-family:"Atkinson Hyperlegible Mono";src:url(../fonts/atkinson-hyperlegible-mono.woff2) format("woff2");font-display:swap}
"""
BAR_CSS = """
.mc{width:min(900px,100%);margin:0 auto 12px;display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 16px;padding:12px 16px;box-sizing:border-box;
  background:var(--accent);color:var(--accent-text);border-radius:12px}
.mc p{margin:0}.mc-t{font-size:20px}.mc-s{font-size:16px;flex:1 1 320px}
.mc a{color:inherit;font-size:14px;text-decoration:underline}
"""
BAR = """<div class="mc">
  <p class="mc-t"><b>NeoAPRS Masterclass</b> &middot; Part 1 of a series</p>
  <p class="mc-s">How an APRS packet is built, and how it finds its way. More parts follow.</p>
  <a href="../">neo.oh2gba.eu</a>
</div>
"""
TITLE = "NeoAPRS Masterclass, part 1: the basics of APRS"
DESCRIPTION = "How an APRS packet is built and how it finds its way: part 1 of the NeoAPRS Masterclass, a series of short animated lessons."


def main():
    s = SRC.read_text()
    css = re.search(r"<style>(.*?)</style>", s, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", s, re.S).group(1)
    body = s[s.index("<body") : s.index("<script>")]
    body = body[body.index(">") + 1 :]

    (OUT / "img").mkdir(parents=True, exist_ok=True)

    # pictures
    n = 0

    def picture(m):
        nonlocal n
        n += 1
        (OUT / "img" / f"picture-{n}.webp").write_bytes(base64.b64decode(m.group(1)))
        return f'href="img/picture-{n}.webp"'

    body = re.sub(r'href="data:image/webp;base64,([A-Za-z0-9+/=]+)"', picture, body)

    # the sound clip
    wav = re.search(r'"data:audio/wav;base64,([A-Za-z0-9+/=]+)"', js)
    (OUT / "packet-1200.wav").write_bytes(base64.b64decode(wav.group(1)))
    js = js.replace(wav.group(0), '"packet-1200.wav"')

    # inline style attributes are not allowed: the script puts them back through the style object
    body = re.sub(r'\sstyle="([^"]*)"', lambda m: f' data-st="{m.group(1)}"', body)
    js = 'document.querySelectorAll("[data-st]").forEach(e=>{e.style.cssText=e.dataset.st});\n' + js

    (OUT / "deck.css").write_text(FONTS + css + BAR_CSS)
    (OUT / "deck.js").write_text(js)
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE} · NeoAPRS</title>
<meta name="description" content="{DESCRIPTION}">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0e1f2c" media="(prefers-color-scheme: dark)">
<meta name="author" content="OH2GBA">
<link rel="canonical" href="https://neo.oh2gba.eu/masterclass/">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="icon" href="../favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<meta property="og:type" content="article">
<meta property="og:site_name" content="NeoAPRS">
<meta property="og:title" content="{TITLE}">
<meta property="og:description" content="{DESCRIPTION}">
<meta property="og:url" content="https://neo.oh2gba.eu/masterclass/">
<meta property="og:image" content="https://neo.oh2gba.eu/shots/og.png">
<link rel="stylesheet" href="deck.css">
<script src="deck.js" defer></script>
</head>
<body>
{BAR}{body.strip()}
</body>
</html>
"""
    (OUT / "index.html").write_text(page)
    print(
        f"{n} pictures, {len(css)} bytes of style, {len(js)} bytes of script, {sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())} bytes in all"
    )


main()
