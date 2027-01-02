#!/usr/bin/env python3
"""Builds the small public site (a landing page, the privacy policy and support) from docs/.

    python3 scripts/build-site.py <output-dir>

The output goes in the makingroceries/ folder of the beauregardhenry/software repository, which
GitHub Pages serves at https://software.withsasquatch.com/makingroceries/. The policy and support
pages are rendered from docs/privacy-policy.md and docs/support.md, so edit those files and rebuild
rather than editing the HTML. The front page comes from docs/site, and its demo sorts items with the
app's own words, read from Grocery/Shared/ProductLookup.swift. Everything already in <output-dir>
except .git is replaced.

scripts/make-site-art.py makes the QR code and the picture shown with shared links.

Needs macOS: the icon is resized with sips.
"""
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

if len(sys.argv) != 2:
    sys.exit("usage: python3 scripts/build-site.py <output-dir>")

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]).resolve()
if OUT == ROOT or OUT in ROOT.parents:
    sys.exit(f"{OUT} contains this repository, and building there would erase it.")

RELEASED = True       # in the App Store since January 2, 2027. False makes the buttons say it is coming soon
PRICE = "$20"         # for a year, as the App Store shows it. If it's empty the page doesn't mention a price
APP_ID = "6831471605"
STORE = f"https://apps.apple.com/app/apple-store/id{APP_ID}"
# Apple's number for this developer, from App Store Connect > Analytics > Campaigns. With it, Campaigns tells
# sales from each button apart ("site-hero", "site-done"...), once five people have come through one.
PROVIDER = "129715574"

STYLE = """
:root{--bg:#fff;--fg:#2b2b36;--muted:#62626f;--accent:#b04300;--card:#fff4e8}
@media (prefers-color-scheme:dark){:root{--bg:#1b1b22;--fg:#f3f1ee;--muted:#b9b6c0;--accent:#ffa82e;--card:#2a2a34}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.65 ui-rounded,"SF Pro Rounded",system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:42rem;margin:0 auto;padding:2rem 1.25rem 4rem}
h1{font-size:2rem;line-height:1.2;margin:.2rem 0 .4rem}
h2{font-size:1.25rem;margin:2rem 0 .4rem}
p,li{color:var(--fg)}
a{color:var(--accent);overflow-wrap:anywhere}
.muted{color:var(--muted)}
.brand{display:flex;align-items:center;gap:.75rem;margin-bottom:1.5rem}
.brand img{width:56px;height:56px;border-radius:13px}
.brand a{font-weight:700;text-decoration:none;color:var(--fg);font-size:1.15rem}
.card{background:var(--card);border-radius:16px;padding:1.25rem 1.4rem;margin:1.5rem 0}
footer{margin-top:3rem;color:var(--muted);font-size:.9rem}
"""


def page(title, body, description, depth=0):
    root = "../" * depth
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="icon" href="{root}icon.png">
<style>{STYLE}</style></head>
<body><main>
<div class="brand"><img src="{root}icon.png" alt=""><a href="{root or "./"}">Makin' Groceries</a></div>
{body}
<footer>Makin' Groceries, from <a href="https://software.withsasquatch.com/">WithSasquatch.com</a></footer>
</main></body></html>
"""


def inline(text):
    text = re.sub(r"<(https?://[^>\s]+)>", r"\1", text)
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\w)_(.+?)_(?!\w)", r"<em>\1</em>", text)
    text = re.sub(r"\[(.+?)\]\(((?:https?://|mailto:)[^)\s]+)\)", r'<a href="\2">\1</a>', text)
    return re.sub(r"(?<![\"'>=])(https?://[^\s<)]+[^\s<).,])", r'<a href="\1">\1</a>', text)


def markdown(source):
    out, items, para, kind = [], [], [], "ul"

    def flush():
        nonlocal items, para
        if items:
            out.append(f"<{kind}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{kind}>")
            items = []
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []

    for line in source.splitlines():
        if line.startswith("# "):
            flush(); out.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.startswith("## "):
            flush(); out.append(f"<h2>{inline(line[3:])}</h2>")
        elif match := re.match(r"(-|\d+\.) +(.+)", line):
            this = "ul" if match[1] == "-" else "ol"
            if para or (items and this != kind): flush()
            kind = this
            items.append(match[2])
        elif not line.strip():
            flush()
        elif items and line.startswith("  "):
            items[-1] += " " + line.strip()
        else:
            if items: flush()
            para.append(line.strip())
    flush()
    return "\n".join(out)


policy = (ROOT / "docs/privacy-policy.md").read_text()
support = (ROOT / "docs/support.md").read_text()
if OUT.exists():
    for child in OUT.iterdir():
        if child.name != ".git":
            shutil.rmtree(child) if child.is_dir() else child.unlink()
(OUT / "privacy").mkdir(parents=True, exist_ok=True)
(OUT / "support").mkdir(parents=True, exist_ok=True)
subprocess.run(["sips", "-Z", "256", ROOT / "Grocery/Sources/Assets.xcassets/AppIcon.appiconset/icon-1024.png",
                "--out", OUT / "icon.png"], check=True, stdout=subprocess.DEVNULL)
(OUT / ".nojekyll").write_text("")

(OUT / "privacy/index.html").write_text(page(
    "Makin' Groceries privacy policy", markdown(policy),
    "What Makin' Groceries stores, where it lives, and the few times the app uses the internet.",
    depth=1))

(OUT / "support/index.html").write_text(page(
    "Makin' Groceries support", markdown(support),
    "How to reach Makin' Groceries, and short answers about iCloud Sync, Family Sharing, backups and barcode lookups.",
    depth=1))

released = RELEASED


def rules():
    """The app's words for each aisle, in the order it checks them."""
    source = (ROOT / "Grocery/Shared/ProductLookup.swift").read_text()
    table = source[source.index("private static let rules"):source.index("static func guess(fromCategories")]
    found = [[aisle, re.findall(r'"([^"]+)"', words)] for aisle, words in re.findall(r"\(\.(\w+), \[(.*?)\]\)", table, flags=re.S)]
    if len(found) < 10:
        sys.exit("Couldn't read the aisle words in ProductLookup.swift")
    return json.dumps(found, separators=(",", ":"))


def keep(text, tag, wanted):
    """Leaves in, or takes out, the parts between <!--tag--> and <!--/tag-->."""
    return re.sub(rf"<!--{tag}-->(.*?)<!--/{tag}-->", lambda m: m[1] if wanted else "", text, flags=re.S)


def buy(match):
    where, words = match[1], match[2]
    if released:
        link = html.escape(f"{STORE}?pt={PROVIDER}&ct=site-{where}&mt=8")
        return f'<a class="buy" href="{link}">{words}</a>'
    tell = "mailto:makingroceries@withsasquatch.com?subject=Tell%20me%20when%20Makin%E2%80%99%20Groceries%20is%20out"
    return f'<span class="buy soon">Coming soon to the App Store</span>\n<a class="tell" href="{tell}">Email me when it’s out</a>'


shutil.copytree(ROOT / "docs/site", OUT, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".*", "share.html"))
landing = (ROOT / "docs/site/index.html").read_text()
for tag, wanted in ("out", released), ("price", bool(PRICE)), ("free", not PRICE):
    landing = keep(landing, tag, wanted)
landing = re.sub(r"\{\{BUY:(\w+)\|(.+?)\}\}", buy, landing)
landing = landing.replace("{{PRICE}}", PRICE).replace("{{APPID}}", APP_ID).replace("{{RULES}}", rules())
if "{{" in landing:
    sys.exit("docs/site/index.html has something left to fill in: " + landing[landing.index("{{"):][:60])
(OUT / "index.html").write_text(landing)
print("Built", OUT, "with App Store links" if released else "without App Store links: the app isn't out")
