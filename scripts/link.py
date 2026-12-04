#!/usr/bin/env python3
"""Make a claudewrapped.xyz/play link from a list of claude.ai chats.

The stats go after the # of the link, which browsers never send to a server, so the site
never sees them. Input is the same chats.json that chats.py reads, or a claude.ai data export's
conversations.json as it is. Usage:
  link.py chats.json --year 2026 --tz Asia/Kolkata
"""
import argparse, base64, datetime as dt, json, zlib

try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None

PLAYER = "https://claudewrapped.xyz/play"
B36 = "0123456789abcdefghijklmnopqrstuvwxyz"


def when(c, tz):
    for k in ("created_at", "updated_at"):
        s = c.get(k)
        if isinstance(s, str) and s.strip():
            try:
                t = dt.datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
            except ValueError:
                continue
            if t.tzinfo is None:
                t = t.replace(tzinfo=dt.timezone.utc)
            return t.astimezone(tz)
    return None


def day_char(v):
    if v < 36:
        return B36[v]
    v = min(v, 1295)
    return "~" + B36[v // 36] + B36[v % 36]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--year", type=int, default=dt.date.today().year)
    ap.add_argument("--tz", default="")
    ap.add_argument("--player", default=PLAYER)
    a = ap.parse_args()

    raw = json.load(open(a.src, encoding="utf-8"))
    raw = {"chats": raw} if isinstance(raw, list) else raw
    tz = dt.timezone.utc
    if a.tz and ZoneInfo:
        try:
            tz = ZoneInfo(a.tz)
        except Exception:
            pass

    start = dt.date(a.year, 1, 1)
    per = [0] * (dt.date(a.year + 1, 1, 1) - start).days
    hours, seen = [0] * 24, set()
    for c in raw.get("chats") or []:
        if not isinstance(c, dict):
            continue
        t = when(c, tz)
        if not t or t.year != a.year:
            continue
        key = c.get("uuid") or c.get("url") or (c.get("title") or c.get("name"), t.isoformat())
        if key in seen:
            continue
        seen.add(key)
        per[(t.date() - start).days] += 1
        hours[t.hour] += 1
    if not seen:
        raise SystemExit(f"No chats from {a.year} in {a.src}")

    last = max(i for i, v in enumerate(per) if v)
    pay = {"v": 1, "y": a.year, "g": dt.datetime.now(tz).date().isoformat(),
           "d": "".join(day_char(v) for v in per[: last + 1]), "h": hours}
    topics = [[str(t["topic"])[:22], int(t.get("count") or 0)] for t in raw.get("topics") or [] if isinstance(t, dict) and t.get("topic")]
    if topics:
        pay["t"] = topics[:7]
    mem = raw.get("memory") if isinstance(raw.get("memory"), dict) else {}
    lines = [str(l).strip()[:60] for l in mem.get("lines") or [] if str(l).strip()]
    if lines:
        pay["m"] = lines[:4]
    if mem.get("outro"):
        pay["o"] = str(mem["outro"])[:110]
    arch = raw.get("archetype") if isinstance(raw.get("archetype"), dict) else {}
    if arch.get("title"):
        pay["a"] = [str(arch["title"])[:40], str(arch.get("line") or "")[:120]]
    phrases = [[str(p["phrase"])[:40], int(p.get("count") or 0)] for p in raw.get("catchphrases") or [] if isinstance(p, dict) and p.get("phrase")]
    if phrases:
        pay["p"] = phrases[:2]

    co = zlib.compressobj(9, zlib.DEFLATED, -15)
    packed = co.compress(json.dumps(pay, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) + co.flush()
    print(a.player + "#w=" + base64.urlsafe_b64encode(packed).decode("ascii").rstrip("="))


if __name__ == "__main__":
    main()
