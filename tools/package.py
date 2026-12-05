#!/usr/bin/env python3
"""Package the skill two ways, from the files in this repo:
  dist/wrapped-skill.tar.gz      what install.sh downloads for Claude Code
  dist/claude-wrapped-skill.zip  what people upload to claude.ai (Settings → Capabilities → Skills)
Both are copied into site/ so claudewrapped.xyz serves them."""
import io, os, shutil, tarfile, zipfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ["SKILL.md", "scripts/extract.py", "scripts/chats.py", "scripts/link.py", "scripts/build.py", "scripts/cards.py", "template/index.html", "template/music.mp3"]
os.makedirs(os.path.join(root, "dist"), exist_ok=True)

tgz = os.path.join(root, "dist", "wrapped-skill.tar.gz")
with tarfile.open(tgz, "w:gz") as t:
    for f in FILES:
        info = t.gettarinfo(os.path.join(root, f), arcname=f)
        info.uid = info.gid = 0; info.uname = info.gname = ""; info.mtime = 0
        info.mode = 0o755 if f.endswith(".py") else 0o644
        with open(os.path.join(root, f), "rb") as fh:
            t.addfile(info, fh)

zp = os.path.join(root, "dist", "claude-wrapped-skill.zip")
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for f in FILES:
        z.write(os.path.join(root, f), "wrapped/" + f)

for p in (tgz, zp):
    shutil.copy(p, os.path.join(root, "site", os.path.basename(p)))
    print(p, os.path.getsize(p))
