"""Self-hosted profile cards (activity graph + Bilibili card), generated in CI.

Replaces third-party services that went down / return NaN.
"""
import html
import json
import re
import urllib.request
from datetime import date

UA = {"User-Agent": "Mozilla/5.0 (profile-cards)"}


def _get(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8")


# ---------------------------------------------------------------- activity
def fetch_contributions(user):
    page = _get(f"https://github.com/users/{user}/contributions")
    dates = dict(re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="(contribution-day-component-[\d-]+)"', page))
    if not dates:  # attribute order may differ
        dates = {d: i for i, d in re.findall(r'id="(contribution-day-component-[\d-]+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', page)}
        dates = {v: k for k, v in dates.items()}
    id2date = {v: k for k, v in dates.items()}
    counts = {}
    for cid, text in re.findall(r'<tool-tip[^>]*for="(contribution-day-component-[\d-]+)"[^>]*>([^<]+)', page):
        m = re.match(r"\s*(\d+|No) contribution", text)
        if cid in id2date and m:
            counts[id2date[cid]] = 0 if m.group(1) == "No" else int(m.group(1))
    return sorted(counts.items())


def activity_svg(user, days=31, title="青灯的贡献曲线"):
    data = fetch_contributions(user)[-days:]
    W, H = 900, 300
    L, R, T, B = 56, 24, 64, 44
    pw, ph = W - L - R, H - T - B
    vals = [c for _, c in data]
    vmax = max(max(vals), 1)
    step = pw / max(len(vals) - 1, 1)
    pts = [(L + i * step, T + ph - v / vmax * ph) for i, v in enumerate(vals)]

    # smooth path (catmull-rom -> bezier)
    def path(points):
        d = f"M{points[0][0]:.1f},{points[0][1]:.1f}"
        for i in range(len(points) - 1):
            p0 = points[i - 1] if i else points[i]
            p1, p2 = points[i], points[i + 1]
            p3 = points[i + 2] if i + 2 < len(points) else p2
            c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
            c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
            c1 = (c1[0], min(c1[1], T + ph)); c2 = (c2[0], min(c2[1], T + ph))
            d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
        return d

    line = path(pts)
    area = line + f" L{pts[-1][0]:.1f},{T + ph} L{pts[0][0]:.1f},{T + ph} Z"
    grid = ""
    for k in range(5):
        y = T + ph * k / 4
        v = round(vmax * (4 - k) / 4)
        grid += f'<line x1="{L}" y1="{y:.1f}" x2="{W - R}" y2="{y:.1f}" class="g"/>'
        grid += f'<text x="{L - 10}" y="{y + 4:.1f}" class="ax" text-anchor="end">{v}</text>'
    xl = ""
    for i, (d, _) in enumerate(data):
        if i % 5 == 0 or i == len(data) - 1:
            xl += f'<text x="{L + i * step:.1f}" y="{H - 18}" class="ax" text-anchor="middle">{int(d[5:7])}/{int(d[8:])}</text>'
    dots = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" class="pt"><title>{data[i][0]}: {vals[i]}</title></circle>'
        for i, (x, y) in enumerate(pts)
    )
    total = sum(vals)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
.bg{{fill:#0d1117}} .g{{stroke:#21262d;stroke-width:1}} .ax{{fill:#8b949e;font:12px 'Segoe UI',Ubuntu,sans-serif}}
.t{{fill:#e6edf3;font:600 20px 'Segoe UI','Microsoft YaHei',sans-serif}} .s{{fill:#8b949e;font:13px 'Segoe UI','Microsoft YaHei',sans-serif}}
.ln{{fill:none;stroke:url(#lg);stroke-width:3;stroke-linecap:round;stroke-dasharray:3000;animation:draw 2s ease}}
.ar{{fill:url(#ag);animation:fade 2s ease}}
.pt{{fill:#e6edf3;stroke:#58a6ff;stroke-width:2;animation:fade 2s ease}}
@keyframes draw{{from{{stroke-dashoffset:3000}}}} @keyframes fade{{from{{opacity:0}}}}
</style>
<defs>
<linearGradient id="lg" x1="0" x2="1"><stop offset="0" stop-color="#9aa7b8"/><stop offset="1" stop-color="#58a6ff"/></linearGradient>
<linearGradient id="ag" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#58a6ff" stop-opacity=".45"/><stop offset="1" stop-color="#58a6ff" stop-opacity="0"/></linearGradient>
</defs>
<rect class="bg" width="{W}" height="{H}" rx="10"/>
<text x="{L}" y="36" class="t">{html.escape(title)}</text>
<text x="{W - R}" y="36" class="s" text-anchor="end">近 {len(data)} 天 · 共 {total} 次贡献</text>
{grid}{xl}
<path class="ar" d="{area}"/><path class="ln" d="{line}"/>{dots}
</svg>'''


# ---------------------------------------------------------------- bilibili
def bilibili_svg(mid, name):
    st = json.loads(_get(f"https://api.bilibili.com/x/relation/stat?vmid={mid}"))["data"]
    items = [("粉丝", st["follower"]), ("关注", st["following"])]
    W, H = 420, 170
    cells = ""
    for i, (k, v) in enumerate(items):
        x = 40 + i * 180
        cells += (f'<text x="{x}" y="112" class="v">{v:,}</text>'
                  f'<text x="{x}" y="138" class="k">{k}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
.t{{fill:#FB7299;font:700 20px 'Segoe UI','Microsoft YaHei',sans-serif}}
.v{{fill:#e6edf3;font:700 30px 'Segoe UI',Ubuntu,sans-serif;animation:f 1s ease}}
.k{{fill:#8b949e;font:14px 'Segoe UI','Microsoft YaHei',sans-serif}}
.u{{fill:#8b949e;font:12px 'Segoe UI',Ubuntu,sans-serif}}
@keyframes f{{from{{opacity:0}}}}
</style>
<rect width="{W}" height="{H}" rx="10" fill="#0d1117" stroke="#30363d"/>
<rect x="0" y="0" width="6" height="{H}" rx="3" fill="#FB7299"/>
<text x="40" y="48" class="t">{html.escape(name)} 的 B 站数据</text>
<text x="{W - 24}" y="48" class="u" text-anchor="end">UID {mid}</text>
<line x1="40" y1="64" x2="{W - 24}" y2="64" stroke="#21262d"/>
{cells}
</svg>'''
