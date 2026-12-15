"""Generate the 哀鸿 visitor counter SVG.

Reads the current visitor count from visitor-badge.laobi.icu (query_only, does not increment)
and composes digit images from assets/aihong/ into dist/aihong-counter.svg.
"""
import base64
import os
import re
import sys
import urllib.request

PAGE_ID = os.environ.get("COUNTER_PAGE_ID", "ZDD-cy.ZDD-cy")
PAD = int(os.environ.get("COUNTER_PADDING", "7"))
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets", "aihong")
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist/aihong-counter.svg"

url = f"https://visitor-badge.laobi.icu/badge?page_id={PAGE_ID}&query_only=true"
req = urllib.request.Request(url, headers={"User-Agent": "aihong-counter"})
svg = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
nums = re.findall(r">(\d+)</text>", svg)
count = int(nums[-1]) if nums else 0
digits = str(count).zfill(PAD)
print("count", count)

W, H = 102, 220
defs, uses = [], []
for d in sorted(set(digits)):
    with open(os.path.join(ASSETS, f"{d}.png"), "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    defs.append(f'<image id="d{d}" width="{W}" height="{H}" xlink:href="data:image/png;base64,{b64}"/>')
for i, d in enumerate(digits):
    uses.append(f'<use xlink:href="#d{d}" x="{i * W}" y="0"/>')

total = W * len(digits)
out = (
    f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
    f'width="{total}" height="{H}" viewBox="0 0 {total} {H}">'
    f'<title>visitors: {count}</title><defs>{"".join(defs)}</defs>{"".join(uses)}</svg>'
)
try:
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(out)
except PermissionError:
    # dist/ is created by the snk docker action as root on CI runners
    import subprocess
    import tempfile
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".svg", delete=False) as f:
        f.write(out)
        tmp = f.name
    subprocess.run(["sudo", "mkdir", "-p", os.path.dirname(OUT) or "."], check=True)
    subprocess.run(["sudo", "cp", tmp, OUT], check=True)
    subprocess.run(["sudo", "chmod", "644", OUT], check=True)
print("wrote", OUT)
