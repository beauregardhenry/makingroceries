#!/usr/bin/env python3
"""Builds the small public site (a landing page, the privacy policy and support) from docs/.

    python3 scripts/build-site.py <output-dir>

The output goes in the makingroceries/ folder of the beauregardhenry/software repository, which
GitHub Pages serves at https://software.withsasquatch.com/makingroceries/. The policy and support
pages are rendered from docs/privacy-policy.md and docs/support.md, so edit those files and rebuild
rather than editing the HTML. Everything already in <output-dir> except .git is replaced.

Needs macOS: the icon is resized with sips.
"""
import html
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]).resolve()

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

landing = """
<h1>A grocery list for how you actually shop.</h1>
<p class="muted">Makin' Groceries keeps a list for each store, in the order you walk the aisles. Scan barcodes,
plan meals, track prices against a budget, and share one list with your family. For iPhone and iPad.</p>
<div class="card">
<p><strong>Private by design.</strong> Your lists stay on your devices and, if you turn on syncing or sharing, in iCloud.
There are no ads, no tracking and no accounts to create.</p>
<p><a href="privacy/">Read the privacy policy</a></p>
</div>
<p>Questions or ideas? <a href="support/">Get support</a> or email
<a href="mailto:makingroceries@withsasquatch.com">makingroceries@withsasquatch.com</a>.</p>
"""
(OUT / "index.html").write_text(page("Makin' Groceries", landing,
    "Makin' Groceries is a grocery list for iPhone and iPad, with a list for each store in the order you walk the aisles."))
print("Built", OUT)
