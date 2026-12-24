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

def card(name, w, h, body, label):
    Path("assets").mkdir(exist_ok=True)
    Path(f"assets/{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(label)}">'
        '<style>text{font-family:Consolas,Menlo,monospace;font-size:14px;fill:#c9d8d3;white-space:pre}.g{fill:#34d399}.c{fill:#38bdf8}.d{fill:#64807a}.b{font-weight:bold}</style>'
        f'{body}</svg>', encoding="utf-8")

def button(name, label, color):
    card(name, 190, 40, box(1, 1, 188, 38, "#0c1416", color) + f'<rect x="14" y="16" width="8" height="8" fill="{color}"/>' + t(32, 25, label, "b"), label)
    return f'<img src="./assets/{name}.svg" width="160" alt="{label}"/>'

def drawer(key, command, color, lines, after=""):
    """A clickable command bar that opens a terminal panel."""
    card(f"cmd-{key}", 800, 40, box(1, 1, 798, 38, "#0c1416", "#1f3a36") + f'<rect x="1" y="1" width="4" height="38" fill="{color}"/>' + t(20, 25, "$", "g b") + t(36, 25, command, "b") + t(780, 25, "click to run", "d", 'text-anchor="end"'), command)
    h = 28 + len(lines) * 24
    card(f"out-{key}", 800, h, box(1, 1, 798, h - 2, "#070d0f", "#1f3a36") + "".join(t(20, 31 + i * 24, x) for i, x in enumerate(lines)), " ".join(lines))
    return (f'<details>\n<summary><picture><img src="./assets/cmd-{key}.svg" width="90%" alt="{command}"/></picture></summary>\n'
            f'<p><picture><img src="./assets/out-{key}.svg" width="95%" alt="{html.escape(" ".join(lines))}"/></picture>{after}</p>\n</details>')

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
    b += box(294, 40, 542, 268) + t(308, 60, "[pane 1: neofetch --github]", "d") + t(308, 84, USER + "@github", "c b")
    rows = [("role", "Software Engineer · AI · Full Stack · Mobile"), ("status", "Open to work, available now"),
            ("location", u["location"] or "UAE"), ("stack", " · ".join(n for n, _ in top)),
            ("repos", f"{u['repositories']['totalCount']} public · ★ {stars} stars"),
            ("social", f"{u['followers']['totalCount']} followers"),
            ("year", f"{cal['totalContributions']} contributions"), ("streak", f"{cur} days · best {best}"),
            ("edu", "B.Tech CSE, 2026"), ("shipped", "error-normalizer on PyPI")]
    for i, (k, v) in enumerate(rows):
        y = 106 + i * 19.5
        b += f'<g class="in" style="animation-delay:{0.3+i*0.25}s">' + t(308, y, k, "g b") + t(380, y, v) + '</g>'
    b += "".join(f'<rect x="{308+i*22}" y="290" width="18" height="12" fill="{c}"/>' for i, c in enumerate(["#1f2d30","#f87171","#34d399","#fbbf24","#60a5fa","#f472b6","#38bdf8","#e2e8f0"]))
    b += box(14, 316, 62, 20, "#34d399", "#34d399", 2) + t(21, 331, "NORMAL", "b", 'style="fill:#04110c"') + t(88, 331, "0:profile*  1:repos  2:activity") + t(836, 331, "synced " + now, "d", 'text-anchor="end"')
    svg("terminal", 350, b + scan(850, 350), "Insaf Finser, software engineer, open to work")

    for name, label, right in [("h1", "[01]  SELECTED REPOSITORIES", f"{len(FEATURED)} featured"), ("h2", "[02]  CONTRIBUTION ACTIVITY", "@" + USER), ("h3", "[03]  LANGUAGES", "by bytes of code")]:
        svg(name, 38, box(0, 0, 850, 38) + t(16, 24, label, "g b") + t(834, 24, right, "d", 'text-anchor="end"'), label)

    by_name = {r["name"]: r for r in repos}
    shown = [p for p in PROJECTS if p[0] in by_name]
    for i, (name, color, about, stack, _) in enumerate(shown):
        r = by_name[name]
        b = box(0, 0, 420, 138) + f'<rect width="420" height="3" rx="1" fill="{color}"/><circle cx="16" cy="20" r="4" fill="{color}"/>' + t(28, 25, f"[{i+1}] {name}", "b")
        b += '<path d="M0 38H420M14 110H406" stroke="#1f3a36"/>'
        for j, line in enumerate(textwrap.wrap(about, 50)[:3]):
            b += t(16, 62 + j * 19, ("> " if j == 0 else "  ") + line)
        b += t(16, 101, stack, "c") + t(16, 128, f"★ {r['stargazerCount']}  ·  pushed {r['pushedAt'][:10]}", "d") + t(406, 128, "open →", "g", 'text-anchor="end"')
        svg(f"repo{i+1}", 138, b + scan(420, 138), name)

    cells = []
    for x, w in enumerate(weeks[-53:]):
        for d in w:
            y = (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7
            cells.append((30 + x * 15, 36 + y * 15, d["contributionCount"]))
    cols = sorted({x for x, _, c in cells if c})
    n = max(1, len(cols))
    T = round(n * 0.5 + 3, 1)
    hit = {x: 0.03 + 0.87 * i / n for i, x in enumerate(cols)}
    def anim(attr, pairs):
        return (f'<animate attributeName="{attr}" values="{";".join(str(v) for _, v in pairs)}" '
                f'keyTimes="{";".join(f"{k:.4f}" for k, _ in pairs)}" calcMode="discrete" dur="{T}s" repeatCount="indefinite"/>')
    b = box(0, 0, 850, 204, "#070d0f") + dots(18, 17) + t(70, 21, "[space shooter]  clearing your year, week by week", "d")
    for x, y, c in cells:
        col = "#13211f" if not c else "#0e4d3a" if c < 3 else "#14795a" if c < 6 else "#22b585" if c < 10 else "#a7f3d0"
        k = hit.get(x) if c else None
        fx = anim("fill", [(0, col), (k, "#fbbf24"), (k + 0.008, "#13211f"), (0.97, col)]) if k else ""
        b += f'<rect x="{x}" y="{y}" width="11" height="11" rx="2" fill="{col}">{fx}</rect>'
    path, score = [(0, "30 0")], 0
    for i, x in enumerate(cols):
        k = hit[x]
        score += sum(c for cx, _, c in cells if cx == x)
        end = hit[cols[i + 1]] if i + 1 < len(cols) else 0.97
        path += [(k - 0.004, f"{x+5} 0"), (k + 0.004, f"{x+5} 0")]
        b += f'<rect x="{x+4}" y="36" width="3" height="114" fill="#fbbf24" opacity="0">{anim("opacity", [(0,0),(k-0.003,1),(k+0.004,0)])}</rect>'
        b += f'<text x="820" y="190" text-anchor="end" class="g b" opacity="0">CLEARED {score}{anim("opacity", [(0,0),(k,1),(end,0)])}</text>'
    path.append((1, "30 0"))
    b += ('<g transform="translate(30 0)"><animateTransform attributeName="transform" type="translate" calcMode="linear" '
          f'values="{";".join(v for _, v in path)}" keyTimes="{";".join(f"{k:.4f}" for k, _ in path)}" dur="{T}s" repeatCount="indefinite"/>'
          '<path d="M-12 168L0 150L12 168L0 162Z" fill="#34d399"/></g>')
    b += t(30, 190, f"{cal['totalContributions']} contributions in the last year · streak {cur}d · best {best}d", "d")
    svg("activity", 204, b + scan(850, 204), "Space shooter clearing the contribution graph")

    top = sorted(sizes.items(), key=lambda x: -x[1])[:5]
    b = box(0, 0, 850, 160, "#070d0f")
    for i, (n, s) in enumerate(top):
        y = 30 + i * 27
        b += t(24, y, n) + f'<rect x="160" y="{y-10}" width="600" height="10" rx="5" fill="#13211f"/><rect x="160" y="{y-10}" width="{600*s/total:.0f}" height="10" rx="5" fill="{["#3b82f6","#facc15","#34d399","#a78bfa","#22d3ee"][i]}"/>' + t(826, y, f"{s/total:.0%}", "d", 'text-anchor="end"')
    svg("languages", 160, b + scan(850, 160), "Most used languages")

    cards = [f'<a href="{by_name[p[0]]["url"]}"><img src="./assets/repo{i+1}.svg" width="49%" alt="{p[0]}"/></a>' for i, p in enumerate(shown)]
    grid = "\n".join(" ".join(cards[i:i+2]) for i in range(0, len(cards), 2))
    bar = box(1, 1, 848, 62, "#0c1416", "#34d399", 10) + dots(20, 32) + t(80, 28, "$ cat projects.md", "g b") + t(80, 48, f"deep dive into all {len(shown)} featured builds", "d")
    bar += box(716, 18, 116, 28, "#34d399", "#34d399", 14) + '<text x="774" y="37" text-anchor="middle" style="fill:#04110c;font-weight:bold">OPEN ▾</text>'
    svg("cmd", 64, bar, "Open project details")
    h = 50 + len(shown) * 82
    b = box(1, 1, 848, h - 2, "#070d0f") + dots(20, 20) + t(80, 25, "~/projects.md", "d")
    for i, (name, color, about, stack, detail) in enumerate(shown):
        y = 46 + i * 82
        b += box(14, y, 822, 72) + f'<rect x="14" y="{y}" width="5" height="72" fill="{color}"/>'
        b += t(34, y + 23, "## " + name, "b", f'style="fill:{color}"') + t(34, y + 43, textwrap.shorten(detail, 96)) + t(34, y + 62, stack, "d")
    svg("projects", h, b, "Project details")
    more = f'<details>\n<summary><picture><img src="./assets/cmd.svg" width="95%" alt="cat projects.md"/></picture></summary>\n<picture><img src="./assets/projects.svg" width="100%" alt="Project details"/></picture>\n</details>'

    def panel(name, title, color, rows):
        h = 52 + len(rows) * 26
        b = box(1, 1, 848, h - 2, "#070d0f") + f'<rect x="1" y="1" width="848" height="34" rx="8" fill="#0c1416"/>' + t(18, 23, title, "b", f'style="fill:{color}"')
        for i, (key, value) in enumerate(rows):
            y = 60 + i * 26
            b += f'<circle cx="24" cy="{y-4}" r="4" fill="{color}"/>' + t(38, y, key, "b") + t(230, y, value)
        svg(name, h, b + scan(850, h), title)
        return f'<img src="./assets/{name}.svg" width="100%" alt="{title}"/>'

    extras = "\n".join([
        panel("journey", "[04]  EXPERIENCE AND EDUCATION", "#34d399", [
            ("Jul 2025", "Flutter Developer Intern, Pragament Tech Solutions"),
            ("2022 - 2026", "B.Tech CSE, Amal Jyothi College of Engineering · CGPA 8.85"),
            ("GATE", "Qualified")]),
        panel("certs", "[05]  CERTIFICATIONS", "#fbbf24", [
            ("Oracle", "OCI 2025 Generative AI Professional"), ("Oracle", "OCI 2025 Data Science Professional"),
            ("Oracle", "AI Vector Search Professional"), ("Oracle", "OCI 2025 AI Foundations Associate"),
            ("NPTEL", "DBMS (Elite) · also Machine Learning and Ethical Hacking")]),
        panel("stack", "[06]  TECH STACK", "#38bdf8", [
            ("languages", "Python · TypeScript · JavaScript · Dart"), ("ai", "LangChain · LangGraph · CrewAI · RAG"),
            ("web", "React · Next.js · NestJS · Node.js · FastAPI"), ("mobile", "Flutter"),
            ("data + tools", "PostgreSQL · MongoDB · Firebase · Docker · Git · Figma")]),
        panel("tools", "[07]  MORE BUILDS AND CURRENT OBSESSIONS", "#f472b6", [
            ("air-control", "desktop control with hand gestures (in progress)"), ("ai-error-detective", "explains Python errors, you approve the fix"),
            ("review-verify", "checks what an AI coding agent says it ran"), ("forge", "text tree in, real folders out"),
            ("obsessed with", "AI apps · Flutter · cybersecurity · web")]),
        " ".join(f'<a href="https://github.com/{USER}/{n}">{button("go-" + n, n, c)}</a>' for n, c in [("air-control", "#34d399"), ("ai-error-detective", "#38bdf8"), ("review-verify", "#fbbf24"), ("forge", "#f472b6")]),
        '<img src="https://wakatime.com/share/@Insaffinser/d374281d-3e01-4424-90cd-2c84ad983340.svg" width="80%" alt="WakaTime stats"/>',
    ])
    links = " ".join(f'<a href="{url}">{button("btn-" + label, label, color)}</a>' for label, url, color in [
        ("portfolio", "https://insaffinser.vercel.app", "#34d399"), ("linkedin", "https://www.linkedin.com/in/insaf-finser", "#38bdf8"),
        ("email", "mailto:insaffinser@gmail.com", "#fbbf24"), ("instagram", "https://www.instagram.com/__insaffinser_/", "#f472b6"),
        ("all repos", f"https://github.com/{USER}?tab=repositories", "#a78bfa")])
    img = lambda n: f'<img src="./assets/{n}.svg" width="100%" alt="{n}"/>'
    return f"""<div align="center">

{img("terminal")}

{links}

{img("h1")}
{grid}

{more}

{img("h2")}
{img("activity")}

{img("h3")}
{img("languages")}

{extras}

<img src="https://komarev.com/ghpvc/?username=Insaf-Finser&label=Profile%20views&color=0e75b6&style=flat" alt="Profile views"/>

</div>
"""

if __name__ == "__main__":
    Path("README.md").write_text(build(fetch()), encoding="utf-8")