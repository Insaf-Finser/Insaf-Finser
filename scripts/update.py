"""Rebuild README.md from live GitHub data. Edit FEATURED to change the four project panes."""
import base64, datetime as dt, html, json, os, textwrap, urllib.request
from pathlib import Path

USER = "Insaf-Finser"
# (repo, language colour, card text, stack, details shown when expanded)
PROJECTS = [
 ("relayai","#34d399","Customer support platform with real-time chat, tickets and RAG. Development prototype.","NestJS · Next.js · pgvector","Real-time chat, a ticket workflow and AI reply suggestions grounded in a knowledge base."),
 ("PromptLLM","#38bdf8","Version prompts, run test cases and compare pass rates.","Next.js · Prisma · Groq","Run the same test cases against different prompts and see how behaviour changes."),
 ("Neuro-Ink","#a78bfa","Handwriting analysis research prototype for early screening. Not a diagnostic tool.","React · Python · LightGBM","Uses purpose-built models, not LLMs, on handwriting dynamics."),
 ("error-normalizer","#fbbf24","Python tracebacks as structured data, with no runtime dependencies.","Python · PyPI","Published on PyPI: pip install error-normalizer"),
 ("Transfer-an-Messaging-App","#f472b6","Messaging app with end-to-end encrypted 1:1 chat.","Flutter · Firebase · RSA + AES-GCM","One-to-one messages are encrypted with RSA and AES-GCM."),
 ("ReadMe-Generator","#22d3ee","Scans a public repository and drafts its README.","TypeScript · React","Paste a repository, get a draft README with a live preview."),
]
FEATURED = [p[0] for p in PROJECTS]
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
        '<style>text{font-family:Consolas,Menlo,monospace;font-size:13px;fill:#c9d8d3;white-space:pre}.g{fill:#34d399}.c{fill:#38bdf8}.d{fill:#64807a}.b{font-weight:bold}.k{animation:k 1s steps(1) infinite}.in{animation:in .4s both}@keyframes in{from{opacity:0}}@keyframes k{50%{opacity:0}}</style>'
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

# Carried over from the previous README
def badge(label, color, logo):
    return f'<img src="https://img.shields.io/badge/{label}-{color}?style=flat-square&logo={logo}&logoColor=white" alt="{label}"/>'

EXTRAS = """<details>
<summary><code>$ cat obsessions.txt</code></summary>
<p>🤖 AI-powered applications<br/>📱 Flutter apps<br/>🛡️ Cybersecurity and encryption<br/>💻 Web development</p>
</details>

<details>
<summary><code>$ ls ./stack</code></summary>
<p>""" + " ".join(badge(*b) for b in [("Python","3670A0","python"),("TypeScript","007ACC","typescript"),("JavaScript","323330","javascript"),("Dart","0175C2","dart"),("React","20232a","react"),("Next.js","000000","nextdotjs"),("NestJS","E0234E","nestjs"),("Node.js","6DA55F","nodedotjs"),("FastAPI","005571","fastapi"),("Flutter","02569B","flutter"),("PostgreSQL","4169E1","postgresql"),("MongoDB","4ea94b","mongodb"),("Firebase","039BE5","firebase"),("Figma","F24E1E","figma"),("Git","F05033","git")]) + """</p>
</details>

<details>
<summary><code>$ wakatime --stats</code></summary>
<p><img src="https://wakatime.com/share/@Insaffinser/d374281d-3e01-4424-90cd-2c84ad983340.svg" alt="WakaTime language stats"/></p>
</details>

<img src="https://komarev.com/ghpvc/?username=Insaf-Finser&label=Profile%20views&color=0e75b6&style=flat" alt="Profile views"/>"""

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
        b += f'<g class="in" style="animation-delay:{0.3+i*0.25}s">' + t(308, y, k, "g b") + t(390, y, ": " + v) + '</g>'
    b += "".join(f'<rect x="{308+i*22}" y="280" width="18" height="12" fill="{c}"/>' for i, c in enumerate(["#1f2d30","#f87171","#34d399","#fbbf24","#60a5fa","#f472b6","#38bdf8","#e2e8f0"]))
    b += box(14, 316, 62, 20, "#34d399", "#34d399", 2) + t(21, 331, "NORMAL", "b", 'style="fill:#04110c"') + t(88, 331, "0:profile*  1:repos  2:activity") + t(836, 331, "synced " + now, "d", 'text-anchor="end"')
    svg("terminal", 350, b + scan(850, 350), "Insaf Finser, software engineer, open to work")

    for name, label, right in [("h1", "[01]  SELECTED REPOSITORIES", f"{len(FEATURED)} featured"), ("h2", "[02]  CONTRIBUTION ACTIVITY", "@" + USER), ("h3", "[03]  LANGUAGES", "by bytes of code")]:
        svg(name, 38, box(0, 0, 850, 38) + t(16, 24, label, "g b") + t(834, 24, right, "d", 'text-anchor="end"'), label)

    by_name = {r["name"]: r for r in repos}
    shown = [p for p in PROJECTS if p[0] in by_name]
    for i, (name, color, about, stack, _) in enumerate(shown):
        r = by_name[name]
        b = box(0, 0, 420, 160) + f'<rect width="420" height="3" rx="1" fill="{color}"/><circle cx="16" cy="20" r="4" fill="{color}"/>' + t(28, 25, f"[{i+1}] {name}", "b")
        b += '<path d="M0 38H420M14 128H406" stroke="#1f3a36"/>'
        for j, line in enumerate(textwrap.wrap(about, 50)[:3]):
            b += t(16, 62 + j * 19, ("> " if j == 0 else "  ") + line)
        b += t(16, 119, stack, "c") + t(16, 147, f"★ {r['stargazerCount']}  ·  pushed {r['pushedAt'][:10]}", "d") + t(406, 147, "open →", "g", 'text-anchor="end"')
        svg(f"repo{i+1}", 160, b + scan(420, 160), name)

    cells = []
    for x, w in enumerate(weeks[-53:]):
        for d in w:
            y = (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7
            cells.append((30 + x * 15, 36 + y * 15, d["contributionCount"]))
    active = [c for c in cells if c[2]]
    targets = active[::max(1, len(active) // 24)][:24]
    T, n = 20, max(1, len(targets))
    def anim(attr, pairs, mode="discrete"):
        return (f'<animate attributeName="{attr}" values="{";".join(str(v) for _, v in pairs)}" '
                f'keyTimes="{";".join(f"{k:.4f}" for k, _ in pairs)}" calcMode="{mode}" dur="{T}s" repeatCount="indefinite"/>')
    b = box(0, 0, 850, 230, "#070d0f") + dots(18, 17) + t(70, 21, "[space shooter]  your commits are the targets", "d")
    shots, path = "", [(0, "30 0")]
    hit = {(c[0], c[1]): 0.05 + 0.85 * i / n for i, c in enumerate(targets)}
    for x, y, c in cells:
        col = "#13211f" if not c else "#0e4d3a" if c < 3 else "#14795a" if c < 6 else "#22b585" if c < 10 else "#a7f3d0"
        k = hit.get((x, y))
        fx = anim("fill", [(0, col), (k, "#fbbf24"), (k + 0.012, "#13211f"), (0.97, col)]) if k else ""
        b += f'<rect x="{x}" y="{y}" width="11" height="11" rx="2" fill="{col}">{fx}</rect>'
    for i, (x, y, c) in enumerate(targets):
        k = hit[(x, y)]
        path += [(k - 0.012, f"{x+5} 0"), (k, f"{x+5} 0")]
        shots += f'<rect x="{x+4}" y="{y+11}" width="3" height="{176-y}" fill="#fbbf24" opacity="0">{anim("opacity", [(0,0),(k-0.008,1),(k+0.004,0)])}</rect>'
        end = 0.05 + 0.85 * (i + 1) / n if i + 1 < n else 0.97
        shots += f'<text x="820" y="216" text-anchor="end" class="g b" opacity="0">SCORE {sum(t_[2] for t_ in targets[:i+1])}{anim("opacity", [(0,0),(k,1),(end,0)])}</text>'
    path.append((1, "30 0"))
    b += shots + ('<g transform="translate(30 0)"><animateTransform attributeName="transform" type="translate" calcMode="linear" '
                  f'values="{";".join(v for _, v in path)}" keyTimes="{";".join(f"{k:.4f}" for k, _ in path)}" dur="{T}s" repeatCount="indefinite"/>'
                  '<path d="M-12 190L0 172L12 190L0 184Z" fill="#34d399"/></g>')
    b += t(30, 216, f"{cal['totalContributions']} contributions in the last year · streak {cur}d · best {best}d", "d")
    svg("activity", 230, b + scan(850, 230), "Space shooter over the contribution graph")

    top = sorted(sizes.items(), key=lambda x: -x[1])[:5]
    b = box(0, 0, 850, 160, "#070d0f")
    for i, (n, s) in enumerate(top):
        y = 30 + i * 27
        b += t(24, y, n) + f'<rect x="160" y="{y-10}" width="600" height="10" rx="5" fill="#13211f"/><rect x="160" y="{y-10}" width="{600*s/total:.0f}" height="10" rx="5" fill="{["#3b82f6","#facc15","#34d399","#a78bfa","#22d3ee"][i]}"/>' + t(826, y, f"{s/total:.0%}", "d", 'text-anchor="end"')
    svg("languages", 160, b + scan(850, 160), "Most used languages")

    cards = [f'<a href="{by_name[p[0]]["url"]}"><img src="./assets/repo{i+1}.svg" width="49%" alt="{p[0]}"/></a>' for i, p in enumerate(shown)]
    grid = "\n".join(" ".join(cards[i:i+2]) for i in range(0, len(cards), 2))
    more = "\n".join(f'<details>\n<summary><code>$ cat {p[0]}.md</code></summary>\n<p>{p[4]}<br/><a href="{by_name[p[0]]["url"]}">view source →</a></p>\n</details>' for p in shown)
    img = lambda n: f'<img src="./assets/{n}.svg" width="100%" alt="{n}"/>'
    return f"""<div align="center">

{img("terminal")}

[`■ portfolio`](https://insaffinser.vercel.app) &nbsp; [`■ linkedin`](https://www.linkedin.com/in/insaf-finser) &nbsp; [`■ email`](mailto:insaffinser@gmail.com) &nbsp; [`■ instagram`](https://www.instagram.com/__insaffinser_/) &nbsp; [`■ all repositories`](https://github.com/{USER}?tab=repositories)

{img("h1")}
{grid}

{more}

{img("h2")}
{img("activity")}

{img("h3")}
{img("languages")}

{EXTRAS}

</div>
"""

if __name__ == "__main__":
    Path("README.md").write_text(build(fetch()), encoding="utf-8")