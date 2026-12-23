import json, os, random, re
from pathlib import Path

REPO = "Insaf-Finser/Insaf-Finser"
STATE, README = Path("game/state.json"), Path("README.md")
LINES = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]

def winner(b):
    return next((b[a] for a,c,d in LINES if b[a] and b[a] == b[c] == b[d]), None)

def bot_move(b):
    free = [i for i, v in enumerate(b) if not v]
    for mark in ("O", "X"):  # win if possible, otherwise block
        for i in free:
            if winner(b[:i] + [mark] + b[i+1:]) == mark:
                return i
    return random.choice(free)  # beatable on purpose

def play(s, cell, user):
    b = s["board"]
    if b[cell]:
        return "That square is already taken. Refresh the profile and try another."
    b[cell] = "X"
    if not winner(b) and "" in b:
        b[bot_move(b)] = "O"
    w = winner(b)
    if w == "X":
        s["visitors"] += 1
        msg = f"@{user} beat the bot! 🏆"
    elif w == "O":
        s["bot"] += 1
        msg = f"The bot beat @{user}. 🤖"
    elif "" not in b:
        s["draws"] += 1
        msg = f"Draw, finished by @{user}. 🤝"
    else:
        s["last"] = f"Last move by @{user}."
        return "Move made. The bot has replied."
    s["last"] = msg + " New round started."
    s["board"] = [""]*9
    return msg

def render(s):
    def square(i):
        v = s["board"][i]
        if v:
            return "❌" if v == "X" else "⭕"
        url = f"https://github.com/{REPO}/issues/new?title=ttt%7C{i+1}&body=Just+press+Create.+The+board+updates+in+about+a+minute."
        return f'<a href="{url}">⬜</a>'
    rows = "".join("<tr>" + "".join(f'<td align="center" width="70" height="70">{square(i)}</td>' for i in range(r, r+3)) + "</tr>" for r in (0,3,6))
    block = (f"<!-- GAME:START -->\n<div align=\"center\">\n<table>{rows}</table>\n"
             f"<p><b>Visitors {s['visitors']} · Bot {s['bot']} · Draws {s['draws']}</b><br/>{s['last']}</p>\n</div>\n<!-- GAME:END -->")
    text = README.read_text(encoding="utf-8")
    README.write_text(re.sub(r"<!-- GAME:START -->.*?<!-- GAME:END -->", lambda _: block, text, flags=re.S), encoding="utf-8")

if __name__ == "__main__":
    s = json.loads(STATE.read_text()) if STATE.exists() else {"board": [""]*9, "visitors": 0, "bot": 0, "draws": 0, "last": "No moves yet. Be the first."}
    m = re.fullmatch(r"ttt\|([1-9])", os.environ.get("TITLE", "").strip())
    reply = play(s, int(m[1]) - 1, os.environ.get("PLAYER", "someone")) if m else None
    STATE.write_text(json.dumps(s))
    render(s)
    if reply and os.environ.get("REPLY_FILE"):
        Path(os.environ["REPLY_FILE"]).write_text(reply, encoding="utf-8")
