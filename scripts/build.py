#!/usr/bin/env python3
"""Inject wrapped.json into the story template and write a single self-contained HTML file.

Usage: build.py <wrapped.json> <out.html>
"""
import base64, json, os, sys

MARK = "/*__WRAPPED_DATA__*/null"
MUSIC_MARK = "/*__MUSIC__*/null"


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = sys.argv[1], sys.argv[2]
    tpl_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "template", "index.html")
    tpl = open(tpl_path, encoding="utf-8").read()
    if MARK not in tpl:
        sys.exit("Template is missing the data marker " + MARK)
    data = json.load(open(src, encoding="utf-8"))
    # Escape so prompt text can never close the <script> tag.
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    html = tpl.replace(MARK, blob, 1)
    # The soundtrack sits next to the template and is inlined, so the page stays one offline file.
    music = os.path.join(os.path.dirname(tpl_path), "music.mp3")
    if MUSIC_MARK in html and os.path.exists(music):
        b64 = base64.b64encode(open(music, "rb").read()).decode("ascii")
        html = html.replace(MUSIC_MARK, '"data:audio/mpeg;base64,' + b64 + '"', 1)
    open(out, "w", encoding="utf-8").write(html)
    print(out)


if __name__ == "__main__":
    main()
