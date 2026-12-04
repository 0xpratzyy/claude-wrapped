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
