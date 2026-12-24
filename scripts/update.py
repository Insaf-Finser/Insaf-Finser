"""Rebuild README.md from live GitHub data. Edit FEATURED to change the four project panes."""
import base64, datetime as dt, html, json, os, textwrap, urllib.request
from pathlib import Path

USER = "Insaf-Finser"
FEATURED = ["relayai", "PromptLLM", "Neuro-Ink", "error-normalizer"]
ABOUT = {  # card text; falls back to the repo description
    "relayai": "Customer support platform with real-time chat, tickets and RAG. Development prototype.",
    "PromptLLM": "Run prompts against test cases and compare pass rates.",
    "Neuro-Ink": "Handwriting analysis research prototype for early screening. Not a diagnostic tool.",
    "error-normalizer": "Python tracebacks as structured data. On PyPI.",
}
QUERY = """query($u:String!){user(login:$u){avatarUrl location followers{totalCount}
 repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,orderBy:{field:PUSHED_AT,direction:DESC}){
  totalCount nodes{name url description stargazerCount pushedAt primaryLanguage{name}
  languages(first:10){edges{size node{name}}}}}
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

def fetch():
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        {"Authorization": "bearer " + os.environ["GH_TOKEN"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if out.get("errors"):
        raise SystemExit(out["errors"])
    return out["data"]["user"]

def streaks(days):
    best = run = 0
    for d in days:
        run = run + 1 if d else 0
        best = max(best, run)
    cur = 0
    for d in reversed(days if days[-1] else days[:-1]):  # today may still be empty
        if not d: break
        cur += 1
    return cur, best

def svg(name, h, body, label):
    Path("assets").mkdir(exist_ok=True)
    Path(f"assets/{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{850 if name[:4]!="repo" else 420}" height="{h}" viewBox="0 0 {850 if name[:4]!="repo" else 420} {h}" role="img" aria-label="{html.escape(label)}">'
        '<style>text{font-family:Consolas,Menlo,monospace;font-size:13px;fill:#c9d8d3;white-space:pre}.g{fill:#34d399}.c{fill:#38bdf8}.d{fill:#64807a}.b{font-weight:bold}.k{animation:k 1s steps(1) infinite}@keyframes k{50%{opacity:0}}</style>'
        f'{body}</svg>', encoding="utf-8")

def box(x, y, w, h, fill="#0c1416", stroke="#1f3a36", r=8):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>'

def t(x, y, s, cls="", extra=""):
    return f'<text x="{x}" y="{y}" class="{cls}" {extra}>{html.escape(str(s))}</text>'

def scan(w, h):
    return (f'<defs><pattern id="s" width="3" height="3" patternUnits="userSpaceOnUse"><rect width="3" height="1" fill="#000" opacity=".3"/></pattern></defs>'
            f'<rect width="{w}" height="{h}" rx="8" fill="url(#s)"/>')

def dots(x, y):
    return "".join(f'<circle cx="{x+i*15}" cy="{y}" r="4.5" fill="{c}"/>' for i, c in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]))

def avatar_data(url):
    with urllib.request.urlopen(url + ("&" if "?" in url else "?") + "s=200", timeout=30) as r:
        return f'data:{r.headers.get_content_type()};base64,' + base64.b64encode(r.read()).decode()

def build(u):
    repos = u["repositories"]["nodes"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = [w["contributionDays"] for w in cal["weeks"]]
    cur, best = streaks([d["contributionCount"] for w in weeks for d in w])
    stars = sum(r["stargazerCount"] for r in repos)
    sizes = {}
    for r in repos:
        for x in r["languages"]["edges"]:
            n = x["node"]["name"]
            if n != "Jupyter Notebook":
                sizes[n] = sizes.get(n, 0) + x["size"]
    total = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda x: -x[1])[:3]
    now = dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y %H:%M UTC")

    b = box(0, 0, 850, 350, "#070d0f") + dots(20, 19) + t(425, 23, "insaf@github: ~/profile — zsh", "d", 'text-anchor="middle"')
    b += box(14, 40, 270, 268) + t(26, 60, "[pane 0: identity]", "d")
    b += box(54, 74, 190, 160, "none", "#34d399", 2) + f'<image x="84" y="89" width="130" height="130" href="{avatar_data(u["avatarUrl"])}"/>'
    b += t(30, 266, "$ whoami", "g") + t(30, 290, "Insaf Finser", "b") + '<rect class="k" x="126" y="279" width="8" height="14" fill="#34d399"/>'
    b += box(294, 40, 542, 268) + t(308, 60, "[pane 1: neofetch --github]", "d") + t(308, 84, "insaf@github.com", "c b")
    rows = [("role", "Software Engineer · AI · Full Stack · Mobile"), ("status", "Open to work, available now"),
            ("location", u["location"] or "UAE"), ("stack", " · ".join(n for n, _ in top)),
            ("repos", f"{u['repositories']['totalCount']} public · ★ {stars} stars"),
            ("social", f"{u['followers']['totalCount']} followers"),
            ("year", f"{cal['totalContributions']} contributions"), ("streak", f"{cur} days · best {best}")]
    for i, (k, v) in enumerate(rows):
        y = 110 + i * 21
        b += t(308, y, k, "g b") + t(390, y, ": " + v)
    b += "".join(f'<rect x="{308+i*22}" y="280" width="18" height="12" fill="{c}"/>' for i, c in enumerate(["#1f2d30","#f87171","#34d399","#fbbf24","#60a5fa","#f472b6","#38bdf8","#e2e8f0"]))
    b += box(14, 316, 62, 20, "#34d399", "#34d399", 2) + t(21, 331, "NORMAL", "b", 'style="fill:#04110c"') + t(88, 331, "0:profile*  1:repos  2:activity") + t(836, 331, "synced " + now, "d", 'text-anchor="end"')
    svg("terminal", 350, b + scan(850, 350), "Insaf Finser, software engineer, open to work")

    for name, label, right in [("h1", "[01]  SELECTED REPOSITORIES", f"{len(FEATURED)} featured"), ("h2", "[02]  CONTRIBUTION ACTIVITY", "@" + USER), ("h3", "[03]  LANGUAGES", "by bytes of code")]:
        svg(name, 38, box(0, 0, 850, 38) + t(16, 24, label, "g b") + t(834, 24, right, "d", 'text-anchor="end"'), label)

    by_name = {r["name"]: r for r in repos}
    for i, name in enumerate(FEATURED):
        r = by_name[name]
        lang = (r["primaryLanguage"] or {}).get("name", "-")
        color = ["#34d399", "#38bdf8", "#a78bfa", "#fbbf24"][i]
        b = box(0, 0, 420, 150) + f'<circle cx="16" cy="18" r="4" fill="{color}"/>' + t(28, 23, f"[{i+1}] {name}", "b") + t(406, 23, lang, "d", 'text-anchor="end"')
        b += '<path d="M0 36H420M14 118H406" stroke="#1f3a36"/>'
        for j, line in enumerate(textwrap.wrap(ABOUT.get(name) or r["description"] or "", 50)[:3]):
            b += t(16, 62 + j * 20, ("> " if j == 0 else "  ") + line)
        b += t(16, 137, f"★ {r['stargazerCount']}  ·  pushed {r['pushedAt'][:10]}", "d")
        svg(f"repo{i+1}", 150, b + scan(420, 150), name)

    b = box(0, 0, 850, 200, "#070d0f")
    for x, w in enumerate(weeks[-53:]):
        for d in w:
            c = d["contributionCount"]
            y = (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7
            col = "#13211f" if not c else "#0e4d3a" if c < 3 else "#14795a" if c < 6 else "#22b585" if c < 10 else "#a7f3d0"
            b += f'<rect x="{30+x*15}" y="{18+y*15}" width="11" height="11" rx="2" fill="{col}"/>'
    b += '<path d="M30 168H820" stroke="#1f3a36" stroke-dasharray="4 4"/>'
    b += ('<g><animateTransform attributeName="transform" type="translate" values="40 0;790 0;40 0" dur="14s" repeatCount="indefinite"/>'
          '<path d="M0 162L12 144L24 162Z" fill="#34d399"/><rect x="11" y="132" width="2" height="9" fill="#a7f3d0"><animate attributeName="y" values="132;20" dur=".9s" repeatCount="indefinite"/></rect></g>')
    b += t(30, 188, f"{cal['totalContributions']} contributions in the last year", "d")
    svg("activity", 200, b + scan(850, 200), "Contribution activity")

    top = sorted(sizes.items(), key=lambda x: -x[1])[:5]
    b = box(0, 0, 850, 160, "#070d0f")
    for i, (n, s) in enumerate(top):
        y = 30 + i * 27
        b += t(24, y, n) + f'<rect x="160" y="{y-10}" width="600" height="10" rx="5" fill="#13211f"/><rect x="160" y="{y-10}" width="{600*s/total:.0f}" height="10" rx="5" fill="{["#3b82f6","#facc15","#34d399","#a78bfa","#22d3ee"][i]}"/>' + t(826, y, f"{s/total:.0%}", "d", 'text-anchor="end"')
    svg("languages", 160, b + scan(850, 160), "Most used languages")

    cards = [f'<a href="{by_name[n]["url"]}"><img src="./assets/repo{i+1}.svg" width="49%" alt="{n}"/></a>' for i, n in enumerate(FEATURED)]
    img = lambda n: f'<img src="./assets/{n}.svg" width="100%" alt="{n}"/>'
    return f"""<div align="center">

{img("terminal")}

[`■ portfolio`](https://insaffinser.vercel.app) &nbsp; [`■ linkedin`](https://www.linkedin.com/in/insaf-finser) &nbsp; [`■ email`](mailto:insaffinser@gmail.com) &nbsp; [`■ all repositories`](https://github.com/{USER}?tab=repositories)

{img("h1")}
{cards[0]} {cards[1]}
{cards[2]} {cards[3]}

{img("h2")}
{img("activity")}

{img("h3")}
{img("languages")}

</div>
"""

if __name__ == "__main__":
    Path("README.md").write_text(build(fetch()), encoding="utf-8")
