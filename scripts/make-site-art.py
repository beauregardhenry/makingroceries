#!/usr/bin/env python3
"""Makes the QR code (qr.svg) and the picture shown with shared links (share.png) in docs/site/img.

    python3 scripts/make-site-art.py

Needs macOS, Swift and Google Chrome. The other pictures there are cropped from docs/screenshots.
"""
import subprocess
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs/site/img"
STORE = "https://apps.apple.com/app/apple-store/id6831471605?pt=129715574&ct=site-qr&mt=8"   # as in build-site.py

swift = f'''import CoreImage
let f = CIFilter(name: "CIQRCodeGenerator", parameters: ["inputMessage": "{STORE}".data(using: .utf8)!, "inputCorrectionLevel": "M"])!
let image = f.outputImage!, r = image.extent, w = Int(r.width)
var px = [UInt8](repeating: 0, count: w * w * 4)
CIContext().render(image, toBitmap: &px, rowBytes: w * 4, bounds: r, format: .RGBA8, colorSpace: CGColorSpaceCreateDeviceRGB())
for y in 0..<w {{ print((0..<w).map {{ px[(y * w + $0) * 4] < 128 ? "1" : "0" }}.joined()) }}'''
rows = subprocess.run(["swift", "-"], input=swift, text=True, capture_output=True, check=True).stdout.split()
dots = "".join(f"M{x} {y}h1v1h-1z" for y, row in enumerate(rows) for x, on in enumerate(row) if on == "1")
(OUT / "qr.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {len(rows)} {len(rows)}" shape-rendering="crispEdges">'
                            f'<path fill="#fff" d="M0 0h{len(rows)}v{len(rows)}H0z"/><path fill="#2b2a35" d="{dots}"/></svg>\n')

chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
with tempfile.TemporaryDirectory() as profile:
    subprocess.run([chrome, "--headless", f"--user-data-dir={profile}", "--window-size=1200,630", "--hide-scrollbars",
                    f"--screenshot={OUT / 'share.png'}", (OUT.parent / "share.html").as_uri()], check=True, capture_output=True, timeout=60)
