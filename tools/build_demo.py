#!/usr/bin/env python3
"""Build site/demo.html (Claude Code) and site/demo-claudeai.html (claude.ai) from fictional data, plus the site's icons and analytics.
The head snippet is added here only, never to the template, so the skill's local pages stay offline."""
import os, subprocess, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
py, scripts, site = sys.executable, os.path.join(root, "scripts"), os.path.join(root, "site")
head = open(os.path.join(root, "tools", "demo-head.html"), encoding="utf-8").read()
chat_json = os.path.join(root, "dist", "demo-claudeai.json")
os.makedirs(os.path.dirname(chat_json), exist_ok=True)
subprocess.run([py, os.path.join(scripts, "chats.py"), os.path.join(root, "tools", "claudeai-sample.json"), "--year", "2026", "--tz", "Asia/Kolkata", "--out", chat_json], check=True)
for src, name in ((os.path.join(site, "demo-data.json"), "demo.html"), (chat_json, "demo-claudeai.html")):
    out = os.path.join(site, name)
    subprocess.run([py, os.path.join(scripts, "build.py"), src, out], check=True)
    html = open(out, encoding="utf-8").read()
    assert html.count("</head>") == 1
    open(out, "w", encoding="utf-8").write(html.replace("</head>", head + "</head>", 1))

# site/play.html: the player for claude.ai links (#w=...). No analytics here: the stats live in the URL.
import base64
tpl = open(os.path.join(root, "template", "index.html"), encoding="utf-8").read()
music = base64.b64encode(open(os.path.join(root, "template", "music.mp3"), "rb").read()).decode("ascii")
icons = '<link rel="icon" type="image/svg+xml" href="/favicon.svg">\n<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n<meta name="robots" content="noindex">\n'
play = tpl.replace("/*__MUSIC__*/null", '"data:audio/mpeg;base64,' + music + '"', 1)
assert play.count("</head>") == 1
open(os.path.join(site, "play.html"), "w", encoding="utf-8").write(play.replace("</head>", icons + "</head>", 1))

# dist/player.js: the same player for claude.ai artifacts, served from this repo by jsDelivr
# (cdn.jsdelivr.net/gh/0xpratzyy/claude-wrapped@<commit>/dist/player.js). A claude.ai artifact can't load
# claudewrapped.xyz, but it can load jsDelivr. The artifact sets window.WRAPPED_LINK and this script
# writes the story page into the artifact. Nothing is sent anywhere: the link stays in the artifact.
import json
player_html = tpl.replace("/*__MUSIC__*/null", '"data:audio/mpeg;base64,' + music + '"', 1)
js = ("/* Claude Wrapped player for claude.ai artifacts. github.com/0xpratzyy/claude-wrapped (MIT).\n"
      "   Built by tools/build_demo.py from template/index.html: don't edit by hand. */\n"
      "(function(){\n"
      "var H = " + json.dumps(player_html) + ";\n"
      "function go(){\n"
      "  var doc = new DOMParser().parseFromString(H, 'text/html'), code = [];\n"
      "  [].forEach.call(doc.querySelectorAll('script'), function(s){ code.push(s.textContent); s.parentNode.removeChild(s); });\n"
      "  document.replaceChild(document.adoptNode(doc.documentElement), document.documentElement);\n"
      "  code.forEach(function(c){ var el = document.createElement('script'); el.textContent = c; document.body.appendChild(el); });\n"
      "}\n"
      "if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();\n"
      "})();\n")
assert player_html.count("<head>") == 1
open(os.path.join(root, "dist", "player.js"), "w", encoding="utf-8").write(js)
print(os.path.join(root, "dist", "player.js"))

# site/claude.md: what Claude in claude.ai reads when a user pastes the link to it.
md = open(os.path.join(root, "tools", "claude.md.in"), encoding="utf-8").read()
link_py = open(os.path.join(scripts, "link.py"), encoding="utf-8").read().rstrip()
# The artifact loads player.js pinned to the last commit that changed it: pinned files are cached
# forever by jsDelivr, so artifacts keep working whatever happens on main later. Commit player.js
# first, then run this again so claude.md points at that commit.
import subprocess, sys
ref = subprocess.run(["git", "log", "-1", "--format=%h", "--", "dist/player.js"], cwd=root, capture_output=True, text=True).stdout.strip() or "main"
if subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "dist/player.js"], cwd=root).returncode:
    print("note: dist/player.js has uncommitted changes; commit it and run build_demo.py again to pin claude.md to it", file=sys.stderr)
artifact = open(os.path.join(root, "tools", "artifact.html"), encoding="utf-8").read().rstrip().replace("{{PLAYER_REF}}", ref)
artifact = "\n".join("   " + l for l in artifact.splitlines())
open(os.path.join(site, "claude.md"), "w", encoding="utf-8").write(md.replace("{{LINK_PY}}", link_py).replace("{{ARTIFACT}}", artifact))
print(os.path.join(site, "play.html"))
print(os.path.join(site, "claude.md"))
