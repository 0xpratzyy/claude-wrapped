#!/bin/sh
# Claude Wrapped installer: https://claudewrapped.xyz
# Puts the "wrapped" skill in ~/.claude/skills/wrapped. Unofficial fan project, not affiliated with Anthropic.
#
#   curl -fsSL https://claudewrapped.xyz/install.sh | sh
#
# It downloads one tarball, unpacks it, and exits. Nothing else is installed or sent anywhere.
set -eu

URL="${WRAPPED_URL:-https://claudewrapped.xyz/wrapped-skill.tar.gz}"
SKILLS_DIR="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
DEST="$SKILLS_DIR/wrapped"
BACKUP="$SKILLS_DIR/wrapped.bak"

say() { printf '%s\n' "$*"; }
die() { printf 'claude-wrapped: %s\n' "$*" >&2; exit 1; }

for tool in curl tar; do
  command -v "$tool" >/dev/null 2>&1 || die "'$tool' is required but was not found. Install it and run this again."
done
command -v python3 >/dev/null 2>&1 || die "python3 is required (the skill reads your logs with it). Install Python 3 and run this again."

TMP="$(mktemp -d 2>/dev/null || mktemp -d -t claude-wrapped)"
trap 'rm -rf "$TMP"' EXIT
trap 'exit 1' INT TERM HUP

say "Downloading Claude Wrapped..."
curl -fsSL "$URL" -o "$TMP/wrapped-skill.tar.gz" || die "download failed: $URL"

mkdir "$TMP/unpacked"
tar -xzf "$TMP/wrapped-skill.tar.gz" -C "$TMP/unpacked" || die "could not unpack the download."

# The archive may hold the skill at its top level or inside a single folder.
SRC="$TMP/unpacked"
if [ ! -f "$SRC/SKILL.md" ]; then
  SRC=""
  for d in "$TMP/unpacked"/*/; do
    if [ -f "${d}SKILL.md" ]; then SRC="${d%/}"; break; fi
  done
fi
[ -n "$SRC" ] && [ -f "$SRC/SKILL.md" ] || die "the download does not look like the wrapped skill (no SKILL.md)."

mkdir -p "$SKILLS_DIR"
if [ -e "$DEST" ] || [ -L "$DEST" ]; then
  rm -rf "$BACKUP"
  mv "$DEST" "$BACKUP"
  say "Found an existing install. Backed it up to $BACKUP"
fi
mkdir -p "$DEST"
cp -R "$SRC"/. "$DEST"/

say ""
say "Done. Claude Wrapped is installed in $DEST"
say ""
say "  Next: open Claude Code and type  /wrapped"
say ""
say "Everything runs on this machine. Your logs are read locally and never uploaded."
