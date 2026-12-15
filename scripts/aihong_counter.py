"""Generate the 哀鸿 visitor counter SVG (+ self-hosted activity graph & Bilibili card).

Reads the current visitor count from visitor-badge.laobi.icu (query_only, does not increment)
and composes digit images from assets/aihong/ into dist/aihong-counter.svg.
Also writes dist/activity-graph.svg and dist/bilibili-card.svg next to it.
"""
import base64
import os
import re
import subprocess
import sys
import tempfile
import traceback
import urllib.request

PAGE_ID = os.environ.get("COUNTER_PAGE_ID", "ZDD-cy.ZDD-cy")
PAD = int(os.environ.get("COUNTER_PADDING", "7"))
GH_USER = os.environ.get("GH_USER", "ZDD-cy")
BILI_MID = os.environ.get("BILI_MID", "660716498")
BILI_NAME = os.environ.get("BILI_NAME", "一只乃灯")
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets", "aihong")
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist/aihong-counter.svg"
OUT_DIR = os.path.dirname(OUT) or "."


def write(path, text):
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    except PermissionError:
        # dist/ is created by the snk docker action as root on CI runners
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".svg", delete=False) as f:
            f.write(text)
            tmp = f.name
        subprocess.run(["sudo", "mkdir", "-p", os.path.dirname(path) or "."], check=True)
        subprocess.run(["sudo", "cp", tmp, path], check=True)
        subprocess.run(["sudo", "chmod", "644", path], check=True)
    print("wrote", path)


def counter():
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
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{total}" height="{H}" viewBox="0 0 {total} {H}">'
        f'<title>visitors: {count}</title><defs>{"".join(defs)}</defs>{"".join(uses)}</svg>'
    )


write(OUT, counter())

sys.path.insert(0, HERE)
import profile_cards  # noqa: E402

for name, fn in [
    ("activity-graph.svg", lambda: profile_cards.activity_svg(GH_USER)),
    ("bilibili-card.svg", lambda: profile_cards.bilibili_svg(BILI_MID, BILI_NAME)),
]:
    try:
        write(os.path.join(OUT_DIR, name), fn())
    except Exception:
        traceback.print_exc()
