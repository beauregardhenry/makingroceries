#!/usr/bin/env python3
"""Makes the App Store header and search results pictures in docs/app-store from art.html.

    python3 scripts/make-store-art.py [--safe <dir>]

--safe saves copies in <dir> instead, with the part Apple promises to show outlined. Needs macOS and Google Chrome.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "docs/app-store"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
safe = len(sys.argv) == 3 and sys.argv[1] == "--safe"
if len(sys.argv) != 1 and not safe:
    sys.exit(__doc__)
out = Path(sys.argv[2]).resolve() if safe else HERE

for name, width, height in ("header", 3840, 1646), ("search", 3840, 2560):
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([CHROME, "--headless", f"--user-data-dir={profile}", f"--window-size={width},{height}", "--hide-scrollbars",
                        "--force-device-scale-factor=1", f"--screenshot={out / name}.png",
                        (HERE / "art.html").as_uri() + f"#{name}" + ("-safe" if safe else "")], check=True, capture_output=True, timeout=90)
    size = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", "-g", "hasAlpha", out / f"{name}.png"], capture_output=True, text=True, check=True).stdout.split()
    if size[2::2] != [str(width), str(height), "no"]:
        sys.exit(f"{name}.png came out wrong: {' '.join(size[1:])}")
    print("Made", out / f"{name}.png")
