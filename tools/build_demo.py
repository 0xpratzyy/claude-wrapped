#!/usr/bin/env python3
"""Build site/demo.html: the story template with the fictional demo data, plus the site's icons and analytics.
The head snippet is added here only, never to the template, so the skill's local pages stay offline."""
import os, subprocess, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(root, "site", "demo.html")
subprocess.run([sys.executable, os.path.join(root, "scripts", "build.py"), os.path.join(root, "site", "demo-data.json"), out], check=True)
head = open(os.path.join(root, "tools", "demo-head.html"), encoding="utf-8").read()
html = open(out, encoding="utf-8").read()
assert html.count("</head>") == 1
open(out, "w", encoding="utf-8").write(html.replace("</head>", head + "</head>", 1))
