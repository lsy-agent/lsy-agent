#!/usr/bin/env python3
"""Generate lsy-agent's neofetch-style profile SVGs.

Layout inspired by the public Andrew6rant/Andrew6rant profile README
(ASCII art + dotted-leader info lines + GitHub stats, dark/light SVG).
This is an independent, stdlib-only implementation: it uses the workflow's
built-in GITHUB_TOKEN, so no personal access token secret is needed.

Stats definition (kept honest and reproducible):
- Repos / Stars / Followers / Following: public counts from the GitHub API.
- Commits: commits on each public repo's default branch.
- Lines of Code: newline count of text files currently in public repos.
If the API is unreachable, the last known values below are used.
"""
import datetime
import json
import os
import urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("USER_NAME", "lsy-agent")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
CREATED = datetime.date(2026, 11, 9)  # github.com/lsy-agent join date

FALLBACK = {
    "repos": 3,
    "stars": 5,
    "followers": 1,
    "following": 1,
    "commits": 27,
    "loc": 32308,
}

# ASCII portrait generated from the account avatar (github.com/lsy-agent),
# cropped to the head, sharpened, 72x36 characters.
# Dark theme: bright pixels are denser. Light theme: dark pixels are denser.
ASCII_DARK = [
    '         ..:::--======+==::...........---:--==++++++++++===--::..',
    '      ..:--==++****##+:........................:=*%%%%%%%%##*++=-:.',
    '     .::-==+*****#*-..............................:=%@%@@@@@%%#*+=-:.',
    '   ..:-==+**####=.................................:::=%@@@@%%%#**+=-:.',
    '  .::-=++*####+.....................................:::+%@@@@@@%%#*+=:.',
    ' .:--=+*#####-.........................:::...........::::#@@@@%%#*+=-::.',
    '.:--=+*###%*......................:::::---:...........::-:+##****++=-::.',
    ':--=+*###%+.:..................:::---------::..........::-:-+++++++==-::',
    ':-=+*###%+...................:::--=========--:..........::---+++++++==-:',
    '-=+*###%#.......:..........:::-=============--:..........::-:-+++++===--',
    '=+*#%%@@:.....:.......:.:::--===++++++++++===--:...........:-:-+++++++=-',
    '+*####%=.....::....::::::-===++++++++++++++===--:.........::::.=++++++==',
    '=*###%% ...:.....:::----------=++++++++++++==--::...........::.:*++++++=',
    '+*####-........:=:-==============++++++==------::::.............*+++++++',
    '=+++++......   .--===--==----=++*-==---:-=+======--:............=*+**+++',
    '=++++=....     --========--::==+*:====::=-:.:.:-:---:........:..:******+',
    '-====:...      -+-**=+++********=:+++=.-=--------:---:..     ....#******',
    '---==:..       =**+*+**********=-+**+=-.-==++++=====-::       ...-******',
    '-=-=+:...      +#*#*++++***+++=+****+--:-=+++++++===-:      . .  :-*****',
    '==-=+-. .      +########***+++##*#**+==--+++++++==---.      .    .=*****',
    '=--++=...      =#*#######*******+**+-:+=-=##*++====--            :******',
    '---+++- ..      +**++*###*##******+#+=++*******++==-        .    +******',
    '---++++....      -*****##*+=+++++++++=++++*+*+++==:         .   =*#:....',
    '--=++++-....       -+***+*##*++=---:-::::**+++--::         .. . +##.  :-',
    '---++++=:....        +#**+##***++======+++====---.          . .:**#:  .-',
    '::-=+++=.....        .%##*+#********+++++**+==-.            . .=#*#-  .-',
    '::-===-=:.. .         %##***************++==-.              .  :=+*= ..-',
    '.::::--:-...    .    .%##****##########*=-.                 .  .:-*-.  :',
    '. .:.-#-:. .  . ..   .%##***########*#*+---:               .    =:--.  .',
    ' .::..-:.. .     .  .#%############***++++++.              .     --::...',
    '  ..:.:. ... .. ..  -@%%%%%%%#####***+++==+-.       . .    .   .=::...',
    '   ..--  .. .. ..   #%%%%%%%%%%%%#*++=======-       . .   ..    ::.:',
    '      .     ....   :@%%%%%%%%%##%#%##*+=-=--=       ...  ...    . :',
    '           .....   %%%%%%%%%%%####*#*****=--        .:.. ...',
    '             .    +@%%%%%%%%%#####******+*+         .:. .  .    ..',
    '             .:-==%%%%%%%%##########***++. .         ::.',
]
ASCII_LIGHT = [
    '        ..::---==+++++=++##%%%%%%%%%%%***#**++==========---:::..',
    '       ....:::-----::=#%%%%%%%%%%%%%%%%%%%%%%%%#+-..........',
    '      ...::::----:-*%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#+. .',
    '    ....::::::::+%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###+.    ....',
    '   ...::::::::=%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%###=.',
    '  ...::::::::*%%%%%%%%%%%%%%%%%%%%%%%%%###%%%%%%%%%%%####:    ..::::...',
    ' ...::::::.-%%%%%%%%%%%%%%%%%%%%%%#####***#%%%%%%%%%%%##*#=::----=---::.',
    '...::::::.=%#%%%%%%%%%%%%%%%%%%###*********##%%%%%%%%%%##*#*========--::',
    '..::::::.=%%%%%%%%%%%%%%%%%%%###**+++++++++**#%%%%%%%%%%##***========--:',
    '.::::::.:%%%%%%%#%%%%%%%%%%###*+++++++++++++**#%%%%%%%%%%##*#*=====++=--',
    '.:::..  #%%%%%#%%%%%%%#%###**+++==========+++**#%%%%%%%%%%%#*#*========-',
    '..::::.+%%%%%##%%%%######*+++==============+++**#%%%%%%%%%####%+=======-',
    ':::::..@%%%#%%%%%###**********+============++**##%%%%%%%%%%%##%#-======-',
    '::::::*%%%%%%%%#+#*++++++++++++++======++******####%%%%%%%%%%%%%-======-',
    '-=====%%%%%%@@@%**+++**++****+==-*++***#*+=++++++**#%%%%%%%%%%%%+-=-===-',
    '-====+%%%%@@@@@**++++++++**##++=-#++++##+*#%#%#*#***#%%%%%%%%%%%#-------',
    '+++++#%%%@@@@@@*=*--+===--------+#===+%*+********#***#%%@@@@@%%%%:------',
    '+**++#%%@@@@@@@+--=-=----------+*=--=+*%*++====+++++*##@@@@@@@%%%*------',
    '=+*+=#%%%@@@@@@=:-:-====---===+=----=**#*+=======+++*#@@@@@@%@%@@#*-----',
    '=+*+=*%@%@@@@@@=::::::::---===::-:--=++**=======++***%@@@@@@%@@@@%+-----',
    '=+*==+%%%@@@@@@+:-:::::::-------=--=*#=+*+::-==++++**@@@@@@@@@@@@#------',
    '=+*===*@%%@@@@@@=--==-:::-::------=:=+==-------==++*@@@@@@@@%@@@@=------',
    '-+*====%%%%@@@@@@*-----::-=+=========+====-=-===++#@@@@@@@@@%@@@+-:#%%%#',
    '-=+====*%%%%@@@@@@@*=---=-::-==+***#*####--===**##@@@@@@@@@%%@%@=::%@@#=',
    '-=+====+#%%%%@@@@@@@@=:--=::---==++++++===++++***%@@@@@@@@@@%@%#--:#@@#=',
    ':======+%%%%%@@@@@@@@%.::-=:--------=====--=++*%@@@@@@@@@@@@%@%+:-:*@%*-',
    ':--==+*+#%%@%@@@@@@@@@.::---------------==++*%@@@@@@@@@@@@@@%@@#+=-+%#*:',
    '::-=***#*%%%@@@@%@@@@%.::----::::::::::-+*%@@@@@@@@@@@@@@@@@%@@%#*-+#*+:',
    '.--=++:*#%@%@@%@%%@@@%.::---::::::::-:-=***#@@@@@@@@@@@@@@@%@@@@+#*=*+=:',
    '..::=+=#%%@%@@@@@%@@%:.::::::::::::---======%@@@@@@@@@@@@@@%@@@@@+==--:.',
    '  .::==*%%%%@%%@%%@@* .......:::::---===++=*%@@@@@@@%@%@@@@%@@@%=+==-::',
    '   ...:*##%@%%@%%@@@:............:-==+++++++*@@@@@@@%@%@@@%%@@@%+=-::..',
    '    .:-=+*#%%%%%@@@# .........::.:.::-=+*+**+@@@@@@@%%%@@%%%@%#*==::.',
    '     .:-=++*##%%@@@...........::::-:-----+**@@@@@@@@%#%%@%%###*+--..',
    '      .::-==+*#%@@= .........:::::------=-=@@@@@@@@@%#%@%%#**+=-:..',
    '        ..:-==---= .......::::::::::---==%@%@@@@@@@@@####*+==-::',
]


def api(path):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={
            "Accept": "application/vnd.github+json",
            **({"Authorization": "Bearer " + TOKEN} if TOKEN else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp), resp.headers


def fetch_stats():
    stats = dict(FALLBACK)
    try:
        user, _ = api(f"/users/{USER}")
        stats["repos"] = user["public_repos"]
        stats["followers"] = user["followers"]
        stats["following"] = user["following"]
        repos, _ = api(f"/users/{USER}/repos?per_page=100&type=owner")
        repos = [r for r in repos if not r["fork"]]
        stats["stars"] = sum(r["stargazers_count"] for r in repos)
        commits = 0
        loc = 0
        for repo in repos:
            branch = repo["default_branch"]
            _, headers = api(
                f"/repos/{repo['full_name']}/commits?sha={branch}&per_page=1"
            )
            link = headers.get("Link", "")
            if 'rel="last"' in link:
                last = link.split('rel="last"')[0].rsplit("page=", 1)[-1]
                commits += int("".join(c for c in last if c.isdigit()))
            else:
                commits += 1
            tree, _ = api(
                f"/repos/{repo['full_name']}/git/trees/{branch}?recursive=1"
            )
            for item in tree.get("tree", []):
                if item["type"] != "blob" or item.get("size", 0) > 1_000_000:
                    continue
                blob, _ = api(f"/repos/{repo['full_name']}/git/blobs/{item['sha']}")
                import base64

                data = base64.b64decode(blob.get("content", ""))
                if b"\x00" not in data[:4096]:
                    loc += data.count(b"\n")
        stats["commits"] = commits
        if loc:
            stats["loc"] = loc
    except Exception as exc:  # keep last known values rather than publish zeros
        print(f"stats fetch failed, using fallback: {exc}")
    return stats


def info_lines(stats):
    uptime = (datetime.date.today() - CREATED).days
    rows = [
        ("title", "lsy@agent", ""),
        ("rule", "", ""),
        ("kv", "OS", "iOS, Linux"),
        ("kv", "Uptime", f"{uptime} days on GitHub"),
        ("kv", "Host", "local-first AI agent tools"),
        ("kv", "Kernel", "agent-harness"),
        ("kv", "IDE", "Muse"),
        ("blank", "", ""),
        ("kv", "Languages.Programming", "TypeScript, Python"),
        ("kv", "Languages.Computer", "HTML, CSS, JSON, YAML"),
        ("kv", "Languages.Real", "Chinese, English"),
        ("blank", "", ""),
        ("kv", "Projects", "agent-receipt, agent-harness"),
        ("kv", "Focus", "AI agents, CLI tools, AI video"),
        ("kv", "Hobbies", "agent workflows, short films"),
        ("section", "Contact", ""),
        ("kv", "GitHub", "github.com/lsy-agent"),
        ("section", "GitHub Stats", ""),
        ("stats", f"Repos: {stats['repos']}", f"Stars: {stats['stars']}"),
        ("stats", f"Commits: {stats['commits']}", f"Followers: {stats['followers']}"),
        ("kv", "Lines of Code on GitHub", f"{stats['loc']:,}"),
        ("blank", "", ""),
        ("motto", "ship small, verify everything, keep the receipt.", ""),
    ]
    return rows


THEMES = {
    "dark_mode.svg": {
        "bg": "#161b22", "text": "#c9d1d9", "key": "#ffa657", "ascii": ASCII_DARK,
        "value": "#a5d6ff", "cc": "#616e7f",
    },
    "light_mode.svg": {
        "bg": "#f6f8fa", "text": "#24292f", "key": "#953800", "ascii": ASCII_LIGHT,
        "value": "#0a3069", "cc": "#c2cfde",
    },
}

WIDTH = 64  # right-column characters


def dotted(key, value):
    dots = "." * max(3, WIDTH - len(key) - len(value) - 2)
    return key, dots, value


def render(theme, stats):
    rows = info_lines(stats)
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'font-family="ConsolasFallback,Consolas,monospace" '
        'width="985px" height="530px" font-size="16px">',
        "<style>",
        "@font-face { src: local('Consolas'), local('Consolas Bold');"
        " font-family: 'ConsolasFallback'; font-display: swap;"
        " -webkit-size-adjust: 109%; size-adjust: 109%; }",
        f".key {{fill: {theme['key']};}}",
        f".value {{fill: {theme['value']};}}",
        f".cc {{fill: {theme['cc']};}}",
        "text, tspan {white-space: pre;}",
        "</style>",
        f'<rect width="985px" height="530px" fill="{theme["bg"]}" rx="15"/>',
        f'<text x="12" y="28" fill="{theme["text"]}" class="ascii" font-size="13px">',
    ]
    for i, line in enumerate(theme["ascii"]):
        out.append(f'<tspan x="8" y="{24 + i * 13.8:.1f}">{escape(line)}</tspan>')
    out.append("</text>")
    out.append(f'<text x="390" y="30" fill="{theme["text"]}">')
    for i, (kind, a, b) in enumerate(rows):
        y = 30 + i * 20
        if kind == "blank":
            continue
        if kind == "title":
            body = f'<tspan class="key">{escape(a)}</tspan>'
        elif kind == "rule":
            body = "-" * WIDTH
        elif kind == "section":
            body = f'- <tspan class="key">{escape(a)}</tspan> ' + "-" * (WIDTH - len(a) - 3)
        elif kind == "motto":
            body = f'<tspan class="value">{escape(a)}</tspan>'
        elif kind == "stats":
            left_key, left_val = a.split(": ")
            right_key, right_val = b.split(": ")
            left = f"{left_key}: {left_val}"
            dots = "." * max(3, WIDTH - len(left) - len(b) - 2)
            body = (
                f'<tspan class="key">{escape(left_key)}</tspan>: '
                f'<tspan class="value">{escape(left_val)}</tspan>'
                f'<tspan class="cc"> {dots} </tspan>'
                f'<tspan class="key">{escape(right_key)}</tspan>: '
                f'<tspan class="value">{escape(right_val)}</tspan>'
            )
        else:
            key, dots, value = dotted(a, b)
            body = (
                f'<tspan class="key">{escape(key)}</tspan>'
                f'<tspan class="cc"> {dots} </tspan>'
                f'<tspan class="value">{escape(value)}</tspan>'
            )
        out.append(f'<tspan x="390" y="{y}">{body}</tspan>')
    out += ["</text>", "</svg>", ""]
    return "\n".join(out)


if __name__ == "__main__":
    stats = fetch_stats() if TOKEN else dict(FALLBACK)
    here = os.path.dirname(os.path.abspath(__file__))
    for filename, theme in THEMES.items():
        with open(os.path.join(here, filename), "w", encoding="utf-8") as fh:
            fh.write(render(theme, stats))
        print("wrote", filename, stats)
