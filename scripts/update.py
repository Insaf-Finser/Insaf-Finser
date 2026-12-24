"""Rebuild README.md from live GitHub data. Edit FEATURED to change the four project panes."""
import datetime as dt, html, json, os, urllib.request
from pathlib import Path

USER = "Insaf-Finser"
FEATURED = ["relayai", "PromptLLM", "Neuro-Ink", "error-normalizer"]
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

def build(u):
    e = html.escape
    repos = u["repositories"]["nodes"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = [w["contributionDays"] for w in cal["weeks"]]
    cur, best = streaks([d["contributionCount"] for w in weeks for d in w])
    sizes = {}
    for r in repos:
        for x in r["languages"]["edges"]:
            n = x["node"]["name"]
            if n != "Jupyter Notebook":  # notebook outputs swamp the chart
                sizes[n] = sizes.get(n, 0) + x["size"]
    total = sum(sizes.values()) or 1
    bars = "\n".join(f"{n[:12]:<12} {'█'*round(s/total*30):░<30} {s/total:4.0%}"
                     for n, s in sorted(sizes.items(), key=lambda x: -x[1])[:5])
    recent = weeks[-26:]
    def cell(w, day):
        for d in w:
            if (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7 == day:
                c = d["contributionCount"]
                return "·" if not c else "░" if c < 3 else "▒" if c < 6 else "▓" if c < 10 else "█"
        return " "
    graph = "\n".join("".join(cell(w, day) + " " for w in recent) for day in range(7))
    by_name = {r["name"]: r for r in repos}
    def pane(i, name):
        r = by_name.get(name)
        if not r: return "<td></td>"
        lang = (r["primaryLanguage"] or {}).get("name", "-")
        return (f'<td width="50%" valign="top"><code>[{i}]</code> <a href="{r["url"]}"><b>{e(name)}</b></a><br/>'
                f'{e(r["description"] or "")}<br/><sub><code>{e(lang)}</code> · ★ {r["stargazerCount"]} · pushed {r["pushedAt"][:10]}</sub></td>')
    p = [pane(i + 1, n) for i, n in enumerate(FEATURED)]
    latest = "\n".join(f'{r["pushedAt"][:10]}  <a href="{r["url"]}">{e(r["name"])}</a>'
                       for r in [r for r in repos if r["name"] != USER][:5])
    now = dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y, %H:%M UTC")
    return f"""<table width="100%">
<tr>
<td width="28%" align="center" valign="middle"><code>[pane 0: identity]</code><br/><br/><img src="{u["avatarUrl"]}" width="170" alt="Insaf Finser"/><br/><br/><code>$ whoami</code><br/><b>Insaf Finser</b></td>
<td valign="top"><code>[pane 1: neofetch]</code>
<pre>
<b>insaf@github</b>
──────────────────────────────
role     Software Engineer
focus    AI · Full Stack · Mobile
location {e(u["location"] or "UAE")}
status   Open to work, available now
repos    {u["repositories"]["totalCount"]} public (excluding forks)
stars    {sum(r["stargazerCount"] for r in repos)}
social   {u["followers"]["totalCount"]} followers
year     {cal["totalContributions"]} contributions
streak   {cur} days (best {best})
</pre></td>
</tr>
</table>

<p align="center"><a href="https://insaffinser.vercel.app"><code> portfolio </code></a> · <a href="https://www.linkedin.com/in/insaf-finser"><code> linkedin </code></a> · <a href="mailto:insaffinser@gmail.com"><code> email </code></a></p>

### `[01]` selected repositories

<table width="100%">
<tr>{p[0]}{p[1]}</tr>
<tr>{p[2]}{p[3]}</tr>
</table>

### `[02]` contribution activity, last 26 weeks

<pre>
{graph}
</pre>

### `[03]` languages

<pre>
{bars}
</pre>

### `[04]` recently pushed

<pre>
{latest}
</pre>

<sub><code>last sync: {now}</code></sub>
"""

if __name__ == "__main__":
    Path("README.md").write_text(build(fetch()), encoding="utf-8")
