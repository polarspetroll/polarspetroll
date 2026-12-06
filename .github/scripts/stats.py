import json, os, urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "polarspetroll")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("OUT_DIR", "stats")
MOCK = os.environ.get("MOCK")

COLORS = {
    "Go": "#00ADD8", "Ruby": "#CC342D", "Shell": "#89E051", "C": "#8A94A0",
    "Python": "#3776AB", "JavaScript": "#F1E05A", "TypeScript": "#3178C6",
    "HTML": "#E34C26", "CSS": "#7B5BD6", "Dart": "#00B4AB", "Dockerfile": "#2496ED",
    "Makefile": "#6D8B3A", "Rust": "#DEA584", "C++": "#F34B7D", "PHP": "#8892BF",
    "Java": "#B07219", "Lua": "#4A5FC0", "Vim Script": "#199F4B", "SCSS": "#C6538C",
}
FALLBACK = ["#7AA2F7", "#BB9AF7", "#9ECE6A", "#E0AF68", "#F7768E", "#73DACA"]

def api(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "profile-stats")
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def collect():
    if MOCK:
        return json.load(open(MOCK))
    user = api(f"/users/{USER}")
    repos, page = [], 1
    while True:
        batch = api(f"/users/{USER}/repos?per_page=100&type=owner&page={page}")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"]]
    langs = {}
    for r in own:
        try:
            for k, v in api(f"/repos/{USER}/{r['name']}/languages").items():
                langs[k] = langs.get(k, 0) + v
        except Exception:
            pass
    return {
        "repos": len(own),
        "stars": sum(r["stargazers_count"] for r in own),
        "forks": sum(r["forks_count"] for r in own),
        "followers": user["followers"],
        "langs": langs,
    }

THEMES = {
    "dark": dict(bg="#0d1117", border="#30363d", text="#e6edf3", sub="#8b949e", track="#21262d", tile="#161b22"),
    "light": dict(bg="#ffffff", border="#d0d7de", text="#1f2328", sub="#656d76", track="#eaeef2", tile="#f6f8fa"),
}

def lang_color(name, i):
    return COLORS.get(name, FALLBACK[i % len(FALLBACK)])

def top_langs(langs, n=8):
    total = sum(langs.values()) or 1
    items = sorted(langs.items(), key=lambda kv: -kv[1])
    top = items[:n]
    rest = sum(v for _, v in items[n:])
    out = [(k, v / total * 100) for k, v in top]
    if rest:
        out.append(("Other", rest / total * 100))
    return out

def card_languages(data, t):
    W, H, P = 840, 230, 28
    items = top_langs(data["langs"])
    bar_w = W - 2 * P
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">',
         f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="14" fill="{t["bg"]}" stroke="{t["border"]}"/>',
         f'<text x="{P}" y="44" font-size="18" font-weight="700" fill="{t["text"]}">Tech stack</text>',
         f'<text x="{P}" y="64" font-size="12" fill="{t["sub"]}">Computed live from my public repositories</text>',
         f'<clipPath id="c"><rect x="{P}" y="84" width="{bar_w}" height="14" rx="7"/></clipPath>',
         f'<rect x="{P}" y="84" width="{bar_w}" height="14" rx="7" fill="{t["track"]}"/>',
         '<g clip-path="url(#c)">']
    x = P
    for i, (name, pct) in enumerate(items):
        w = bar_w * pct / 100
        col = "#6e7681" if name == "Other" else lang_color(name, i)
        s.append(f'<rect x="{x:.2f}" y="84" width="{w:.2f}" height="14" fill="{col}"/>')
        x += w
    s.append("</g>")
    col_w = bar_w / 4
    for i, (name, pct) in enumerate(items):
        cx = P + (i % 4) * col_w
        cy = 138 + (i // 4) * 40
        col = "#6e7681" if name == "Other" else lang_color(name, i)
        s.append(f'<circle cx="{cx+6:.1f}" cy="{cy-4}" r="6" fill="{col}"/>')
        s.append(f'<text x="{cx+20:.1f}" y="{cy}" font-size="14" font-weight="600" fill="{t["text"]}">{escape(name)}</text>')
        s.append(f'<text x="{cx+20:.1f}" y="{cy+16}" font-size="12" fill="{t["sub"]}">{pct:.1f}%</text>')
    s.append("</svg>")
    return "\n".join(s)

def card_overview(data, t):
    W, H, P = 840, 150, 28
    tiles = [("Public repos", data["repos"]), ("Stars earned", data["stars"]),
             ("Forks", data["forks"]), ("Followers", data["followers"])]
    gap = 14
    tw = (W - 2 * P - gap * 3) / 4
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">',
         f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="14" fill="{t["bg"]}" stroke="{t["border"]}"/>']
    for i, (label, val) in enumerate(tiles):
        x = P + i * (tw + gap)
        s.append(f'<rect x="{x:.1f}" y="{P}" width="{tw:.1f}" height="{H-2*P}" rx="10" fill="{t["tile"]}" stroke="{t["border"]}"/>')
        s.append(f'<text x="{x+18:.1f}" y="{P+46}" font-size="30" font-weight="700" fill="{t["text"]}">{val}</text>')
        s.append(f'<text x="{x+18:.1f}" y="{P+68}" font-size="12" fill="{t["sub"]}">{escape(label)}</text>')
    s.append("</svg>")
    return "\n".join(s)

def main():
    data = collect()
    os.makedirs(OUT, exist_ok=True)
    for name, t in THEMES.items():
        open(f"{OUT}/languages-{name}.svg", "w").write(card_languages(data, t))
        open(f"{OUT}/overview-{name}.svg", "w").write(card_overview(data, t))
    print("ok", data["repos"], len(data["langs"]))

main()
