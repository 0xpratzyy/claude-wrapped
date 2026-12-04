#!/usr/bin/env python3
"""Inject wrapped.json into the story template and write a single self-contained HTML file.

Usage: build.py <wrapped.json> <out.html>
"""
import json, os, sys

MARK = "/*__WRAPPED_DATA__*/null"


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
    open(out, "w", encoding="utf-8").write(tpl.replace(MARK, blob, 1))
    print(out)


if __name__ == "__main__":
    main()
