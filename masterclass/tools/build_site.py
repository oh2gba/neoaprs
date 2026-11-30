#!/usr/bin/env python3
"""Make the website copy of a Masterclass deck.

The deck in masterclass/01-basics/slides.html is one file that works on its own, in English. The
website allows only its own separate files (no inline script, no inline style, no pictures or sound
stored in the page) and every page has the site's header, footer and style, so this makes
site/masterclass/: the page, deck.css (the deck's style, scoped to the deck), deck.js (the deck's
script and the translations of masterclass/01-basics/lang/), the pictures and the sound clip.
Run it again after the deck or a translation changes.

    python3 masterclass/tools/build_site.py
"""

import base64
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
DECK = ROOT / "masterclass" / "01-basics"
SRC = DECK / "slides.html"
OUT = ROOT / "site" / "masterclass"

# the languages of NeoAPRS itself (ui/src/i18n/locales.ts), each named in itself
LANGUAGES = [
    ("en", "English"),
    ("de", "Deutsch"),
    ("es", "Español"),
    ("fi", "Suomi"),
    ("fr", "Français"),
    ("it", "Italiano"),
    ("ja", "日本語"),
    ("nl", "Nederlands"),
    ("pt-BR", "Português (Brasil)"),
]

CSP = (
    "default-src 'none'; img-src 'self'; font-src 'self'; media-src 'self'; style-src 'self'; "
    "script-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'"
)
TITLE = "NeoAPRS Masterclass, part 1: the basics of APRS"
DESCRIPTION = "How an APRS packet is built and how it finds its way: part 1 of the NeoAPRS Masterclass, a series of short animated lessons."

# the deck's variables, taken from the site's own where they mean the same
DECK_HEAD = """#deck{--panel:var(--surface);--text:var(--ink);--border:var(--rule);--accent:var(--blue);
  --c1:#266b99;--c2:#b45f06;--c3:#2e7d4f;--c4:#7b4fa3;--c5:#b83b5e;--on-c:#fff;
  font:16px/1.35 var(--font);color:var(--text)}
@media (prefers-color-scheme:dark){#deck{--c1:#60addb;--c2:#f0a35a;--c3:#6cc58f;--c4:#b99ae0;--c5:#f08aa5;--on-c:#0e1f2c}}
#deck .big,#deck .pic{margin:0;padding:0;border:0;border-radius:0;background:none;overflow:visible;cursor:auto;line-height:inherit;display:inline}
#deck .brand{gap:0;font-weight:400;color:var(--text);text-decoration:none}
"""
PAGE_CSS = """
.mc-head{margin-bottom:20px}
.langs{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 20px}
.langs button{font:inherit;font-size:.95rem;cursor:pointer;padding:6px 12px;border-radius:var(--radius);border:1px solid var(--rule);background:var(--surface);color:var(--ink-2)}
.langs button:hover{background:var(--surface-2)}
.langs button[aria-pressed="true"]{background:var(--blue);border-color:var(--blue);color:var(--accent-text)}
"""


def scope(css):
    """Put '#deck ' in front of every selector; the deck's own :root, body and dark-mode root rules are dropped."""

    def prefix(sel):
        parts = [p.strip() for p in sel.split(",") if p.strip()]
        return ",".join("#deck " + p for p in parts)

    def rules(text):
        res = []
        k = 0
        while k < len(text):
            m = re.compile(r"\s*([^{}]+)\{").match(text, k)
            if not m:
                break
            sel = m.group(1).strip()
            depth = 0
            e = m.end() - 1
            for j in range(e, len(text)):
                if text[j] == "{":
                    depth += 1
                elif text[j] == "}":
                    depth -= 1
                    if depth == 0:
                        break
            body = text[e + 1 : j]
            if sel.startswith("@media"):
                inner = rules(body)
                if inner:
                    res.append(f"{sel}{{{inner}}}")
            elif sel.startswith("@keyframes"):
                res.append(f"{sel}{{{body}}}")
            elif sel in (":root", "body", "html"):
                pass
            else:
                res.append(f"{prefix(sel)}{{{body}}}")
            k = j + 1
        return "\n".join(res)

    # the dark-mode block of the deck's :root is dropped as a whole
    css = re.sub(r"@media \(prefers-color-scheme:dark\)\{:root\{[^}]*\}\}", "", css)
    return rules(css)


def header_footer():
    nav = (
        '<header class="mast">\n  <div class="wrap">\n'
        '    <a class="brand" href="../"><img src="../favicon.svg" alt="" width="28" height="28"><span>Neo<b>APRS</b></span></a>\n'
        '    <nav aria-label="Page">\n'
        '      <a href="../#download">Download</a>\n      <a href="../#features">Features</a>\n      <a href="../#radios">Radios</a>\n'
        '      <a href="../#skeds">HF tests</a>\n      <a href="../faq.html">FAQ</a>\n      <a href="./" aria-current="page">Masterclass</a>\n'
        '      <a href="https://github.com/oh2gba/neoaprs">GitHub</a>\n    </nav>\n  </div>\n</header>\n'
    )
    foot = (
        '<footer class="foot">\n  <div class="wrap">\n    <p class="links">\n'
        '      <a href="https://github.com/oh2gba/neoaprs">Source</a>\n'
        '      <a href="https://github.com/oh2gba/neoaprs/blob/master/docs/manual/README.md">Manual</a>\n'
        '      <a href="https://github.com/oh2gba/neoaprs/blob/master/docs/RADIOS.md">Radio guide</a>\n'
        '      <a href="https://github.com/oh2gba/neoaprs/releases">Releases</a>\n'
        '      <a href="../faq.html">Questions and answers</a>\n'
        '      <a href="./">Masterclass</a>\n'
        '      <a href="https://github.com/oh2gba/neoaprs/blob/master/CHANGELOG.md">Changelog</a>\n'
        '      <a href="https://github.com/oh2gba/neoaprs/issues">Issues</a>\n'
        '      <a href="mailto:neo@oh2gba.eu">neo@oh2gba.eu</a>\n    </p>\n'
        '    <p>Free software by <a href="https://oh2gba.eu">OH2GBA</a>. <a href="https://github.com/oh2gba/neoaprs#more">Credits and licence</a>.</p>\n'
        "  </div>\n</footer>\n"
    )
    return nav, foot


def main():
    s = SRC.read_text()
    css = re.search(r"<style>(.*?)</style>", s, re.S).group(1)
    js = re.search(r"<script>(.*?)</script>", s, re.S).group(1)
    body = s[s.index("<body") : s.index("<script>")]
    body = body[body.index(">") + 1 :]

    (OUT / "img").mkdir(parents=True, exist_ok=True)

    n = 0

    def picture(m):
        nonlocal n
        n += 1
        (OUT / "img" / f"picture-{n}.webp").write_bytes(base64.b64decode(m.group(1)))
        return f'href="img/picture-{n}.webp"'

    body = re.sub(r'href="data:image/webp;base64,([A-Za-z0-9+/=]+)"', picture, body)

    wav = re.search(r'"data:audio/wav;base64,([A-Za-z0-9+/=]+)"', js)
    (OUT / "packet-1200.wav").write_bytes(base64.b64decode(wav.group(1)))
    js = js.replace(wav.group(0), '"packet-1200.wav"')

    # inline style attributes are not allowed: the script puts them back through the style object
    body = re.sub(r'\sstyle="([^"]*)"', lambda m: f' data-st="{m.group(1)}"', body)

    # the translations, and the choice of language
    langs = {}
    for code, _ in LANGUAGES:
        f = DECK / "lang" / f"{code}.json"
        if code != "en" and f.exists():
            langs[code] = json.loads(f.read_text())
    inject = "".join(f"STR[{json.dumps(c)}]={json.dumps(t, ensure_ascii=False)};\n" for c, t in langs.items())
    have = ["en"] + list(langs)
    detect = (
        "function detectLang(){const have="
        + json.dumps(have)
        + ',want=[new URLSearchParams(location.search).get("lang"),...(navigator.languages||[navigator.language])];\n'
        ' for(const w of want){if(!w)continue;const l=w.toLowerCase();const e=have.find(h=>h.toLowerCase()===l)||have.find(h=>h.toLowerCase().split("-")[0]===l.split("-")[0]);if(e)return e}return"en"}\n'
    )
    old = 'let LANG=new URLSearchParams(location.search).get("lang")||navigator.language.slice(0,2);'
    assert js.count(old) == 1
    js = js.replace(old, inject + detect + "let LANG=detectLang();")
    js += """
document.querySelectorAll(".langs [data-lang]").forEach(b=>{b.onclick=()=>{setLang(b.dataset.lang);mark();history.replaceState(null,"",location.pathname+"?lang="+b.dataset.lang)}});
function mark(){document.querySelectorAll(".langs [data-lang]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.lang===LANG)))}
mark();
"""
    js = 'document.querySelectorAll("[data-st]").forEach(e=>{e.style.cssText=e.dataset.st});\n' + js

    (OUT / "deck.css").write_text(DECK_HEAD + scope(css) + "\n" + PAGE_CSS)
    (OUT / "deck.js").write_text(js)

    chooser = "\n".join(
        f'      <button type="button" data-lang="{c}" lang="{c}" aria-pressed="{"true" if c == "en" else "false"}">{name}</button>'
        for c, name in LANGUAGES
        if c in have
    )
    nav, foot = header_footer()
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
<link rel="stylesheet" href="../style.css?v=40">
<link rel="stylesheet" href="deck.css">
<link rel="preload" href="../fonts/atkinson-hyperlegible-next.woff2" as="font" type="font/woff2" crossorigin>
<script src="../site.js?v=13" defer></script>
<script src="deck.js" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to the content</a>

{nav}
<main id="main">
<article class="sec article tech">
  <div class="wrap">
    <div class="mc-head">
      <p class="flag" data-t="mc.flag">Part 1 of a series</p>
      <h1 class="article-title" data-t="mc.h">NeoAPRS Masterclass</h1>
      <p class="lead-sm" data-t="mc.lead">How an APRS packet is built, and how it finds its way. More parts follow.</p>
    </div>
    <nav class="langs" aria-label="Language" data-t-aria="mc.lang">
{chooser}
    </nav>
    <div id="deck">
{body.strip()}
    </div>
  </div>
</article>
</main>

{foot}</body>
</html>
"""
    (OUT / "index.html").write_text(page)
    print(
        f"{n} pictures, {len(langs) + 1} languages, {sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())} bytes in all"
    )


main()
